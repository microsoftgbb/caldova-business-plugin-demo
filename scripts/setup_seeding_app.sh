#!/usr/bin/env bash
# Create (or reuse) the Entra app registration "Caldova Demo Seeder" that seed_m365.py and
# reset_demo.py use for app-only Microsoft Graph calls, in the tenant you're signed in to with az.
#
#   az login --tenant <caldova-tenant-id> --allow-no-subscriptions
#   bash scripts/setup_seeding_app.sh                                 # asks you to confirm the tenant
#   bash scripts/setup_seeding_app.sh --confirm-tenant <tenant-id>    # non-interactive; must match the signed-in tenant
#
# What it does (idempotent; safe to re-run):
#   1. Confirms the signed-in tenant with you.
#   2. Creates or reuses the app registration and adds Microsoft Graph *application* permissions:
#      Group.ReadWrite.All, Sites.ReadWrite.All, Files.ReadWrite.All, Mail.ReadWrite, Mail.Send,
#      Calendars.ReadWrite, User.Read.All (role IDs are looked up at run time).
#   3. Creates the service principal and grants admin consent (needs a Global Administrator or
#      Privileged Role Administrator).
#   4. Adds a client secret that expires in 30 days and writes TENANT_ID, CLIENT_ID and
#      CLIENT_SECRET to .env (mode 600). The secret is never printed.
#
# These permissions apply to every mailbox, site and group in the tenant. Delete the app after
# seeding (the command is printed at the end).
set -euo pipefail

APP_NAME="Caldova Demo Seeder"
GRAPH_APP_ID="00000003-0000-0000-c000-000000000000"
PERMISSIONS=(Group.ReadWrite.All Sites.ReadWrite.All Files.ReadWrite.All Mail.ReadWrite Mail.Send Calendars.ReadWrite User.Read.All)
SECRET_DAYS=30

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="$ROOT_DIR/.env"
TMP_ENV="$ENV_FILE.tmp.$$"
trap 'rm -f "$TMP_ENV"' EXIT

log() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

command -v az >/dev/null 2>&1 || die "Azure CLI (az) not found. Install it first: brew install azure-cli"

# --- 1. Confirm the tenant -------------------------------------------------------------------
az account show --only-show-errors >/dev/null 2>&1 \
  || die "Not signed in. Run: az login --tenant <caldova-tenant-id> --allow-no-subscriptions"
TENANT_ID="$(az account show --query tenantId -o tsv)"
SIGNED_IN_AS="$(az account show --query user.name -o tsv)"
TENANT_NAME="$(az rest --method get --url 'https://graph.microsoft.com/v1.0/organization?$select=displayName' \
  --query 'value[0].displayName' -o tsv --only-show-errors 2>/dev/null || true)"

log "Signed in as : $SIGNED_IN_AS"
log "Tenant       : ${TENANT_NAME:-<name unavailable>} ($TENANT_ID)"
log "App          : $APP_NAME (Graph application permissions: ${PERMISSIONS[*]})"
# Non-interactive runs must name the expected tenant: --confirm-tenant <tenant-id>.
CONFIRM_TENANT=""
if [[ "${1:-}" == "--confirm-tenant" ]]; then
  CONFIRM_TENANT="${2:-}"
  [[ -n "$CONFIRM_TENANT" ]] || die "--confirm-tenant needs a tenant ID."
fi
if [[ -n "$CONFIRM_TENANT" ]]; then
  [[ "$CONFIRM_TENANT" == "$TENANT_ID" ]] \
    || die "Signed-in tenant $TENANT_ID doesn't match --confirm-tenant $CONFIRM_TENANT; nothing was changed."
  log "Tenant confirmed by --confirm-tenant."
else
  [[ -t 0 ]] || die "Run this from an interactive terminal, or pass --confirm-tenant <tenant-id>."
  read -r -p "Create or update the seeding app in THIS tenant? [y/N] " ANSWER
  case "$ANSWER" in
    y|Y|yes|YES|Yes) ;;
    *) log "Aborted; nothing was changed."; exit 1 ;;
  esac
fi

# --- 2. App registration and permissions -----------------------------------------------------
APP_ID="$(az ad app list --filter "displayName eq '$APP_NAME'" --query '[0].appId' -o tsv --only-show-errors)"
if [[ -z "$APP_ID" ]]; then
  log "Creating app registration '$APP_NAME'..."
  APP_ID="$(az ad app create --display-name "$APP_NAME" --sign-in-audience AzureADMyOrg \
    --query appId -o tsv --only-show-errors)"
else
  log "Reusing app registration '$APP_NAME' (appId $APP_ID)."
fi

REQUESTED="$(az ad app show --id "$APP_ID" \
  --query "requiredResourceAccess[?resourceAppId=='$GRAPH_APP_ID'].resourceAccess[].id" -o tsv --only-show-errors)"
ROLE_IDS=()
TO_ADD=()
for PERM in "${PERMISSIONS[@]}"; do
  ROLE_ID="$(az ad sp show --id "$GRAPH_APP_ID" --query "appRoles[?value=='$PERM'].id" -o tsv --only-show-errors)"
  [[ -n "$ROLE_ID" ]] || die "Microsoft Graph application permission '$PERM' not found."
  ROLE_IDS+=("$ROLE_ID")
  if grep -qx "$ROLE_ID" <<<"$REQUESTED"; then
    log "  = $PERM (already requested)"
  else
    TO_ADD+=("$ROLE_ID=Role")
    log "  + $PERM"
  fi
