# Caldova Sales: Microsoft IQ business plugin demo

Demo assets for a customer demo of **Microsoft IQ business plugins**, built around one cross-industry story: a sales **customer meeting briefing**. The presenter asks *"I have a meeting with Annterra Pharma next week. Help me prepare."* in Microsoft Copilot, in the GitHub Copilot app/CLI and in a **web app whose Foundry agent uses the plugin through Work IQ**, and the curated business plugin *Caldova Sales* answers from the company's own skills, documents, mail, meetings, data and knowledge.

**8 Dec 2026: on the iq-template platform.** This repo is rebased on [microsoftgbb/iq-template](https://github.com/microsoftgbb/iq-template), which deploys Fabric, Foundry, Search, Web IQ and an Azure Container Apps web app. The web app asks a Foundry prompt agent on the **Copilot harness** with the Work IQ MCP tool (`discover`, `retrieve`, `fetch`), Web IQ and skills: `workiq-preview-1`, `business-plugins` and the plugin's own skills ([agents](agents/README.md), runbook step 8). The template's own docs are in `docs/` ([getting started](docs/getting-started.md)).

**v3 (7 Dec 2026): one account.** The presenter signs in everywhere as the Caldova admin (*Microsoft Administrator*), who is on the Annterra account team: a member of the account sites, copied on the threads and invited to the meetings. Daniella Booker remains the account owner in the story, and the other personas appear as people and senders, but nobody else signs in.

Everything runs in the fictional **Caldova** demo tenant, and all companies, people and figures are fictional.

> **[`CANON.md`](CANON.md) is the single source of truth.** Every name, number, date, file name, site and rule in this repo must match it. Change the canon first, then the content.

## Folder layout

```
playbooks-demo/
├─ HANDOFF.md                  current status, tenant inventory and next steps (start here on a new machine)
├─ CANON.md                    scenario canon: people, accounts, rules, sites, mail, meetings
├─ README.md                   this runbook
├─ AGENTS.md                   repository guidance for Copilot (template rules plus this demo's notes)
├─ internal/                   plan, test runs and agent brief (internal, private details); source guides stay out of git
├─ .env.example                credential/settings template (copy to .env; .env is gitignored)
├─ requirements.txt            python-docx, python-pptx, openpyxl, msal, requests (+ tzdata on Windows)
├─ content/
│  ├─ sharepoint/<site>/       sources for the SharePoint files: *.docx.md, *.pptx.md, *.xlsx/ (CANON §8, §11)
│  ├─ mail/                    threads.json (CANON §7) and events.json (CANON §6)
│  ├─ foundry-iq/              Foundry IQ knowledge-base documents (CANON §10)
│  └─ web-iq.md                public market-context pages for Web IQ
├─ data/                       synthetic commercial data: generate.py, check_anchors.py, csv/, model/ (CANON §9)
├─ skills/<name>/              master copies of the plugin skills, and the Foundry agent's skills:
│                              business-plugins and workiq-preview-1 (Work IQ preview skill)
├─ agents/                     the two Foundry prompt agents (with and without IQ) on the Copilot harness
├─ app/                        the web app: React page and Node server on Azure Container Apps (iq-template)
├─ infra/                      Terraform for the platform (iq-template); one ignored infra/terraform.tfvars
├─ workspace/                  the template's Fabric items (sample lakehouse and ontology), imported by the runner
├─ .github/skills/             Copilot skills, including deploy-platform and its runner (deploy.py)
├─ plugin/spec.md              the "Caldova Sales" plugin: texts, items and the 7 Dec portal build record
├─ plugin/plugin.json          the plugin's sections, groups, item names and sources, for build_plugin.py
├─ scripts/
│  ├─ build_office.py          content/sharepoint -> build/office (.docx, .pptx, .xlsx)
│  ├─ setup_seeding_app.sh     Entra app registration for Graph seeding -> .env (bash)
│  ├─ setup_seeding_app.ps1    the same in PowerShell 7, for Windows
│  ├─ qa_consistency.py        restricted-figure, persona and fact checks across the content
│  ├─ build_plugin.py          builds the plugin through the Fabric Playbook REST API: plan, apply, verify
│  ├─ iq_js.py                 generated the Playwright scripts for the 7 Dec portal build; its spec reader is shared
│  ├─ patch_workiq_skill.py    makes the workiq-preview-1 skill download business-plugin skills from production
│  ├─ docx2md.py               converts a .docx to Markdown (used for the internal source guides)
│  ├─ seed_config.json         the five Microsoft 365 groups/sites, owners and members (CANON §8)
│  ├─ seed_m365.py             groups, files, mail, events, verify (Microsoft Graph, app-only)
│  ├─ reset_demo.py            moves the "next week" meetings before each demo
│  ├─ load_fabric.py           Fabric workspace, lakehouse, Delta tables and semantic model
│  └─ create_kb.py             Foundry IQ knowledge base caldova-sales-knowledge
├─ build/office/<site>/        generated Office files (gitignored)
└─ docs/, deck/                prompts.md (test prompts and expected facts) and the template's platform docs; demo script and slides to come
```

## Prerequisites

- **Azure CLI signed in to the Caldova tenant**, as an administrator who can grant admin consent (Global Administrator or Privileged Role Administrator):
  ```bash
  az login --tenant <caldova-tenant-id> --allow-no-subscriptions
  az account show --query "{tenant:tenantId, user:user.name}"   # check before every scripted step
  ```
  `load_fabric.py` and `create_kb.py` also need the subscription that holds `<resource-group>` and the Fabric capacity `<fabric-capacity>`, which must be **running**. A principal outside the Caldova directory (likely subscription cost governance) suspends that capacity every night at about 23:36 UTC, so resume it first: `az resource invoke-action --action resume --ids $(az resource show -g <resource-group> -n <fabric-capacity> --resource-type Microsoft.Fabric/capacities --query id -o tsv)`. Fabric can report it as inactive for a minute after Azure shows it running.
- **Python virtual environment** with the packages in `requirements.txt`. Run every script with `.venv/bin/python`:
  ```bash
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # only if .venv doesn't exist yet
  ```
- **PowerShell 7** for the GitHub Copilot preview skill (`workiq-preview-1`), which the GitHub Copilot app and CLI use with the Work IQ MCP server:
  ```bash
  brew install --cask powershell && pwsh --version
  ```
  The skill calls `pwsh` by name. The preview cask (`powershell@preview`) installs `pwsh-preview` instead, so link it once: `ln -s /usr/local/microsoft/powershell/7-preview/pwsh ~/.local/bin/pwsh`.
  After installing the skill, patch it once: `.venv/bin/python scripts/patch_workiq_skill.py ~/.copilot/skills/workiq-preview-1`. Its guide sends artifact downloads to the test service, which fails with `REFERENCE_EXPIRED` against the production Work IQ server. The script is safe to re-run (`--check` reports the state).
- **Copilot settings in the Microsoft 365 admin center** (Copilot › Settings › View all), checked 7 Dec: *Copilot Frontier* on for all users; *Fabric data in Microsoft Copilot* for all users; **GitHub Copilot access (Frontier)** for all users. That last one was *No users*, which blocks Work IQ (and so business plugins) in GitHub Copilot; only a Global Administrator can change it.

### On Windows

The scripts run on Windows too. Differences from the commands in this README:
- Run Python as `.venv\Scripts\python` instead of `.venv/bin/python`, and create the venv with `py -3.13 -m venv .venv`.
- Set Python's UTF-8 mode once: `$env:PYTHONUTF8 = 1; setx PYTHONUTF8 1` (then restart the GitHub Copilot app so it inherits it).
- Create the seeding app or a new secret with `pwsh scripts\setup_seeding_app.ps1 -ConfirmTenant <caldova-tenant-id>`. Add `-DryRun` for a read-only check. Don't run the bash version in Git Bash: `az` output there carries CR characters.
- Install PowerShell 7 with `winget install --id Microsoft.PowerShell`. The preview skill finds `pwsh` on PATH.
- Keep the working copy outside OneDrive, so `.venv/` and `build/` don't sync.

[`HANDOFF.md`](HANDOFF.md) §5–§6 has the full Windows and GitHub Copilot app setup.

Every script is idempotent (safe to re-run). The Python scripts that change the tenant or Azure (`seed_m365.py`, `reset_demo.py`, `load_fabric.py`, `create_kb.py`, `build_plugin.py`) have a `--dry-run` that needs no network access or credentials. The setup scripts ask you to confirm the tenant instead, or take it as an argument.

## End-to-end runbook

Run from the project root, in this order. Seed Microsoft 365 a day before curating the plugin, so search has time to index the files, mail and meetings.

### 1. Generate and check the commercial data

```bash
.venv/bin/python data/generate.py
.venv/bin/python data/check_anchors.py      # every CANON §4 anchor and the at-risk rule must pass
```

### 2. Build the SharePoint Office files

```bash
.venv/bin/python scripts/build_office.py --src content/sharepoint --out build/office --clean
```

Converts each `*.docx.md` to Word, each `*.pptx.md` to a 16:9 PowerPoint deck (speaker notes after `Notes:`), and each `*.xlsx/` folder of `NN-Sheet Name.csv` files to an Excel workbook, following CANON §11. It prints every file it builds plus any convention warnings with line numbers; add `--strict` to fail on warnings. `--clean` first removes Office files left over from earlier builds, so renamed documents aren't uploaded twice.

### 3. Create the Graph seeding app

```bash
bash scripts/setup_seeding_app.sh
# without an interactive terminal, pin the tenant instead of answering the prompt:
# bash scripts/setup_seeding_app.sh --confirm-tenant <caldova-tenant-id>
# Windows: pwsh scripts\setup_seeding_app.ps1 -ConfirmTenant <caldova-tenant-id>   (-DryRun: read-only check)
```

Asks you to confirm the signed-in tenant, then creates or reuses the app registration **Caldova Demo Seeder** with Microsoft Graph application permissions (Group.ReadWrite.All, Sites.ReadWrite.All, Files.ReadWrite.All, Mail.ReadWrite, Mail.Send, Calendars.ReadWrite, User.Read.All), grants admin consent, and writes `TENANT_ID`, `CLIENT_ID` and a 30-day `CLIENT_SECRET` to `.env` (mode 600; the secret is never printed). It ends by printing the `az ad app delete` cleanup command. These permissions cover every mailbox and site in the tenant. `reset_demo.py` uses the app to move the meetings before each demo, so keep it through demo week, then delete it.

### 4. Seed Microsoft 365 (Work IQ sources)

```bash
.venv/bin/python scripts/seed_m365.py --dry-run all   # optional: print every planned Graph call
.venv/bin/python scripts/seed_m365.py groups          # then wait: it polls until each site exists
.venv/bin/python scripts/seed_m365.py files
.venv/bin/python scripts/seed_m365.py mail
.venv/bin/python scripts/seed_m365.py events
.venv/bin/python scripts/seed_m365.py verify
```

| Step | What it does |
|---|---|
| `groups` | Creates or reuses the five private Microsoft 365 groups from `scripts/seed_config.json` (Caldova Sales Hub, KA - Annterra Pharma, KA - Kristos Pharma, KA - Sabyn, Caldova Deal Desk) with their owners and members, then waits (up to `--wait-minutes`, default 15) until each group's SharePoint document library exists. Site provisioning can take several minutes; if it times out, run `groups` again later. Users are resolved by exact display name (CANON §2). `--prune` removes owners and members who aren't in the config. |
| `files` | Uploads `build/office/<folder>/*` to the root of each group's document library, overwriting existing files. Fails with a clear message if `build/office` is missing (run step 2). |
| `mail` | Sends the CANON §7 threads from `content/mail/threads.json` in order: the first message with `sendMail`, then each reply as a real reply-all from the replier's mailbox once the message has arrived (Karin Blair is added as cc on Daisy Phillips's reply). Threads that already exist are skipped, so a re-run resumes where it stopped. Messages carry real send dates. |
| `events` | Creates the CANON §6 meetings as their organizers, with attendees, location and Teams links. The Q3 QBR and the Sabyn review keep their fixed dates; the Q4 QBR, internal prep and Kristos planning go to **next week** (Tuesday 10:00, Monday 15:00, Thursday 14:00, Europe/Stockholm). An existing meeting with the same subject is moved instead of duplicated. |
| `verify` | Prints each group's owners and members (and flags unexpected ones), file counts against CANON §8, the mail threads and replies found, and the meetings found. |

