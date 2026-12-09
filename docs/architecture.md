# Architecture

The Caldova demo runs on the [iq-template](https://github.com/microsoftgbb/iq-template) platform. This page starts with the demo's own route, from the seller's question to the business plugin, then describes the platform underneath.

## The demo's route

[![The Caldova Sales demo: a seller signs in to the web app, which forwards the seller's own token to the with-IQ or without-IQ Foundry agent. The with-IQ agent calls Work IQ as the seller: discover returns the Caldova Sales business plugin's entries, and fetch and retrieve read the mail, meetings, files and people it points to. Web IQ adds public context with public terms only.](diagrams/caldova-architecture.svg)](diagrams/caldova-architecture.svg)

Select the image for the full-size SVG. Arrows show who calls whom. [How an answer is made](#how-an-answer-is-made) follows one question through it.

[Editable Excalidraw source](diagrams/caldova-architecture.excalidraw) | [All diagrams](diagrams/README.md)

| Component | What it does in the demo | Source of truth |
| --- | --- | --- |
| Seller | The presenter, signed in as the Caldova admin, who is on the Annterra account team (plan v3: one account). | [`CANON.md`](../CANON.md) §2 |
| Web app | The *Caldova Sales assistant*: a React page and a Node server in one container on Azure Container Apps. The server verifies each user's Foundry token and forwards it to the agent the user chose, inside a Foundry conversation. It holds no secret. | [`app/`](../app/README.md), [`infra/app.tf`](../infra/app.tf) |
| With IQ agent | A Foundry prompt agent on the Copilot harness with three tools: Work IQ (`discover`, `retrieve`, `fetch`), the Web IQ public-context knowledge base (`knowledge_base_retrieve`) and the harness's file reads, used only to read its skills. Six skills: `workiq-preview-1`, `business-plugins` and the plugin's four. | [`agents/scenario-with-iq/`](../agents/README.md) |
| Without IQ agent | The same model, harness and instructions with no tools or skills, for comparison. | [`agents/scenario-without-iq/`](../agents/README.md) |
| Work IQ | Work IQ's MCP server on the `work-iq` connection. It runs as the signed-in user, so `discover` returns only the plugin entries that user can use, and `fetch` and `retrieve` read only what the user can open. | [`infra/work_iq.tf`](../infra/work_iq.tf) |
| Caldova Sales business plugin | A Fabric `Playbook` item in *Microsoft IQ workspace*: the top level and three account sections, 33 items. Built from code. | [The business plugin](business-plugin.md), [`plugin/`](../plugin/) |
| Microsoft 365 sources | The Caldova Sales Hub and KA sites and their files, the mail threads, the meetings and the people the plugin points to. | [`content/`](../content/), [`scripts/seed_m365.py`](../scripts/seed_m365.py) |
| Caldova Commercial | The semantic model with the synthetic commercial data, in the *Caldova Sales Data* workspace. The plugin references it; the web app's agent has no Fabric IQ tool to query it. | [`data/`](../data/), [`scripts/load_fabric.py`](../scripts/load_fabric.py) |
| caldova-sales-knowledge | The Foundry IQ knowledge base with product and competitive documents. The plugin references it; the web app's agent has no tool for it. | [`content/foundry-iq/`](../content/foundry-iq/), [`scripts/create_kb.py`](../scripts/create_kb.py) |
| Web IQ | Public market context, through the project's public-context knowledge base. | [`infra/web_iq.tf`](../infra/web_iq.tf) |

### Identities

| Path | Identity | What it can reach |
| --- | --- | --- |
| Browser → web app → agent | The user's own token for `https://ai.azure.com/user_impersonation`, verified by the app's server | Only the two agents the app's settings name |
| Agent → Work IQ | The signed-in user, through the `work-iq` connection's identity passthrough | The plugin entries, mail, meetings, files and people that user can open; the plugin never grants source access |
| Agent → Web IQ | The Foundry project's managed identity, through the public-context knowledge base | Public pages; queries carry public terms only |
| Building the plugin | The Azure CLI user, who becomes its curator, for Fabric; the seeding app, read-only, for Microsoft Graph look-ups | The *Microsoft IQ workspace* and the curator's own mailbox, calendar and sites |

### How an answer is made

[![Seven steps: the seller asks; the business-plugins skill says to discover first; Work IQ discover returns the plugin's entries; skills such as customer-meeting-prep and annterra-account-rules set the format and the rules; fetch and retrieve read the evidence as the seller; Web IQ adds public context; the agent answers with a source marker after each fact, then Sources and Steps.](diagrams/answer-flow.svg)](diagrams/answer-flow.svg)

The app shows every call in the answer's tool timeline, with its query and response, and its *Context in play* panel lights the plugin's skills and sources as the agent uses them.

[Editable Excalidraw source](diagrams/answer-flow.excalidraw)

## Reply format

The agents share one set of instructions, so both answer in the same Markdown
format, in three parts:

1. **The answer**: the direct answer first, in bold, with a source marker right
   after each fact. When a skill defines a format, such as the meeting brief's
   eight sections, every section stays, with the gap written under its heading.
   Public-web findings start with the label "Public context, not company
   guidance". The answer ends with Gaps & assumptions when something couldn't be
   read or confirmed.
2. **Sources**: a line "Sources", then one line per marker.
3. **Steps**: a line "Steps", then a numbered list of the tools and skills used,
   what each was asked and what it found, or that none was used.

| Marker | Source line | IQ |
| --- | --- | --- |
| `[W1]` | `[W1] <plugin entry, Outlook, meeting or document> · <title or subject> · <sender or owner> · <date> · <link>` | Work IQ: a business plugin entry, a mail message, a meeting or a document |
| `[Web1]` | `[Web1] <page title> · <site> · <URL>` | Web IQ: public context |

In the app, each marker becomes a chip, and Sources lists the line behind it:

![The end of a With IQ brief: a paragraph labelled "Public context, not company guidance" with a Web1 chip, Gaps & assumptions, and the Sources list with W1 to W4 lines for a meeting invite, two mail threads and a document, each with its link.](images/app-answer-sources.png)

The agents never use Foundry's own `【1:2†source】` citations, and never write a
marker for a tool they lack or didn't call. There is no JSON contract to validate.
The app's parser, [`app/src/live/reply.ts`](../app/src/live/reply.ts), also reads
the template's `[D1]` (Fabric IQ) and `[F1]` (Foundry IQ) markers. It accepts the
section headings plain, bold, as Markdown headings or with a trailing colon, and
treats a reply without them as all answer. Its renderer escapes everything, allows
a small Markdown subset and turns markers into IQ-colored chips. Change the
[shared instructions](../agents/scenario-with-iq/instructions.md), the parser and
its tests, and the mock answers in
[`app/src/mock/client.ts`](../app/src/mock/client.ts) together.

## The platform underneath

The deterministic runner deploys the template's whole DEV baseline, and the demo's route uses part of it. In this repository the with-IQ agent has only the Work IQ and Web IQ tools: the template's sample lakehouse, its Site/Asset ontology and the documents knowledge base are deployed and checked by the runner's `verify` phase, but they don't feed the Caldova answers. Both the business plugin and its sources live outside this platform, in *Microsoft IQ workspace*, *Caldova Sales Data* and the Caldova Microsoft 365 tenant.

[![Platform overview showing authoring, Fabric, Azure resources with Web IQ, and the two Foundry prompt agents with their Container Apps web app, with separate document, public-context, live-fact and optional Work IQ mail routes.](diagrams/platform-architecture.svg)](diagrams/platform-architecture.svg)

The template's platform overview: the *intended derived-project DEV baseline after bootstrap, knowledge wiring and the agents and app stage*, not a report of deployed resources. The [deployment flow](deployment-flow.md) shows how these components become ready.

### Focused views

| View | What it makes explicit |
| --- | --- |
| [Agent runtime and identity](runtime-integration.md#runtime-at-a-glance) | Browser sign-in, the app's token-verifying server, the two prompt agents, which identity each IQ tool uses, and where the traces go. |
| [Knowledge retrieval](ontology-knowledge.md#two-retrieval-paths) | Indexed document folders, the check-only live ontology source and the Web IQ public-context base, their model dependencies and the two authorization layers. |
| [Fabric bootstrap and promotion](../cicd/README.md) | Five portable Git items, seed/bind ordering and target-local data across DEV, TEST and separately provisioned PROD. |

### Components and ownership

| Component | What it contributes | Source of truth |
| --- | --- | --- |
| GitHub repository | Infrastructure configuration, five portable Fabric item definitions, the agent definitions, the app and native release guidance. | [`infra/`](../infra/), [`workspace/`](../workspace/), [`agents/`](../agents/README.md), [`app/`](../app/README.md), [`cicd/`](../cicd/README.md) |
| GitHub Copilot App / CLI | Guided configuration and deployment through repository skills, with a Codespaces/devcontainer toolchain for Terraform, Azure CLI, the web app and the IQ Copilot packages. | [Developer setup](development.md) |
| Microsoft Entra | Deployment-user app registration, delegated scopes and authorized clients; the app's single-page sign-in registration for the delegated Foundry scope; with Work IQ, the public-client registration of Foundry's `work-iq` connection. The deploying administrator grants their consent (the runner does it as them; another administrator only if Entra refuses); each user's sign-in and tool consent are separate. | [`infra/identity.tf`](../infra/identity.tf), [`infra/app.tf`](../infra/app.tf), [`infra/work_iq.tf`](../infra/work_iq.tf), [identity bootstrap](getting-started.md#3-bootstrap-the-fabric-user-auth-application) |
| Microsoft Fabric | One capacity shared by DEV and TEST, workspace roles and native deployment pipeline. Native bootstrap needs no PAT; Git sync and its credentials connection are opt-in. | [`infra/fabric.tf`](../infra/fabric.tf) |
| Fabric DEV items | `Scenario` lakehouse, `SeedScenario`, `ScenarioOntology`, `BindScenario` and the `Bootstrap` deployment plan. Notebooks insert missing demo content and bind to the current workspace's lakehouse through its SQL analytics endpoint. | [`workspace/`](../workspace/), [bootstrap and promotion](../cicd/README.md) |
| Azure AI Search / Foundry IQ | Search service (serverless preview by default); one indexed OneLake source per knowledge folder; the agents' knowledge base; a check-only knowledge base holding the live ontology sources; and the Web IQ public-context source and knowledge base. All are Search data-plane resources. | [`infra/knowledge.tf`](../infra/knowledge.tf), [`infra/web_iq.tf`](../infra/web_iq.tf) |
| Microsoft Foundry | Account, project, the `agent`, `chat` and `embedding` model deployments, and the project connections: Search, the knowledge-base and public-context MCP connections using the project managed identity, Fabric IQ `UserEntraToken` connections, Application Insights and, with Work IQ, the `work-iq` OAuth connection. | [`infra/foundry.tf`](../infra/foundry.tf), [`infra/monitoring.tf`](../infra/monitoring.tf) |
| Web IQ | Global G3 account, portal AppID linking and public-search verification; the agents reach it only through the public-context knowledge base, whose source holds the key. | [`infra/web_iq.tf`](../infra/web_iq.tf), [runtime details](runtime-integration.md#web-iq) |
| Foundry prompt agents | `<project>-with-iq`, on the Copilot harness with the Work IQ (business plugins) and Web IQ tools and the business-plugin skills, and `<project>-without-iq`, with no tools or skills: one model, harness and set of instructions. Published by the runner from the reviewed definitions, not by Terraform. | [`agents/`](../agents/README.md), [step 7](getting-started.md#7-create-the-agents-and-app) |
| Azure Container Apps web app | The React page and its Node server in one container. The server verifies each user's Foundry token and forwards it to the variant's agent endpoint, inside a Foundry conversation. Terraform owns the registry, environment, container app, identity and sign-in registration; the runner builds the image. | [`app/`](../app/README.md), [`infra/app.tf`](../infra/app.tf), [runtime integration](runtime-integration.md) |
| Monitoring | Log Analytics and one Application Insights resource that accepts Entra ID only, for the app's value-free spans and Foundry's traces of the agent runs; Foundry's message content goes only to the protected `AppGenAIContent` table. | [`infra/monitoring.tf`](../infra/monitoring.tf), [traces and telemetry](runtime-integration.md#traces-and-telemetry) |

Terraform owns infrastructure, registrations, connections and role assignments, not the Git-owned lakehouse or ontology definitions or the agent versions. The Azure resource group contains the capacity, Foundry, Search, Web IQ, container registry, monitoring and Container Apps resources; Fabric workspaces/items and Entra objects have their own service boundaries.

One explicitly selected region is the default. Approved `fabric_location`,
`search_location` and `app_location` overrides allow a service-specific region without moving
existing Foundry resources; `service_locations` reports the effective choices.
Overrides require a cross-region data-handling and cost review, not an automatic
capacity workaround.

### Knowledge paths

| Path | Data and behavior | Identity |
| --- | --- | --- |
| **Indexed documents** | Each `knowledge_folders` entry, such as `documents` for the DEV lakehouse's `Files/documents` with `starter.txt`, feeds its own `indexedOneLake` source, checked every five minutes with the embedding model. The documents knowledge base holds only the attached folders and answers at minimal effort with extractive passages. The lakehouse's Tables area isn't indexed. | Search's managed identity has **Contributor on DEV only** and access to the Foundry models. Its MCP connection uses the project's managed identity; the Caldova agents have no tool for it. |
| **Live ontology** | The template's with-IQ agent queries the bound Site/Asset ontology through native **Fabric IQ**; the Caldova agents have no Fabric IQ tool, though the runner still needs the connection to publish them. A registered `fabricOntology` source also queries it at request time, but only in the check-only knowledge base that the runner's `verify` uses. Neither copies tables into an index. | Fabric IQ runs as the signed-in user (`UserEntraToken`). The Search source needs an **end-user Search-audience token** in `x-ms-query-source-authorization`. |
| **Public context** | Web IQ is the only source of the separate public-context knowledge base, so no document question triggers a web search. | The agents read it as the project's managed identity; Search calls Web IQ with the key it holds. Queries carry public terms only. |

The public-context and check-only knowledge bases use the `chat` model for query planning and answer synthesis; the agents run on their own `agent` deployment. The project's managed identity authenticates to Search; it does **not** replace the end-user token that live ontology queries need. With Work IQ, the agent reads the business plugin and the user's own Microsoft 365 content through Work IQ's MCP server, as that user.

Knowledge sources, knowledge bases and their MCP connections remain disabled while `knowledge_lakehouse_id` is null. After DEV bootstrap, Terraform uses physical DEV item GUIDs to look up the Git-owned items. An empty `knowledge_ontologies` map selects document-only retrieval: without a Fabric IQ connection, the agent phase can't publish the with-IQ agent. See [ontology knowledge and runtime authentication](ontology-knowledge.md).

### Reading the boundaries

In this overview, arrows point toward the consuming component: Files feed Search, models support retrieval, and document evidence, public context and live facts reach the prompt agents. The live-facts path bypasses Search through the native Fabric IQ tool; the separate [knowledge retrieval view](ontology-knowledge.md#two-retrieval-paths) explains Search's check-only live ontology source. The [runtime view](runtime-integration.md#runtime-at-a-glance) shows invocation direction instead.

The agents are published after DEV readiness, outside Terraform state, and the app's container is created once its image exists. In the template, the with-IQ agent reads live ontology facts and, with Work IQ, mail with the signed-in user's identity, and documents and public context with the project's managed identity; in this demo it reads Work IQ as the user and public context as the project. The diagram's Fabric group is a service boundary, not an Azure resource group: the capacity is an Azure resource, while Fabric workspaces and items live in Fabric.

TEST is provisioned but stays empty until a reviewed native promotion. Imports, Git sync and deployment pipelines carry definitions, not OneLake data; every promoted target needs its own binding. The agents and app serve DEV only. PROD, production ingestion, the scenario workflow, other users' access and production hardening belong to the derived project. The baseline is billable, uses authenticated public endpoints and includes preview features; see [getting started](getting-started.md#keep-in-mind).

### Reference architectures

The template builds on Microsoft's [Fabric capacity quickstart](https://github.com/microsoft/fabric-terraform-quickstart/tree/main/quickstarts/102-fabric-capacity), [Foundry Terraform guidance](https://learn.microsoft.com/azure/foundry/how-to/create-resource-terraform?tabs=azapi), and [OneLake knowledge-source documentation](https://learn.microsoft.com/azure/search/agentic-knowledge-source-how-to-onelake).

[Editable Excalidraw source](diagrams/platform-architecture.excalidraw) | [Authoring and icon sources](diagram-authoring.md)
