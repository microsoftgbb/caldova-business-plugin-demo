# Diagrams

Five diagrams explain the Caldova demo, and five focused views explain the
iq-template platform underneath it. Select an SVG for the full-size diagram; each
guide embeds the image beside its text equivalent.

The self-contained SVGs stay sharp at any zoom. Editable Excalidraw sources live
beside each image, with the same name.

## The Caldova demo

### Demo architecture

[![The Caldova Sales demo: a seller signs in to the web app, which forwards the seller's own token to the with-IQ or without-IQ Foundry agent. The with-IQ agent calls Work IQ as the seller: discover returns the Caldova Sales business plugin's entries, and fetch and retrieve read the sources it points to. Web IQ adds public context with public terms only.](caldova-architecture.svg)](caldova-architecture.svg)

### How an answer is made

[![Seven steps from the seller's question to a cited answer: load the business-plugins guidance, discover the plugin's entries, apply its skills, read the evidence, add public context and answer with sources.](answer-flow.svg)](answer-flow.svg)

### The Caldova Sales plugin

[![The plugin's top level, with How we sell, Who's who, Live numbers, Product & competition and Market, inherited by the Annterra Pharma, Kristos Pharma and Sabyn sections.](plugin-structure.svg)](plugin-structure.svg)

### Building the plugin from code

[![build_plugin.py takes plugin/plugin.json, plugin/spec.md and the skill files, looks up every identifier read-only and writes the plugin through the Fabric Playbook REST API.](plugin-build.svg)](plugin-build.svg)

### Setting up the demo

[![The nine runbook steps, from generating the data to preparing before each demo.](demo-setup.svg)](demo-setup.svg)

## The platform (iq-template)

### Platform architecture

[![Platform overview showing authoring, Fabric, Azure resources with Web IQ, and the two Foundry prompt agents with their Container Apps web app, with separate document, public-context, live-fact and optional Work IQ mail routes.](platform-architecture.svg)](platform-architecture.svg)

### Deployment flow

[![Ten stages from a derived repository through verified DEV readiness to publishing the Foundry prompt agents and building and deploying the Container Apps web app, with explicit approvals.](deployment-flow.svg)](deployment-flow.svg)

### Agent runtime

[![The Container Apps web app's server verifies the signed-in user's token and forwards it to two Foundry prompt agents. Only the with-IQ agent has tools: Fabric IQ and the optional Work IQ mail tool run as that user; Foundry IQ documents and Web IQ public context use the project's managed identity. Application Insights holds the app's and the agents' traces.](agent-runtime.svg)](agent-runtime.svg)

### Knowledge retrieval

[![Indexed OneLake document folders feed the agents' knowledge base; the optional live ontology source sits in a check-only knowledge base that only the runner's verify queries, and Web IQ feeds its own public-context knowledge base, with distinct indexing and end-user authorization.](knowledge-retrieval.svg)](knowledge-retrieval.svg)

### Fabric lifecycle

[![Git bootstrap and native DEV/TEST promotion, with four ordered Bootstrap groups, target-local data and a separately owned PROD release.](fabric-lifecycle.svg)](fabric-lifecycle.svg)

[Authoring guide](../diagram-authoring.md) | [Icon licenses](LICENSE)
