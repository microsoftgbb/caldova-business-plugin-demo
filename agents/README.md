# Caldova Sales assistant (Foundry prompt agents on the Copilot harness)

> [!IMPORTANT]
> **Fictional sample.** Caldova, its customers, people, contracts and figures are invented to
> demonstrate Microsoft IQ business plugins. They are not commercial guidance.

One Foundry prompt agent definition in two variants: the same model, harness, instructions and
question, with only the tools and skills changing, so the app can compare an answer with the
*Caldova Sales* business plugin against one without. Both run on the **Microsoft Copilot harness**
(preview), the managed runtime that gives a prompt agent skills. The agents run with the signed-in
user's token, which the app forwards: Work IQ acts as that user, and the agents read the Web IQ
knowledge base as the Foundry project.

| Variant | Directory | Runner key | Agent name | Display name | Tools | Skills |
| --- | --- | --- | --- | --- | --- | --- |
| With IQ | `scenario-with-iq/` | `with_iq` | `<project>-with-iq` | Caldova Sales assistant – with IQ | Work IQ (when enabled), Web IQ public context; harness file reads only | `business-plugins` and the plugin's four skills |
| Without IQ | `scenario-without-iq/` | `without_iq` | `<project>-without-iq` | Caldova Sales assistant – without IQ | None; every harness built-in tool off | None |

Terraform names each variant in its `foundry_agents` output and gives the names to the container
app as `AGENT_WITH_IQ` and `AGENT_WITHOUT_IQ`. A harness agent is invoked only on its own agent
endpoint, inside a conversation; the app does both ([runtime integration](../docs/runtime-integration.md)).

## Files

| File | Variants | Purpose |
| --- | --- | --- |
| `agent.json` | All, byte-identical | The agent version's `description` (`{{agent_display_name}}`) and `definition`: `kind: prompt`, the model deployment (`{{agent_model_deployment}}`), `harness: {type: microsoft_copilot_preview}` and the reasoning effort (`{{agent_reasoning_effort}}`). |
| `instructions.md` | All, byte-identical | The shared instructions, sent as the definition's `instructions`. They hold no account facts: those reach the agent only through its tools and skills. |
| `tools/CopilotBuiltIns.json` | All | The harness's built-in tools (`microsoft_copilot_toolset_preview`): off by default, with only `filesystem_read` on for the with-IQ variant, to read its skills. No shell, web fetch, file writes or subagents. |
| `tools/WorkIQ.json` | With IQ, when Work IQ is enabled | `work_iq`: Work IQ's MCP server on the `work-iq` connection, as the user, allowing only `discover`, `retrieve` and `fetch`. |
| `tools/WebIQPublicContext.json` | With IQ | `web_iq_public_context`: the `<project>-public-context` knowledge base, whose only source is Web IQ, allowing only `knowledge_base_retrieve`, as the project. |
| `skills.json` | With IQ | The skills the agent references, by name, from the repository's [`skills/`](../skills/) directory. |

An MCP tool file holds exactly `type: mcp`, its `server_label`, `server_description`, `server_url`,
`project_connection_id`, `allowed_tools` and `require_approval: never`, and no headers: every tool
authenticates through its project connection, so no definition holds a credential. The built-in
toolset must keep `default_config: {enabled: false}` and may only enable named built-in tools, so a
new built-in never reaches the agent unreviewed. The runner fills the placeholders from Terraform
outputs and refuses any other placeholder:

| Placeholders | Terraform output |
| --- | --- |
| `agent_display_name` | `foundry_agents.<variant>.display_name` |
| `agent_model_deployment`, `agent_reasoning_effort` | `agent_settings` (`model_deployment`, `reasoning_effort`; a null effort drops the setting) |
| `public_context_mcp_endpoint`, `public_context_connection` | `foundry_tool_connections.public_context` |
| `work_iq_mail_mcp_endpoint`, `work_iq_mail_connection` | `foundry_tool_connections.work_iq_mail`, null when Work IQ is disabled |

