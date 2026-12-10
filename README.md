# Caldova Sales: a Microsoft IQ business plugin demo

A seller at **Caldova**, a fictional pharmaceutical distributor, asks *"I have a meeting with Annterra Pharma next week. Help me prepare."* An agent answers with a cited meeting brief in the company's own format. It gets there through Caldova's **Microsoft IQ business plugin**: the house methods and account rules as skills, and pointers to the right mail, meetings, documents and people, all read as that seller.

![The Caldova Sales assistant: a question box with With IQ, Without IQ and Ask both, five sample questions, and the "Context in play" panel that draws the Caldova Sales plugin with its skills and sources.](docs/images/app-home.png)

Everything here is fictional: the Caldova tenant and its companies, people, documents, mail and figures. [`CANON.md`](CANON.md) is the single source of truth for every name, number and date. This repository is internal working material; keep it private.

**On this page:** [The demo](#the-demo) · [How it works](#how-it-works) · [The business plugin](#the-business-plugin) · [Set it up](#set-it-up) · [Run the demo](#run-the-demo) · [Repository](#repository) · [Documentation](#documentation) · [Status and limits](#status-and-limits) · [Disclaimer](#disclaimer)

## The demo

The presenter signs in to the **Caldova Sales assistant** as the Caldova admin, who is on the Annterra account team, and asks the sample questions. Each question can go to two Foundry prompt agents that share one model and one set of instructions:

- **With IQ** reaches the *Caldova Sales* business plugin through Work IQ, follows the plugin's skills and adds public context from Web IQ.
- **Without IQ** has no tools or skills: the same model on its own.

**Ask both** shows them side by side. Asked whether the Annterra renewal is at risk, the agent with the plugin applies Caldova's at-risk definition to the dated sources and explains why; without it, the same model declines to guess.

![Ask both for "Is the Annterra renewal at risk? Why?": on the left the With IQ agent's tool calls, the business-plugins, at-risk-renewal and annterra-account-rules skills and Work IQ discover, fetch and retrieve; on the right the Without IQ agent says it can't confirm without the plugin's sources.](docs/images/app-compare.png)

For the hero question, the brief follows the house format, with a source marker after every fact. It anchors on the Q4 QBR invite, applies Annterra's account rules (prices fixed until 31 December 2027, so no discount on the customer's 8% ask) and flags the renewal as at risk.

![The With IQ brief: a bold direct answer, then Account snapshot, People & relationships, Since the last meeting, Pipeline & renewal, Risks & issues and Talking points, each fact followed by a W source chip.](docs/images/app-answer-brief.png)

The [prompt sheet](docs/prompts.md) lists every demo question with the facts its answer must contain.

## How it works

[![The Caldova Sales demo: a seller signs in to the web app, which forwards the seller's own token to the with-IQ or without-IQ Foundry agent. The with-IQ agent calls Work IQ as the seller: discover returns the Caldova Sales business plugin's entries, and fetch and retrieve read the mail, meetings, files and people it points to. Web IQ adds public context with public terms only.](docs/diagrams/caldova-architecture.svg)](docs/diagrams/caldova-architecture.svg)

| Part | What it does | Where it lives |
|---|---|---|
| Web app | The *Caldova Sales assistant*: a React page and a Node server on Azure Container Apps. The seller signs in with Microsoft Entra; the server checks the token and forwards it to the agent the seller chose. It holds no secret. | [`app/`](app/README.md) |
| Agents | Two Foundry prompt agents on the Copilot harness. The with-IQ agent has the Work IQ tool (`discover`, `retrieve`, `fetch`, read-only), Web IQ public context and six skills: `workiq-preview-1`, `business-plugins` and the plugin's four. | [`agents/`](agents/README.md), [`skills/`](skills/) |
| Business plugin | *Caldova Sales*, a Fabric `Playbook` item in *Microsoft IQ workspace*, built from code. | [`plugin/`](plugin/), [`scripts/build_plugin.py`](scripts/build_plugin.py) |
| Sources | Sites, files, mail, meetings and people in the Caldova Microsoft 365 tenant; the *Caldova Commercial* semantic model (Fabric IQ) and the *caldova-sales-knowledge* knowledge base (Foundry IQ). | [`content/`](content/), [`data/`](data/), [`scripts/`](scripts/) |
| Platform | Fabric, Foundry, Azure AI Search, Web IQ, Container Apps and monitoring, deployed by the iq-template runner. | [`infra/`](infra/), [architecture](docs/architecture.md) |

Work IQ runs as the signed-in seller, so the plugin surfaces only what that seller can open. Web IQ queries carry public terms only.

### How an answer is made

[![Seven steps: the seller asks; the business-plugins skill says to discover first; Work IQ discover returns the plugin's entries; skills such as customer-meeting-prep and annterra-account-rules set the format and the rules; fetch and retrieve read the evidence as the seller; Web IQ adds public context; the agent answers with a source marker after each fact, then Sources and Steps.](docs/diagrams/answer-flow.svg)](docs/diagrams/answer-flow.svg)

The app shows each step as it happens. The tool timeline lists every call with its query and response, and the *Context in play* panel lights the plugin's skills and sources as they're used.

| While it works | When it's done |
|---|---|
| ![The answer in progress: the business-plugins skill and two Work IQ discover calls in the timeline, and "Discovering the Caldova Sales plugin" in the Context in play panel.](docs/images/app-working.png) | ![The finished timeline: business-plugins, two discover calls, two fetch calls, retrieve and a Web IQ knowledge-base retrieval, each with its query and response.](docs/images/app-answer-timeline.png) |

Expand a call's **Response** to see what the plugin returned, and open **Sources** for the mail, meeting or document behind each marker. The [architecture](docs/architecture.md) covers the identities, the reply format and the platform underneath.

## The business plugin

[![The Caldova Sales plugin: a top level with How we sell (three skills, two files), Who's who (four people), Live numbers (the Caldova Commercial semantic model), Product & competition (a knowledge base) and Market (two public pages), inherited by the Annterra Pharma (12 items), Kristos Pharma (4) and Sabyn (4) sections.](docs/diagrams/plugin-structure.svg)](docs/diagrams/plugin-structure.svg)

*Caldova Sales* holds company-wide guidance at the top level and adds a section per key account; an account's rules override the company defaults. Each of its 33 items carries a curator's summary and when-to-use text, which Work IQ `discover` matches to the task. This is the plugin in the Microsoft IQ portal:

![The Caldova Sales plugin in the Microsoft IQ portal: its description, 13 items curated at the top level and the How we sell group with the At risk renewal and Customer meeting prep skills and two Work IQ files.](docs/images/iq-portal-plugin.png)

The plugin is **built from code**. [`scripts/build_plugin.py`](scripts/build_plugin.py) reads its structure and sources from [`plugin/plugin.json`](plugin/plugin.json) and its texts from [`plugin/spec.md`](plugin/spec.md), looks up every physical ID, and writes only what differs through the Fabric Playbook REST API (preview):

```bash
.venv/bin/python scripts/build_plugin.py plan     # look up every source and show what differs
.venv/bin/python scripts/build_plugin.py apply    # create or update the plugin, then verify it
```

[The business plugin](docs/business-plugin.md) explains its structure, how the agent uses it and how the build works.

## Set it up

[![The nine setup steps in order: generate the data, build the Office files, create the seeding app, seed Microsoft 365, load the Fabric IQ data, create the knowledge base, build the business plugin, deploy the platform, and prepare before each demo.](docs/diagrams/demo-setup.svg)](docs/diagrams/demo-setup.svg)

The [runbook](docs/runbook.md) has the prerequisites and every command. In short:

| Step | What it does | Script |
|---|---|---|
| 1 | Generate and check the synthetic commercial data | `data/generate.py`, `data/check_anchors.py` |
| 2 | Build the SharePoint Word, PowerPoint and Excel files | `scripts/build_office.py` |
| 3 | Create the Graph seeding app and its secret in `.env` | `scripts/setup_seeding_app.sh` |
| 4 | Seed Microsoft 365: sites, files, mail threads and meetings | `scripts/seed_m365.py` |
| 5 | Load the lakehouse and the *Caldova Commercial* semantic model | `scripts/load_fabric.py` |
| 6 | Create the *caldova-sales-knowledge* knowledge base | `scripts/create_kb.py` |
| 7 | Build the *Caldova Sales* business plugin | `scripts/build_plugin.py` |
| 8 | Deploy the platform, the two agents and the web app | `.github/skills/deploy-platform/scripts/deploy.py` |
| 9 | Before each demo: move the meetings to next week and resume the capacity | `scripts/reset_demo.py` |

## Run the demo

1. **Before the session:** run `reset_demo.py`, resume the Fabric capacity, and ask the hero question once to warm up ([runbook step 9](docs/runbook.md#9-before-each-demo)).
2. **Ask:** sign in to the web app as the Caldova admin, choose **With IQ** and ask the hero question. Accept the Work IQ consent card the first time.
3. **Show the evidence:** open the timeline, a `discover` response and the Sources. Then use **Ask both** on the renewal-risk question, the 8% discount ask and the EU pharma question ([prompt sheet](docs/prompts.md)).

[`HANDOFF.md`](HANDOFF.md) has the current status, the tenant inventory and the next steps.

## Repository

```
playbooks-demo/
├─ README.md                   this page
├─ HANDOFF.md                  current status, tenant inventory and next steps (start here on a new machine)
├─ CANON.md                    scenario canon: people, accounts, rules, sites, mail, meetings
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
├─ plugin/
│  ├─ plugin.json              the plugin's sections, groups, item names and sources, for build_plugin.py
│  └─ spec.md                  the plugin's texts and the record of the 7 Dec portal build
├─ skills/<name>/              master copies of the plugin skills, and the Foundry agent's skills:
│                              business-plugins and workiq-preview-1 (Work IQ preview skill)
├─ agents/                     the two Foundry prompt agents (with and without IQ) on the Copilot harness
├─ app/                        the web app: React page and Node server on Azure Container Apps
├─ scripts/
│  ├─ build_office.py          content/sharepoint -> build/office (.docx, .pptx, .xlsx)
│  ├─ setup_seeding_app.sh     Entra app registration for Graph seeding -> .env (bash)
│  ├─ setup_seeding_app.ps1    the same in PowerShell 7, for Windows
│  ├─ seed_config.json         the five Microsoft 365 groups/sites, owners and members (CANON §8)
│  ├─ seed_m365.py             groups, files, mail, events, verify (Microsoft Graph, app-only)
│  ├─ load_fabric.py           Fabric workspace, lakehouse, Delta tables and semantic model
│  ├─ create_kb.py             Foundry IQ knowledge base caldova-sales-knowledge
│  ├─ build_plugin.py          builds the plugin through the Fabric Playbook REST API: plan, apply, verify
│  ├─ reset_demo.py            moves the "next week" meetings before each demo
│  ├─ qa_consistency.py        restricted-figure, persona and fact checks across the content
│  ├─ iq_js.py                 generated the Playwright scripts for the 7 Dec portal build; its spec reader is shared
│  ├─ patch_workiq_skill.py    makes the workiq-preview-1 skill download business-plugin skills from production
│  └─ docx2md.py               converts a .docx to Markdown (used for the internal source guides)
├─ docs/                       runbook, architecture, business plugin, prompt sheet, images/ and diagrams/,
│                              plus the platform's guides from iq-template
├─ infra/                      Terraform for the platform (iq-template); one ignored infra/terraform.tfvars
├─ workspace/                  the template's Fabric items (sample lakehouse and ontology), imported by the runner
├─ cicd/                       the template's native Fabric Git, bootstrap and promotion guidance
├─ .github/skills/             Copilot skills, including deploy-platform and its runner (deploy.py)
└─ build/office/<site>/        generated Office files (gitignored)
```

## Documentation

| Guide | What it covers |
|---|---|
| [Runbook](docs/runbook.md) | Prerequisites, the nine setup steps, cleanup and troubleshooting |
| [Architecture](docs/architecture.md) | The demo's route, its identities, the reply format and the platform underneath |
| [The business plugin](docs/business-plugin.md) | Structure, how the agent uses it, the build from code and the Playbook API |
| [Prompt sheet](docs/prompts.md) | Demo questions and the facts each answer must contain |
| [`CANON.md`](CANON.md) | The scenario canon: people, accounts, figures, sites, mail and meetings |
| [`plugin/spec.md`](plugin/spec.md) | The plugin's texts and the record of its first, manual build |
| [`HANDOFF.md`](HANDOFF.md) | Status, tenant inventory and next steps |

The platform comes from [iq-template](https://github.com/microsoftgbb/iq-template). Its reference guides are listed in the [docs index](docs/README.md): getting started, the deployment flow, developer setup, runtime integration, scenario authoring, ontology knowledge, Copilot tooling, diagram authoring and the [manual preparation checklist](preparation.md).

## Status and limits

- **Previews.** Microsoft IQ business plugins and the Fabric Playbook API, the Work IQ MCP server, Web IQ, Foundry IQ and the Foundry Copilot harness are previews. They can change or stop working without notice.
- **One account.** Only the Caldova admin signs in (plan v3), so isolation between users isn't demonstrated.
- **Answers vary.** The agent sometimes relies on a discovered summary instead of loading a skill in full, or answers too literally: asked what Aisha said, it often gives only her claim, so follow up with "Where does that claim stand now?". Check the timeline before you quote an answer.
- **No live numbers in the app.** The agent has no Fabric IQ tool, so revenue figures come from the account plan rather than the *Caldova Commercial* model.
- **Endorsement by hand.** The Playbook API can't set the plugin's endorsement; set **Promoted** in Fabric.

## Disclaimer

This repository is a demo for development and evaluation. It is not supported under any Microsoft standard support program or service, and it is provided AS IS without warranty of any kind. Microsoft further disclaims all implied warranties including, without limitation, any implied warranties of merchantability or of fitness for a particular purpose. The entire risk arising out of the use or performance of the demo and its documentation remains with you. In no event shall Microsoft, its authors, or anyone else involved in the creation, production, or delivery of the demo be liable for any damages whatsoever (including, without limitation, damages for loss of business profits, business interruption, loss of business information, or other pecuniary loss) arising out of the use of or inability to use the demo or its documentation, even if Microsoft has been advised of the possibility of such damages.

You use the demo at your own risk. In particular, you are responsible for:

- **Costs:** it creates billable Azure and Fabric resources, such as Fabric capacity, Azure AI Search, Foundry models, Container Apps, the container registry, Application Insights, Web IQ and Work IQ's Copilot Credits, that incur charges until you [clean up](docs/runbook.md#cleanup). Check pricing and quota first.
- **Preview features:** see [Status and limits](#status-and-limits). Previews are subject to the [Supplemental Terms of Use for Microsoft Azure Previews](https://azure.microsoft.com/support/legal/preview-supplemental-terms/) and their own terms.
- **Your tenant and data:** setup registers Entra applications, needs administrator consent and assigns roles. The seeding app holds tenant-wide Microsoft Graph application permissions; delete it after demo week. Use a demo tenant with fictional data only.
- **Security and production use:** this is a demo with authenticated public endpoints, not a hardened production system.
- **AI output and automation:** AI models and agents, including Copilot, can produce inaccurate or inappropriate output, and Copilot can run deployment commands for you. Check their output and every plan before you approve it.
- **Third-party components:** the tools, packages, plugins and services that the demo installs or calls have their own licenses, terms and privacy statements, and some collect usage data.
