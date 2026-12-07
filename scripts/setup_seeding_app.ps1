#Requires -Version 7.0
<#
.SYNOPSIS
  PowerShell version of setup_seeding_app.sh, for Windows (also runs under pwsh on macOS and Linux).

.DESCRIPTION
  Creates or reuses the Entra app registration "Caldova Demo Seeder" that seed_m365.py and reset_demo.py use
  for app-only Microsoft Graph calls, in the tenant you're signed in to with az. Idempotent; safe to re-run.
    1. Confirms the signed-in tenant (prompt, or -ConfirmTenant <tenant-id> for non-interactive runs).
    2. Creates or reuses the app and adds Microsoft Graph application permissions: Group.ReadWrite.All,
       Sites.ReadWrite.All, Files.ReadWrite.All, Mail.ReadWrite, Mail.Send, Calendars.ReadWrite, User.Read.All.
    3. Creates the service principal and grants admin consent (Global Administrator or Privileged Role Administrator).
    4. Adds a client secret that expires in 30 days and writes TENANT_ID, CLIENT_ID and CLIENT_SECRET to .env,
       readable only by you. The secret is never printed.
  These permissions apply to every mailbox, site and group in the tenant. Delete the app after demo week.

.EXAMPLE
  az login --tenant <caldova-tenant-id> --allow-no-subscriptions
  pwsh scripts/setup_seeding_app.ps1 -ConfirmTenant <caldova-tenant-id>

.EXAMPLE
  pwsh scripts/setup_seeding_app.ps1 -ConfirmTenant <caldova-tenant-id> -DryRun   # read-only checks, no changes