The template's Fabric IQ ontology and Foundry IQ knowledge tools are off this agent: the platform
still provisions them with the template's sample data, and their placeholders stay available.

## Tools, skills and instructions

- **Work IQ** finds the business plugin's entries with `discover`, then reads what they point to:
  `fetch` for a mail message or a meeting, `retrieve` with the `grounding` strategy for a document.
  Work IQ's server also offers tools that act, so the tool allows only these three.
- **Web IQ public context** is for public, general context only, such as EU pharmaceutical
  regulation. A query never names a customer, product or person.
- **`business-plugins`** is this agent's guide to Work IQ's tools for a business plugin: discover first,
  how to follow each entry type, and that the agent can't download a plugin's skill artifacts (no shell
  and no user token), so it uses the attached copies of the plugin's skills instead.
- **The Work IQ preview skill** (`workiq-preview-1`), which the GitHub Copilot app and CLI use, isn't
  part of this repository. If you have it from the Work IQ preview, you can add it under `skills/` and
  list it in `scenario-with-iq/skills.json`; `business-plugins` defers to it for the tools' general use.
- **`customer-meeting-prep`, `discount-approval`, `at-risk-renewal`, `annterra-account-rules`** are
  copies of the plugin's own skills, published from the same files the plugin was built from. The
  agent uses one only when `discover` returns it for the request: the plugin decides which rules apply.

The instructions name the tools and skills, then the rules (cite only sources received in the
conversation, never fill a gap from memory, never disclose price floors, read-only), then the reply
format: a Markdown answer with a marker after each fact (`[W1]` a Work IQ source: a plugin entry,
mail, meeting or document; `[Web1]` public context), a *Sources* line per marker and a numbered
*Steps* list of the tools and skills used. The app shows the markers as source chips. They stay
within 8,000 characters and contain no braces.

## Work IQ is optional

`WorkIQ` is the only optional tool (`OPTIONAL_TOOLS` in `foundry_agent.py`). With Terraform's
`work_iq_enabled = false` there is no Work IQ registration, connection or tool. This demo needs it:
a Microsoft 365 mailbox per user, a Copilot Credits spending policy that covers the Work IQ API,
which bills custom agents' Work IQ calls even for users with a Microsoft 365 Copilot licence,
administrator consent to `WorkIQAgent.Ask` and `offline_access`, and each user's one-time consent
([Work IQ](../docs/getting-started.md#work-iq)).

## Deploy and check

The deployment runner's `agent` phase publishes the skills and agents after DEV readiness, outside
Terraform state ([deployment skill](../.github/skills/deploy-platform/SKILL.md)):

1. `foundry_agent.py` renders each variant with Terraform's outputs, leaving out `WorkIQ` unless
   Work IQ is enabled, and records the definition's sha256 in the agent's metadata. A skill counts by
   its files' sha256, not by the version Foundry gives it.
2. The runner finds, for each skill, a live version holding its reviewed files: its own receipt, or
   the default version's content. After one `agent-publish` approval it publishes each missing or
   changed skill as a new default version (multipart upload of its files), then creates each missing
   agent or publishes a new version of each changed one, pinning the skill versions. The harness is
   chosen when an agent is created and can't be added to an existing agent.
3. It reads every agent back and reports it ready only when its latest version carries the reviewed
   digest. Each user still consents to Work IQ on their first question in the app.

Check and preview the definitions offline, without Azure:

```sh
python3 .github/skills/deploy-platform/scripts/foundry_agent.py validate
python3 .github/skills/deploy-platform/scripts/foundry_agent.py render \
  --source agents/scenario-with-iq --variant with_iq --values <placeholder-values.json>
```

`validate` loads every variant, including the optional tool and every skill, and checks that the
shared files are byte-identical. When you change a definition or a skill, keep every MCP tool
read-only with its exact allow-list and no approval step, keep the built-in tools off except what a
variant needs, then run `python3 -B -m unittest discover -s .github/skills/deploy-platform/tests`.
Never add a tool, widen an allow-list, enable a built-in tool or add a credential to pass a check.