done
if (( ${#TO_ADD[@]} > 0 )); then
  az ad app permission add --id "$APP_ID" --api "$GRAPH_APP_ID" --api-permissions "${TO_ADD[@]}" --only-show-errors
fi

# --- 3. Service principal and admin consent --------------------------------------------------
SP_ID="$(az ad sp list --filter "appId eq '$APP_ID'" --query '[0].id' -o tsv --only-show-errors)"
if [[ -z "$SP_ID" ]]; then
  log "Creating service principal..."
  SP_ID="$(az ad sp create --id "$APP_ID" --query id -o tsv --only-show-errors)"
fi

log "Granting admin consent..."
CONSENTED=0
for ATTEMPT in 1 2 3 4 5 6; do
  if az ad app permission admin-consent --id "$APP_ID" --only-show-errors; then
    CONSENTED=1
    break
  fi
  log "  consent not accepted yet (directory replication); retry $ATTEMPT/6 in 10 s..."
  sleep 10
done
[[ "$CONSENTED" == "1" ]] || log "  ! admin-consent did not succeed; checking role assignments directly."

GRAPH_SP_ID="$(az ad sp show --id "$GRAPH_APP_ID" --query id -o tsv --only-show-errors)"
GRANTED="$(az rest --method get \
  --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignments" \
  --query "value[?resourceId=='$GRAPH_SP_ID'].appRoleId" -o tsv --only-show-errors)"
MISSING=0
for i in "${!PERMISSIONS[@]}"; do
  if grep -qx "${ROLE_IDS[$i]}" <<<"$GRANTED"; then
    log "  ok ${PERMISSIONS[$i]}"
  else
    log "  granting ${PERMISSIONS[$i]}..."
    if GRANT_ERR="$(az rest --method post \
      --url "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignments" \
      --headers "Content-Type=application/json" \
      --body "{\"principalId\":\"$SP_ID\",\"resourceId\":\"$GRAPH_SP_ID\",\"appRoleId\":\"${ROLE_IDS[$i]}\"}" \
      --only-show-errors 2>&1 >/dev/null)"; then
      log "  ok ${PERMISSIONS[$i]} (granted)"
    elif grep -q -E 'already exists|MultipleObjectsWithSameKeyValue' <<<"$GRANT_ERR"; then
      # The read above can lag behind consent (directory replication); the grant is already there.
      log "  ok ${PERMISSIONS[$i]} (already granted)"
    else
      log "  ! could not grant ${PERMISSIONS[$i]}: ${GRANT_ERR:0:300}"
      MISSING=1
    fi
  fi
done
[[ "$MISSING" == "0" ]] || die "Some permissions lack admin consent. Ask a Global Administrator to grant consent for '$APP_NAME' in the Entra admin center, then re-run."

# --- 4. Client secret -> .env ----------------------------------------------------------------
if date -u -v+1d >/dev/null 2>&1; then
  END_DATE="$(date -u -v+"${SECRET_DAYS}"d +%Y-%m-%dT%H:%M:%SZ)"        # BSD/macOS date
else
  END_DATE="$(date -u -d "+${SECRET_DAYS} days" +%Y-%m-%dT%H:%M:%SZ)"   # GNU date
fi
log "Creating a client secret (expires $END_DATE)..."
CLIENT_SECRET="$(az ad app credential reset --id "$APP_ID" --append \
  --display-name "seed-m365 $(date +%Y-%m-%d)" --end-date "$END_DATE" \
  --query password -o tsv --only-show-errors)"
[[ -n "$CLIENT_SECRET" ]] || die "Failed to create a client secret."

umask 077
: > "$TMP_ENV"
chmod 600 "$TMP_ENV"
if [[ -f "$ENV_FILE" ]]; then
  grep -v -E '^(export[[:space:]]+)?(TENANT_ID|CLIENT_ID|CLIENT_SECRET)=' "$ENV_FILE" >> "$TMP_ENV" || true
fi
grep -q -E '^(export[[:space:]]+)?TIMEZONE=' "$TMP_ENV" || printf 'TIMEZONE=Europe/Stockholm\n' >> "$TMP_ENV"
printf 'TENANT_ID=%s\nCLIENT_ID=%s\nCLIENT_SECRET=%s\n' "$TENANT_ID" "$APP_ID" "$CLIENT_SECRET" >> "$TMP_ENV"
mv -f "$TMP_ENV" "$ENV_FILE"
chmod 600 "$ENV_FILE"
unset CLIENT_SECRET

log ""
log "Done."
log "  App (client) ID : $APP_ID"
log "  Tenant ID       : $TENANT_ID"
log "  Secret expires  : $END_DATE"
log "  Credentials     : $ENV_FILE (mode 600; the secret was not displayed)"
log ""
log "New secrets can take a minute to work. Next: .venv/bin/python scripts/seed_m365.py groups"
log ""
log "Cleanup when you no longer need it (removes the app, its secret and all its permissions):"
log "  az ad app delete --id $APP_ID"
