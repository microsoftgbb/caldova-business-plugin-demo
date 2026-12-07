# Web IQ pages for the *Caldova Sales* plugin

> **Real-world market sources only.** These are public pages from EU institutions. They give general market and regulatory context for European pharmaceutical distribution. They contain **no information about Caldova, its products (Caldenza, Ostravir, Onvexa) or its accounts (Annterra Pharma, Kristos Pharma, Sabyn)**, all of which are fictional. Agents must never present anything from these pages as a fact about a Caldova account or product.

- **Where they go:** the top-level group **Market** in *Caldova Sales* (items T-08 and T-09 in `plugin/spec.md`).
- **Summaries are hand-written:** Microsoft IQ doesn't generate summaries for Web IQ pages, so paste the **Summary** and **When should agents use this context?** text below exactly.
- **Verified:** each URL was fetched on 4 Dec 2026 and returned the page described (HTTP 200).
- **In real use:** Web IQ would point at the customer's own news. Our accounts are fictional and have no web presence, so we use industry pages instead.

## T-08 · European Medicines Agency: News

| Field | Value |
|---|---|
| Page title | News (European Medicines Agency) |
| URL | https://www.ema.europa.eu/en/news |
| Publisher | European Medicines Agency (EMA), the EU agency for the evaluation and supervision of medicines |
| Kind | News listing, updated frequently |
| Verified | 4 Dec 2026: lead item "EMA welcomes publication of new EU pharmaceutical legislation" |

**Summary**

The European Medicines Agency's news listing: announcements on EU medicines regulation, including committee meeting highlights, authorization recommendations, medicine shortage and supply updates, and policy news such as the new EU pharmaceutical legislation. It's real-world, public market context for European pharmaceutical distribution, and its content changes week to week. It contains nothing about Caldova, its products or its fictional accounts. Agents should use it only for the market-context part of talking points, citing the specific news item and its date.

**When should agents use this context?**

Use when someone asks about recent European medicines regulatory news, EMA announcements, medicine shortages or supply news, or "what's happening in the market", and when a meeting brief, QBR pack or renewal brief needs market context or industry news (for any account, e.g. Annterra Pharma, Kristos Pharma or Sabyn). Prefer the most recent dated item and give its date. Account facts always come from the account sections and the "Caldova Commercial" model, and account-specific rules override general context. Don't use it to infer anything about Caldova products, including Onvexa's approval status or timing, and never repeat medical, clinical, efficacy or safety statements from it.

## T-09 · European Commission: New EU pharmaceutical legislation (2026)

| Field | Value |
|---|---|
| Page title | New EU pharmaceutical legislation (2026) – Public Health (European Commission) |
| URL | https://health.ec.europa.eu/medicinal-products/new-eu-pharmaceutical-legislation-2026_en |
| Publisher | European Commission, Directorate-General for Health and Food Safety |
| Kind | Policy overview page with key dates and factsheets |
| Verified | 4 Dec 2026 |
| Replaces | The suggested "Reform of the EU pharmaceutical legislation" page (`.../pharmaceutical-strategy-europe/reform-eu-pharmaceutical-legislation_en`), which returned HTTP 404 on 4 Dec 2026 after the legislation was adopted |

**Summary**

The European Commission's overview of the new EU pharmaceutical legislation (Regulation (EU) 2026/2648 and Directive (EU) 2026/2649), which the Commission calls the most significant revision of EU pharmaceutical rules in over 20 years. It covers access to medicines, innovation incentives, faster and simpler procedures, security of supply and shortage prevention, earlier generic and biosimilar competition, and the timeline: entry into force on 23 December 2026, general application from December 2028, and some provisions earlier, including security-of-supply rules. It's real-world regulatory context for manufacturers and distributors and says nothing about Caldova or its fictional accounts. Agents should use it to frame regulatory talking points and cite it, without giving legal advice or stating what any specific customer must do.

**When should agents use this context?**

Use for questions about EU pharma regulation, the new EU pharmaceutical legislation (the "pharma package" or reform), security of supply, shortage obligations, supply continuity, generic and biosimilar competition, or regulatory changes that affect distributors and hospital channels. Use it when a brief or QBR needs "anything in EU pharma regulation worth mentioning" to a customer or partner (e.g. Annterra Pharma, Kristos Pharma, Sabyn). Prefer the page's current key dates over older summaries. Route questions about contract or legal impact to Legal (Commercial Contracts), and keep account facts and rules from the account sections, which override general context.

## Backup page (verified, not added by default)

Use this if T-09 moves or fails, or as a fresh item when you repeat the live-curation beat (beat 4) after a rehearsal, because deleted items can reappear and shouldn't be removed.

| Field | Value |
|---|---|
| Page title | New EU pharmaceutical legislation (European Medicines Agency) |
| URL | https://www.ema.europa.eu/en/human-regulatory-overview/new-eu-pharmaceutical-legislation |
| Verified | 4 Dec 2026 |

**Summary:** EMA's hub page on the new EU pharmaceutical legislation: what changes for medicines regulation (two scientific committees for human medicines, shorter assessment times, electronic product information), supply-continuity and shortage-notification obligations, environmental and antimicrobial measures, and the implementation timeline (published 3 December 2026, in force 23 December 2026, two-year implementation). It's real-world regulatory context and says nothing about Caldova or its fictional accounts. Agents should use it for market and regulatory talking points and cite it.

**When should agents use this context?** Same triggers as T-09: EU pharma regulation, the new legislation, shortages, supply continuity, and market context for a customer brief or QBR. Prefer the most recent dates on the page. Account facts and account-specific rules come from the account sections and override general context.
