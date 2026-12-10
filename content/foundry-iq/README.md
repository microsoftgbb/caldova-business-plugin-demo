# Foundry IQ knowledge base: caldova-sales-knowledge

These Markdown files are the source for the Foundry IQ knowledge base **`caldova-sales-knowledge`** on the demo's Azure AI Search service (`AZURE_SEARCH_SERVICE` in `.env`). In the *Caldova Sales* business plugin, it's the company-level item in the **Product & competition** group (T-07 in `plugin/spec.md`).

## Purpose

- Give agents grounded, citable answers about Caldova's products, competitors, objection handling, customer proof points and customer-interaction rules.
- Keep account-specific facts out: they live in each account's section and the *Caldova Commercial* model. Approval rules live in the Sales Hub's *Discount and Approval Matrix FY27*, and floor prices only in the restricted Deal desk section.
- Contain no clinical, efficacy, safety or dosing claims, and no patient data.

## Documents

| File | Contents |
|---|---|
| `product-caldenza.md` | Caldenza product sheet: positioning, 10-pack at €4,800 list, 2–8 °C cold chain, ordering and lead times, VMI, patient support |
| `product-ostravir.md` | Ostravir product sheet (launched June 2026): 28-tablet pack at €1,150 list, ordering, supply allocation, launch-support package |
| `product-onvexa-pipeline.md` | Onvexa pipeline status (in registration, expected launch Q2 2027) and its compliance notice |
| `battlecard-caldenza-vs-merrocept.md` | Caldenza vs Merrowind Biologics' Merrocept: positioning, objections, proof points, landmines, what not to say |
| `battlecard-ostravir-vs-tellavir.md` | Ostravir vs Tellaro Pharma's Tellavir, in the same structure |
| `objection-handling-guide.md` | Price, late deliveries, competitor offers and switching costs, plus the rule for accounts with account-specific terms |
| `case-study-lamna-healthcare-vmi.md` | Lamna Healthcare cuts stock-outs with Caldova VMI (operational metrics only) |
| `case-study-northwind-health-ostravir.md` | Northwind Health's Ostravir onboarding in its hospital channel (operational and adoption metrics only) |
| `customer-interaction-policy.md` | Gifts and hospitality, competition law, unapproved products, documenting interactions, escalation contacts |

This README describes the knowledge base. It isn't indexed.

## Plugin text

The Summary and When-to-use text below match T-07 in `plugin/spec.md`. Paste them over the generated text in the IQ portal.

**Summary**

> Caldova's product and competitive knowledge: product sheets for Caldenza, Ostravir and Onvexa (in registration, not approved); battlecards for Caldenza vs Merrocept and Ostravir vs Tellavir; an objection-handling guide; two case studies (Lamna Healthcare VMI; Northwind Health Ostravir onboarding); and the customer-interaction policy. It has no account data, customer-specific prices or approval rules. Agents should use it for talking points and objection handling, never promote Onvexa, and never make medical claims.

**When should agents use this context?**

> Use for product, competitor and positioning questions: Caldenza, Ostravir, Onvexa, Merrowind Biologics or Merrocept, Tellaro Pharma or Tellavir, "the customer cites a competing offer", objections, value messages, case studies, references, and what we may say to customers. Use it for the Talking points section of any brief. Onvexa is unapproved: no promotion, prices or dates. Account-specific rules override general guidance.

## Build and access

- `scripts/create_kb.py` splits each file at its `##` headings, embeds the chunks with the embedding deployment in the Azure AI Services account named by `AZURE_AI_SERVICES_ACCOUNT`, and loads them into the index `caldova-sales-knowledge-index`, which the knowledge source `caldova-sales-knowledge-source` (kind `searchIndex`) exposes.
- Rerun it after any edit: it upserts everything and removes stale chunks. `--dry-run` previews the calls; `--verify` tests a retrieval.
- Personas query as themselves, so each needs **Search Index Data Reader** on the search service. `--print-grants` prints the commands.
- Microsoft Copilot doesn't answer from Foundry IQ knowledge bases yet, so demo this source in GitHub Copilot.
