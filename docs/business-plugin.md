# The Caldova Sales business plugin

A **business plugin** is an organization's curated guidance for a domain in Microsoft IQ (preview). It holds skills that encode the organization's methods and rules, plus pointers to the mail, meetings, people, documents, data and public pages that matter, each with a curator's summary of when to use it. In the Fabric REST API, a business plugin is a `Playbook` item. Agents reach it through Work IQ, whose `discover` returns the entries that apply to a task, for the signed-in user only.

*Caldova Sales* is this demo's plugin. It lives in *Microsoft IQ workspace* and is built from code by [`scripts/build_plugin.py`](../scripts/build_plugin.py).

## What's in it

[![The Caldova Sales plugin: a top level with How we sell (three skills, two files), Who's who (four people), Live numbers (the Caldova Commercial semantic model), Product & competition (a knowledge base) and Market (two public pages), inherited by the Annterra Pharma (12 items), Kristos Pharma (4) and Sabyn (4) sections.](diagrams/plugin-structure.svg)](diagrams/plugin-structure.svg)

The top level holds the guidance every account shares: the selling method, the discount rules, the at-risk definition, the live numbers, product knowledge, market news and who's who. Each key account gets its own section, which inherits the top level and adds the account's plan, contract, QBRs, mail and contacts. Account rules override company defaults: Annterra's rules skill, for example, replaces the company discount matrix for Annterra.

| Item type | Count | What it points to |
|---|---|---|
| Skill | 4 | `customer-meeting-prep`, `discount-approval`, `at-risk-renewal` and `annterra-account-rules`, uploaded from [`skills/`](../skills/) |
| Work IQ file | 7 | Documents in the Caldova Sales Hub and KA sites, such as account plans, the contract summary and the QBR deck |
| Work IQ site | 1 | The *KA - Sabyn* site |
| Work IQ mail | 7 | The newest message of each thread, and the Q3 QBR invitation |
| Work IQ meeting | 3 | The Q4 QBR, the Kristos 2027 planning meeting and the Sabyn partnership review |
| Work IQ person | 7 | Caldova's people and each account's contacts |
| Fabric IQ semantic model | 1 | *Caldova Commercial*, in the *Caldova Sales Data* workspace |
| Foundry IQ knowledge base | 1 | *caldova-sales-knowledge*, with product and competitive documents |
| Web IQ page | 2 | EMA news and the EU pharmaceutical legislation page |

Every item has a curator's text with two parts, *Summary* and *When to use*, which Work IQ matches to the task. [`plugin/spec.md`](../plugin/spec.md) §3 holds all 33 texts.

In the Microsoft IQ portal, the top level lists its groups and items, and each section shows what it adds to what it inherits:

| Top level | The Annterra Pharma section |
|---|---|
| ![The Caldova Sales plugin in the Microsoft IQ portal: its description, 13 items curated at the top level and the How we sell group.](images/iq-portal-plugin.png) | ![The Annterra Pharma section: its description, 12 items curated here and 13 inherited, the Account rules group with the Annterra Pharma account rules skill and the Plan & contract group.](images/iq-portal-section.png) |

## How the agent uses it

The with-IQ agent calls Work IQ `discover` first, with the seller's request as the intent. Discover returns the plugin's entries that fit the task. Each entry has an opaque `urn:microsoft-iq:playbook:…` identifier, a blank display name and the curator's text in `data.summary`:

![A Work IQ discover response in the app's tool timeline: an entry with a urn:microsoft-iq:playbook identifier, the type application/vnd.microsoft.agent-instructions+json and a summary that begins with "## Summary" and "## When to use".](images/app-discover-response.png)

From there:

- **Skills.** The agent has the plugin's four skills attached, alongside `business-plugins`, which explains how to use discovered entries, and `workiq-preview-1`. Work IQ's preview skill downloads a plugin's skill files with a shell, which the Foundry runtime doesn't offer, so the attached copies stand in. They're the same files the plugin is built from.
- **Mail and meetings.** The agent reads a referenced message or meeting with Work IQ `fetch`. Mail IDs are long and repetitive, and the agent has miscopied them, so each email item's summary also states the message's exact subject in a `Mail subject:` line. If a `fetch` by ID fails, the `business-plugins` skill has the agent filter its mail by that subject instead of retyping the ID.
- **Documents.** The agent reads passages with Work IQ `retrieve`, by document title.
- **Identity.** Work IQ runs as the signed-in seller through the `work-iq` connection's identity passthrough. The plugin points to sources; it never grants access to them.
- **Activation.** A plugin takes part in a user's answers only while it's active for that user. A new plugin is active for its creator; [`build_plugin.py`](../scripts/build_plugin.py) `activate` and `deactivate` change your own setting.

## Building it from code

[![build_plugin.py takes plugin/plugin.json, plugin/spec.md and the skill files, looks up every identifier read-only through Microsoft Graph and Fabric, and writes the plugin item, its sections and groups and each context through the Fabric Playbook REST API. plan diffs, apply writes what differs and verifies, verify reads everything back.](diagrams/plugin-build.svg)](diagrams/plugin-build.svg)

```bash
.venv/bin/python scripts/build_plugin.py --dry-run apply   # offline: the 33 items that would be written
.venv/bin/python scripts/build_plugin.py plan              # look up every source and diff against the plugin
.venv/bin/python scripts/build_plugin.py apply             # create or update, then verify
.venv/bin/python scripts/build_plugin.py verify            # read everything back; exit 1 on any difference
```

Run it as the signed-in Azure CLI user who should curate the plugin, with the seeding app's credentials in `.env` (runbook [step 3](runbook.md#3-create-the-graph-seeding-app)). `apply` writes only what differs, so re-run it after you edit a skill, a text or the manifest, or after a meeting is recreated. Items, groups and sections that the manifest doesn't list are reported, and deleted only with `--prune`.

[`plugin/plugin.json`](../plugin/plugin.json) holds the structure. Each item names its context and exactly one logical source:

```json
{"id": "T-03", "name": "At-risk renewal", "skill": "at-risk-renewal"}
{"id": "AN-02", "name": "Annterra Pharma - Account Plan FY27",
 "file": {"site": "ka-annterra-pharma", "path": "Annterra Pharma - Account Plan FY27.docx"}}
{"id": "AN-08", "name": "RE Annterra renewal 2027–2029 pricing expectations",
 "mail": "Annterra renewal 2027–2029: pricing expectations"}
```

The `id` joins the item to its texts in the spec. The script looks up each source's physical identifiers when it runs, so no tenant ID is stored:

| Source | Reference the API stores | How the script finds it |
|---|---|---|
| `skill` | Uploaded Markdown, stored as a ZIP that holds `<name>.md` | `skills/<name>/SKILL.md` |
| `file` | Work IQ file: `SPO_<base64url(site collection, web, list)>_<drive item>` and the extension | The group's site, drive, list and item through Microsoft Graph |
| `site` | Work IQ site: the Graph site ID | The group's root site through Microsoft Graph |
| `mail` | Work IQ mail: the Graph message ID in the curator's mailbox. The summary gets the message's exact subject, as a `Mail subject:` line after the Summary paragraph | The newest message whose subject is the thread's subject or its reply |
| `meeting` | Work IQ meeting: the iCalUId and the organizer's address | The curator's calendar, by subject |
| `person` | Work IQ person: `<objectId>@<tenantId>` | The directory, by display name |
| `semanticModel` | Fabric IQ semantic model: workspace and item IDs | Fabric, by workspace and model name |
| `knowledgeBase` | Foundry IQ knowledge base: service, name and API version | The manifest; `--search-service` overrides the service |
| `web` | Web IQ page: the URL | The manifest |

Graph look-ups use the seeding app, read-only; Fabric calls use your Azure CLI sign-in. Before the code-built plugin replaced the portal build on 9 December, `plan` against the portal build found every looked-up identifier identical. The only difference was a trailing newline on three summaries.

## The Playbook REST API (preview)

[Microsoft Learn: Playbook REST API](https://learn.microsoft.com/rest/api/fabric/playbook/items). The script uses these operations, all under `/v1/workspaces/{workspaceId}/playbooks`:

| Operation | Call |
|---|---|
| List, create, update | `GET`, `POST`, `PATCH /{playbookId}`: name and description (up to 256 characters) |
| Sections | `PUT /{id}/sections/{plugin}/{section}?resource=section`, with a description |
| Groups | `PUT /{id}/sections/{plugin}[/{section}]/_context/{group}?resource=group` |
| Contexts | `PUT …/_context/{group}/{name}.md?resource=context`: a `summary`, plus uploaded `content` or a `reference` |
| Read back | `GET` the same paths; `include=content` returns a context's stored package |
| Your activation | `GET` and `PATCH /{id}/userPreference` with `{"active": true}` |

What we learned building *Caldova Sales*:

- **No definitions yet.** `getDefinition` returns `400 OperationNotSupportedForItem` for every plugin in this tenant, including new ones. Even where it works, the definition lists only section names, and `updateDefinition` deletes the sections it omits. So plugins can't go through Git or deployment pipelines; the script is the deployment path.
- **One summary field.** The portal's two fields are stored as one Markdown summary, `## Summary` then `## When to use`, at most 2,048 bytes.
- **Names stay reserved.** After a rename or delete, the old name is refused for some minutes with a retriable `409 ItemDisplayNameNotAvailableYet`; `apply` waits and retries.
- **Uploaded skills can be read back.** `include=content` returns the stored package, so the repository copy can be checked against the plugin.
- **The portal lags.** A plugin deleted through the API can stay listed in the Microsoft IQ portal for a while after Fabric stops returning it.
- **Not in the API.** Endorsement isn't settable; set **Promoted** in Fabric (item ⋯ › Settings). A sensitivity label can only be given when the plugin is created; this build sets none.

## Verify it

- `build_plugin.py verify` reads every section, group and context back and compares it with the manifest and the spec.
- **Before and after:** with the plugin switched off for the admin, the app's Work IQ `discover` returned no entries; switched on, it returned the plugin's entries again (9 December).
- The [prompt sheet](prompts.md) and [`plugin/spec.md`](../plugin/spec.md) §6 trace each test prompt to the items it should hit.
