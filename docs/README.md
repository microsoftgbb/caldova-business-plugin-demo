# Documentation

Start with the [README](../README.md), which shows what the demo does and how it works.

## The Caldova demo

| Guide | What it covers |
| --- | --- |
| [Runbook](runbook.md) | Prerequisites, the nine setup steps, cleanup and troubleshooting |
| [Architecture](architecture.md) | The demo's route, its identities, the reply format and the platform underneath |
| [The business plugin](business-plugin.md) | Structure, how the agent uses it, building it from code and the Playbook REST API |
| [Prompt sheet](prompts.md) | Demo questions and the facts each answer must contain |
| [Diagrams](diagrams/README.md) | Every diagram, with its editable Excalidraw source |

The screenshots in [`images/`](images/) were captured on 9 December 2026 from the fresh deployment's web app, signed in as the Caldova admin, and from the Microsoft IQ portal.

## The platform (from iq-template)

These guides come with the [iq-template](https://github.com/microsoftgbb/iq-template) platform the demo runs on. In this repository, deploying the platform is [runbook step 8](runbook.md#8-deploy-the-web-app-and-its-foundry-agents).

| Guide | What it covers |
| --- | --- |
| [Getting started](getting-started.md) | The canonical guide to deploying the platform |
| [Deployment flow](deployment-flow.md) | The deployment stages and their approval gates |
| [Developer setup](development.md) | Codespaces, the devcontainer, the Copilot app and CLI, and the deterministic runner |
| [Runtime integration](runtime-integration.md) | The web app, the agents, their identities, traces and troubleshooting |
| [Scenario authoring](scenario-authoring.md) | The template's contract for adding a scenario |
| [Ontology knowledge](ontology-knowledge.md) | The template's sample ontology, its binding and the two retrieval paths |
| [Copilot tooling](copilot-tooling.md) | The pinned IQ and Fabric Copilot packages |
| [Diagram authoring](diagram-authoring.md) | How the diagrams are drawn and exported, and where the icons come from |
| [Manual preparation](../preparation.md) | What the deployer prepares before running the runner |