#>
[CmdletBinding()]
param(
    [string] $ConfirmTenant,
    [switch] $DryRun
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$AppName = 'Caldova Demo Seeder'
$GraphAppId = '00000003-0000-0000-c000-000000000000'
$Permissions = @('Group.ReadWrite.All', 'Sites.ReadWrite.All', 'Files.ReadWrite.All', 'Mail.ReadWrite', 'Mail.Send',
                 'Calendars.ReadWrite', 'User.Read.All')
$SecretDays = 30
$EnvFile = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..' '.env'))

$Az = (Get-Command az -ErrorAction SilentlyContinue)?.Source
if (-not $Az) { throw 'Azure CLI (az) not found. Install it first: winget install Microsoft.AzureCLI' }

function Invoke-Az {
    # Runs az and returns stdout. Throws on failure unless -AllowFailure, which returns $null and sets $script:AzError.
    # -Read retries transient network errors; never use it for writes, which could then run twice.
    param([Parameter(Mandatory)][string[]] $Arguments, [switch] $AllowFailure, [switch] $Read)
    $attempts = if ($Read) { 4 } else { 1 }
    for ($attempt = 1; $attempt -le $attempts; $attempt++) {
        $output = & $Az @Arguments 2>&1
        $stdout = ($output | Where-Object { $_ -isnot [Management.Automation.ErrorRecord] }) -join "`n"
        $stderr = ($output | Where-Object { $_ -is [Management.Automation.ErrorRecord] }) -join "`n"
        if ($LASTEXITCODE -eq 0) { return $stdout.Trim() }
        $script:AzError = $stderr.Trim()
        $transient = $script:AzError -match 'Connection aborted|RemoteDisconnected|ConnectionError|timed out|429|503|504'
        if (-not ($Read -and $transient -and $attempt -lt $attempts)) { break }
        Start-Sleep -Seconds (3 * $attempt)
    }
    if ($AllowFailure) { return $null }
    $firstLine = ($script:AzError -split "`r?`n" | Where-Object { $_ } | Select-Object -First 1)
    throw "az $($Arguments[0..2] -join ' ') failed: $firstLine"
}

function Write-Plan([string] $Message) { Write-Host "  [dry run] would $Message" }

# --- 1. Confirm the tenant ----------------------------------------------------------------------------------------
if ($null -eq (Invoke-Az @('account', 'show', '--only-show-errors') -AllowFailure -Read)) {
    throw 'Not signed in. Run: az login --tenant <caldova-tenant-id> --allow-no-subscriptions'
}
$TenantId = Invoke-Az @('account', 'show', '--query', 'tenantId', '-o', 'tsv') -Read
$SignedInAs = Invoke-Az @('account', 'show', '--query', 'user.name', '-o', 'tsv') -Read
$TenantName = Invoke-Az @('rest', '--method', 'get', '--url', 'https://graph.microsoft.com/v1.0/organization?$select=displayName',
                          '--query', 'value[0].displayName', '-o', 'tsv', '--only-show-errors') -AllowFailure -Read

Write-Host "Signed in as : $SignedInAs"
Write-Host "Tenant       : $(if ($TenantName) { $TenantName } else { '<name unavailable>' }) ($TenantId)"
Write-Host "App          : $AppName (Graph application permissions: $($Permissions -join ' '))"
if ($ConfirmTenant) {
    if ($ConfirmTenant -ne $TenantId) {
        throw "Signed-in tenant $TenantId doesn't match -ConfirmTenant $ConfirmTenant; nothing was changed."
    }
    Write-Host 'Tenant confirmed by -ConfirmTenant.'
} else {
    $answer = Read-Host 'Create or update the seeding app in THIS tenant? [y/N]'
    if ($answer -notmatch '^(y|yes)$') { Write-Host 'Aborted; nothing was changed.'; exit 1 }
}

# --- 2. App registration and permissions --------------------------------------------------------------------------
$AppId = Invoke-Az @('ad', 'app', 'list', '--filter', "displayName eq '$AppName'", '--query', '[0].appId', '-o', 'tsv',
                     '--only-show-errors') -Read
if (-not $AppId) {
    if ($DryRun) { Write-Plan "create the app registration '$AppName', its permissions, service principal and consent"; exit 0 }
    Write-Host "Creating app registration '$AppName'..."
    $AppId = Invoke-Az @('ad', 'app', 'create', '--display-name', $AppName, '--sign-in-audience', 'AzureADMyOrg',
                         '--query', 'appId', '-o', 'tsv', '--only-show-errors')
} else {
    Write-Host "Reusing app registration '$AppName' (appId $AppId)."
}

$Requested = @((Invoke-Az @('ad', 'app', 'show', '--id', $AppId, '--query',
    "requiredResourceAccess[?resourceAppId=='$GraphAppId'].resourceAccess[].id", '-o', 'tsv', '--only-show-errors') -Read) -split "`r?`n" |
    Where-Object { $_ })
# One lookup of Microsoft Graph's service principal gives its object id and every application role id.
$GraphSp = Invoke-Az @('ad', 'sp', 'show', '--id', $GraphAppId, '--query', '{id:id,roles:appRoles[].{value:value,id:id}}',
                       '-o', 'json', '--only-show-errors') -Read | ConvertFrom-Json
$GraphSpId = $GraphSp.id
$RoleIds = @{}
$ToAdd = @()
foreach ($perm in $Permissions) {
    $roleId = ($GraphSp.roles | Where-Object { $_.value -eq $perm } | Select-Object -First 1)?.id
    if (-not $roleId) { throw "Microsoft Graph application permission '$perm' not found." }
    $RoleIds[$perm] = $roleId
    if ($Requested -contains $roleId) { Write-Host "  = $perm (already requested)" }
    else { $ToAdd += "$roleId=Role"; Write-Host "  + $perm" }
}
if ($ToAdd.Count -gt 0) {
    if ($DryRun) { Write-Plan "request $($ToAdd.Count) permission(s)" }
    else { Invoke-Az (@('ad', 'app', 'permission', 'add', '--id', $AppId, '--api', $GraphAppId, '--api-permissions') + $ToAdd +
                      @('--only-show-errors')) | Out-Null }
}

# --- 3. Service principal and admin consent -----------------------------------------------------------------------
$SpId = Invoke-Az @('ad', 'sp', 'list', '--filter', "appId eq '$AppId'", '--query', '[0].id', '-o', 'tsv', '--only-show-errors') -Read
if (-not $SpId) {
    if ($DryRun) { Write-Plan 'create the service principal and grant admin consent'; exit 0 }
    Write-Host 'Creating service principal...'
    $SpId = Invoke-Az @('ad', 'sp', 'create', '--id', $AppId, '--query', 'id', '-o', 'tsv', '--only-show-errors')
}

if ($DryRun) { Write-Host 'Checking admin consent (read only)...' }
else {
    Write-Host 'Granting admin consent...'
    $consented = $false
    foreach ($attempt in 1..6) {
        if ($null -ne (Invoke-Az @('ad', 'app', 'permission', 'admin-consent', '--id', $AppId, '--only-show-errors') -AllowFailure)) {
            $consented = $true; break
        }
        Write-Host "  consent not accepted yet (directory replication); retry $attempt/6 in 10 s..."
        Start-Sleep -Seconds 10
    }
    if (-not $consented) { Write-Host '  ! admin-consent did not succeed; checking role assignments directly.' }
}

$Granted = @((Invoke-Az @('rest', '--method', 'get', '--url',
    "https://graph.microsoft.com/v1.0/servicePrincipals/$SpId/appRoleAssignments",
    '--query', "value[?resourceId=='$GraphSpId'].appRoleId", '-o', 'tsv', '--only-show-errors') -Read) -split "`r?`n" | Where-Object { $_ })
$missing = $false
foreach ($perm in $Permissions) {
    if ($Granted -contains $RoleIds[$perm]) { Write-Host "  ok $perm"; continue }
    if ($DryRun) { Write-Plan "grant $perm"; continue }
    Write-Host "  granting $perm..."
    # A temp file avoids Windows quoting problems: PowerShell strips embedded double quotes when it calls az.cmd.
    $body = New-TemporaryFile
    try {
        Set-Content -LiteralPath $body -NoNewline -Encoding utf8NoBOM -Value (
            @{ principalId = $SpId; resourceId = $GraphSpId; appRoleId = $RoleIds[$perm] } | ConvertTo-Json -Compress)
        $result = Invoke-Az @('rest', '--method', 'post', '--url',
            "https://graph.microsoft.com/v1.0/servicePrincipals/$SpId/appRoleAssignments",
            '--headers', 'Content-Type=application/json', '--body', "@$($body.FullName)", '--only-show-errors') -AllowFailure
    } finally { Remove-Item -LiteralPath $body -ErrorAction SilentlyContinue }
    if ($null -ne $result) { Write-Host "  ok $perm (granted)" }
    elseif ($script:AzError -match 'already exists|MultipleObjectsWithSameKeyValue') {
        # The read above can lag behind consent (directory replication); the grant is already there.
        Write-Host "  ok $perm (already granted)"
    } else {
        Write-Host "  ! could not grant ${perm}: $($script:AzError.Substring(0, [Math]::Min(300, $script:AzError.Length)))"
        $missing = $true
    }
}
if ($missing) {
    throw "Some permissions lack admin consent. Ask a Global Administrator to grant consent for '$AppName' in the Entra admin center, then re-run."
}

# --- 4. Client secret -> .env ---------------------------------------------------------------------------------------
$endDate = (Get-Date).ToUniversalTime().AddDays($SecretDays).ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")
if ($DryRun) {
    Write-Plan "add a client secret that expires $endDate and write TENANT_ID, CLIENT_ID and CLIENT_SECRET to $EnvFile"
    Write-Host "`nDry run complete; nothing was changed."
    exit 0
}
Write-Host "Creating a client secret (expires $endDate)..."
$secret = Invoke-Az @('ad', 'app', 'credential', 'reset', '--id', $AppId, '--append', '--display-name',
                      "seed-m365 $(Get-Date -Format 'yyyy-MM-dd')", '--end-date', $endDate, '--query', 'password', '-o', 'tsv',
                      '--only-show-errors')
if (-not $secret) { throw 'Failed to create a client secret.' }

$lines = @()
if (Test-Path -LiteralPath $EnvFile) {
    $lines = @(Get-Content -LiteralPath $EnvFile | Where-Object { $_ -notmatch '^(export\s+)?(TENANT_ID|CLIENT_ID|CLIENT_SECRET)=' })
}
if (-not ($lines | Where-Object { $_ -match '^(export\s+)?TIMEZONE=' })) { $lines += 'TIMEZONE=Europe/Stockholm' }
$lines += "TENANT_ID=$TenantId", "CLIENT_ID=$AppId", "CLIENT_SECRET=$secret"
# UTF-8 without a byte-order mark and LF line endings, which the Python .env readers expect.
[IO.File]::WriteAllText($EnvFile, (($lines -join "`n") + "`n"), [Text.UTF8Encoding]::new($false))
Remove-Variable secret
if ($IsWindows) {
    $me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    icacls $EnvFile /inheritance:r /grant:r "${me}:(R,W)" | Out-Null
} else {
    chmod 600 $EnvFile
}

Write-Host ''
Write-Host 'Done.'
Write-Host "  App (client) ID : $AppId"
Write-Host "  Tenant ID       : $TenantId"
Write-Host "  Secret expires  : $endDate"
Write-Host "  Credentials     : $EnvFile (only you can read it; the secret was not displayed)"
Write-Host ''
Write-Host 'New secrets can take a minute to work. Next: .venv\Scripts\python scripts\seed_m365.py verify  (macOS: .venv/bin/python)'
Write-Host ''
Write-Host 'Cleanup after demo week (removes the app, its secrets and all its permissions):'
Write-Host "  az ad app delete --id $AppId"
