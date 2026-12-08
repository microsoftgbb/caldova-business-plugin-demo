# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Microsoft sellers and solution engineers who demo Microsoft IQ business plugins to customers, on a laptop or a
projector, signed in as the demo tenant's admin. The presenter asks; the room watches the agent work.

## Product Purpose

Caldova Sales assistant shows what a business plugin adds to an agent. The presenter asks a Foundry prompt agent about
a fictional customer account (Annterra Pharma), and the agent answers with the Caldova Sales plugin's skills and the
user's Microsoft 365 work through Work IQ, plus public context through Web IQ. Success: the audience sees which skills
and sources the agent used, can open any tool's query and response, and can check each fact against its source.
**Ask both** contrasts the same agent without IQ.

## Positioning

The answer comes from the presenter's own tenant through a published business plugin, and the work is inspectable:
the tool timeline shows each call's query and response, and every fact carries a source marker.

## Operating Context

- Live demos after the platform is deployed with the repository's runner; the app runs as one container on Azure
  Container Apps.
- Mock mode (`npm run dev:mock`) replays canned answers locally, with no sign-in and no Azure.
- The first Work IQ question needs a one-time consent. Warm answers take 30 to 80 seconds, so the waiting is part of
  the demo.

## Capabilities and Constraints

- Two agents: **with IQ** (the Work IQ MCP server, the plugin's skills and Web IQ) and **without IQ**. Ask one or both;
  follow-ups continue the agent's conversation.
- Answers are Markdown with a source marker after each fact (`[W1]` Work IQ, `[Web1]` public; the parser also reads
  the template's `[D1]` and `[F1]`), then *Sources* and *Steps*.
- Content-Security-Policy: scripts, styles and fonts from the app's own origin; images from it and `data:` URIs. No
  CDNs or external assets.
- The server verifies the user's token, holds no secret and stores no answer.

## Evidence on Hand

Every account, person, number and document is fictional: the demo tenant's seeded data, and the canned answers in
`src/mock/`. There are no real customers, testimonials or benchmarks, and none may be invented.

## Product Principles

- Show the work: each tool call, with its query and response, stays one click away.
- Every fact carries its source.
- Be plain about mode: mock answers and fictional data are always labelled.
- The demo has to read on whatever screen is in the room.

## Accessibility & Inclusion

The tool timeline is the accessible record of the agent's work; the constellation is decorative and hidden from
assistive technology. Status changes are announced in a live region, and reduced motion is respected.