Useful options: `--only ka-annterra-pharma,annterra-q4-qbr` limits a run to some sites, threads or meetings; `--date YYYY-MM-DD` places relative meetings as if it were that day; `seed_m365.py COMMAND --help` lists the rest. The config adds the admin (the v3 presenter) to Caldova Sales Hub and the three KA sites, but **not to Caldova Deal Desk**, so no floor price can reach an answer. `mail` re-sends a thread when any of its recipients lacks a copy (that's how the admin was added on cc), and `events` adds missing attendees to existing meetings. (v2 also relied on Daniella Booker not being in Caldova Deal Desk and Kian Lambert not being in KA - Annterra Pharma.)

### 5. Load the Fabric IQ data

```bash
.venv/bin/python scripts/load_fabric.py --dry-run
.venv/bin/python scripts/load_fabric.py --semantic-model \
  --grant "Cassandra Dunn,David Power,Daniella Booker,Kian Lambert,Serena Ribeiro" --build-permission
```

Creates or reuses the workspace **Caldova Sales Data** on capacity `<fabric-capacity>` and the lakehouse **CaldovaCommercial**, uploads `data/csv/*.csv` and loads them as Delta tables. `--semantic-model` creates the **Caldova Commercial** semantic model from `data/model/tmdl`; if that deployment fails, `--model-source tables` creates a tables-only model instead, and you add the relationships and paste `data/model/measures.dax` in the web UI. `--grant` adds the personas who use the model (curators, sellers and RevOps) as workspace Viewers, and `--build-permission` also gives them Read and Build on the model; in v3 only the admin, who owns the workspace, queries it. See `--help` for the other options.

### 6. Create the Foundry IQ knowledge base

1. **Preview:** `.venv/bin/python scripts/create_kb.py --dry-run` prints every planned call and payload.
2. **Create:** `.venv/bin/python scripts/create_kb.py` creates or updates the index, the knowledge source and the knowledge base.
3. **Test:** `.venv/bin/python scripts/create_kb.py --verify` runs a test retrieval as you.
4. **Grant:** `.venv/bin/python scripts/create_kb.py --print-grants` prints the `az role assignment create` commands that let the personas query the knowledge base as themselves. Run its output as an **Owner** (or User Access Administrator) of the search service.
5. **Check each persona:** wait about 10 minutes for the role assignments to apply. Then each persona signs in with `az login` as themselves and runs `.venv/bin/python scripts/create_kb.py --verify`. In v3 only the admin queries it; the admin already has Search Index Data Reader on `<search-service>`.

The script builds `caldova-sales-knowledge` on `<search-service>` from `content/foundry-iq/*.md`, reusing the model deployments in `<ai-services-account>`. The defaults match CANON §10; override them with flags or the optional `AZURE_*` and `FOUNDRY_IQ_KB_NAME` settings in `.env` (see `.env.example`).

> The knowledge base is demoed in **GitHub Copilot**, because Microsoft Copilot doesn't answer from Foundry IQ knowledge bases yet.

### 7. Build the business plugin

```bash
.venv/bin/python scripts/build_plugin.py --dry-run apply   # offline: the 33 items that would be written
.venv/bin/python scripts/build_plugin.py plan              # look up every source and diff against the plugin
.venv/bin/python scripts/build_plugin.py apply             # create or update, then verify
```

Builds *Caldova Sales* in *Microsoft IQ workspace* through the Fabric Playbook REST API (preview), as the signed-in az user, who becomes its curator. The sections, groups, item names and sources come from [`plugin/plugin.json`](plugin/plugin.json); the description and every Summary and When to use come from [`plugin/spec.md`](plugin/spec.md). Skills are uploaded from `skills/`. Files, sites, mail, meetings and people are looked up, read-only, in the curator's own mailbox, calendar, sites and directory through the seeding app (step 3); the semantic model (step 5) and the knowledge base (step 6) by name. `apply` writes only what differs, then verifies, so re-run it after editing a skill or a text, or after a meeting is recreated; `verify` checks without writing, and `--prune` also deletes items the manifest doesn't list. A new plugin is active for its creator; `activate` and `deactivate --name "<plugin>"` change only your own preference.

The API has no endorsement setting: set **Promoted** on the item in Fabric (⋯ › Settings › Endorsement). It accepts a sensitivity label only when a plugin is created; the build sets none. `getDefinition` isn't supported for plugins yet, so they can't go through Git or deployment pipelines. A renamed or deleted plugin's name stays reserved for some minutes, and `apply` waits for it. The first build, on 7 Dec, was done by hand in the portal (spec §5, with Playwright scripts from `scripts/iq_js.py`).

### 8. Deploy the web app and its Foundry agents

The template's deterministic runner deploys everything: Entra registrations and consent, the platform, the Fabric bootstrap, knowledge, verification, the skills and agents, and the app ([deployment skill](.github/skills/deploy-platform/SKILL.md), [getting started](docs/getting-started.md)). This deployment, `caldova-sales`, runs in Sweden Central with the app in North Europe (`app_location`: Sweden Central refused new Container Apps environments on 8 Dec), Work IQ on, and **local Terraform state on the deploying machine** (`infra/terraform.tfstate`, `.artifacts/deploy/`).

1. One-time inputs in the ignored `infra/terraform.tfvars`: `web_iq_terms_accepted = true`, `work_iq_enabled = true`, `app_location = "northeurope"`.
2. The Web IQ key: link the deployed Web IQ resource at https://webiq.microsoft.ai/profiles, create a Web Search-enabled key and store it in the macOS Keychain (`security add-generic-password -a "$USER" -s caldova-sales-webiq -w`, which prompts for it).
3. Run the runner, reading the key from the Keychain so it never appears in a command line, chat or file:
   ```bash
   set +x
   WEB_IQ_API_KEY="$(security find-generic-password -a "$USER" -s caldova-sales-webiq -w)" \
     python3 .github/skills/deploy-platform/scripts/deploy.py up --json --non-interactive \
     --subscription <caldova-subscription-id> --local-state --yes
   ```
   `--yes` approves non-destructive plans and actions; anything that deletes or replaces a resource still stops. The agent phase publishes the skills in `skills/` that `agents/scenario-with-iq/skills.json` names, then the agents, pinning the skill versions.
4. Open the app URL the runner reports, sign in as the admin, ask the hero question **With IQ**, accept the Work IQ consent card once, and ask again. **Ask both** shows the answer without the plugin.

### 9. Before each demo

```bash
.venv/bin/python scripts/reset_demo.py --dry-run
.venv/bin/python scripts/reset_demo.py
```

Moves the relative meetings (Q4 QBR Tuesday 10:00–11:30, internal prep Monday 15:00–15:45, Kristos planning Thursday 14:00–15:00) to **next week**, counted from today in Europe/Stockholm, by updating each organizer's meeting; attendees receive the update. `--date YYYY-MM-DD` plans from another day and `--week-offset N` picks another week. If a meeting is missing, run `seed_m365.py events`. Then resume the capacity if it's suspended (HANDOFF §4) and warm up each surface with the hero prompt, because the first answer after activation is slow.

The seeding secret expires 30 days after step 3. Re-run `scripts/setup_seeding_app.sh` to get a new one; it reuses the existing app.

## Cleanup

1. **Delete the Microsoft 365 groups.** This also deletes their SharePoint sites and files; deleted groups stay restorable for 30 days.
   ```bash
   for nick in sales-hub ka-annterra-pharma ka-kristos-pharma ka-sabyn deal-desk; do
     id="$(az ad group list --filter "mailNickname eq '$nick'" --query '[0].id' -o tsv)"
     [ -n "$id" ] && az ad group delete --group "$id" && echo "deleted $nick"
   done
   ```
   Seeded mail and meetings live in the personas' and the admin's mailboxes; delete them in Outlook if needed.
2. **Delete the seeding app registration** (removes its secret and permissions), then remove `TENANT_ID`, `CLIENT_ID` and `CLIENT_SECRET` from `.env`:
   ```bash
   az ad app delete --id "$(grep '^CLIENT_ID=' .env | cut -d= -f2)"
   ```
3. **Optionally delete the Fabric workspace** *Caldova Sales Data* (lakehouse and semantic model). In the Fabric portal: workspace settings → *Remove this workspace*. Or:
   ```bash
   ws="$(az rest --method get --resource https://api.fabric.microsoft.com \
     --url https://api.fabric.microsoft.com/v1/workspaces \
     --query "value[?displayName=='Caldova Sales Data'].id | [0]" -o tsv)"
   az rest --method delete --resource https://api.fabric.microsoft.com --url "https://api.fabric.microsoft.com/v1/workspaces/$ws"
   ```
   This doesn't touch the shared capacity or the plugin, which lives in the *Microsoft IQ workspace*. During demo week, deactivate the plugin rather than deleting items (deleted items can reappear).
4. **Optionally delete the Foundry IQ objects** (`caldova-sales-knowledge` and its knowledge source and index) on `<search-service>` in the Azure portal.

## Notes and troubleshooting

- **Time zone.** Meeting times are computed in Europe/Stockholm (`TIMEZONE` in `.env`). Graph receives the equivalent Windows zone, `W. Europe Standard Time`, because its calendar API doesn't list the IANA name `Europe/Stockholm`.
- **403 Authorization_RequestDenied** from `seed_m365.py`: admin consent is missing or still replicating. Re-run `scripts/setup_seeding_app.sh`, wait a minute and retry.
- **"site isn't ready"** from `files`: SharePoint is still provisioning the group's site. Run `seed_m365.py groups` again; it waits for the library.
- **Mail timeout**: a reply waits up to `--mail-timeout` seconds (default 300) for the previous message to arrive. Re-run `mail`; sent messages are skipped and the thread resumes.
- **Throttling**: Graph 429/503 responses are retried after the `Retry-After` interval.
- **Secrets**: credentials only come from `.env` or environment variables. `.env` is gitignored; never commit it or paste the secret anywhere.
