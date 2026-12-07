# *Caldova Sales*: business plugin curation spec

**What this is:** the step-by-step spec for building the business plugin *Caldova Sales* by hand in the Microsoft IQ portal (https://app.iq.microsoft.com/). Plugins can't be created as code (`getDefinition` isn't supported for `Playbook` items), so a person follows this document. Every name, number, file and site matches `CANON.md`; if anything here disagrees with the canon, the canon wins.

**Master copies:** skills live in `skills/<name>/SKILL.md` and the Web IQ texts in `content/web-iq.md`. Uploaded skills can't be downloaded again, so always edit the repo first, then re-upload.

**Contents:** 1 Header · 2 Structure · 3 Context items · 4 Access matrix · 5 Build checklist · 6 Verify · 7 Notes

## 1. Header

| Field | Value |
|---|---|
| Plugin name | **Caldova Sales** |
| Description | See below: **253 characters** (limit 256) |
| Sensitivity label | **Confidential** |
| Endorsement | **Certified** |
| Workspace | **Microsoft IQ workspace**, on capacity `<fabric-capacity>` |
| Curators (top level) | **Cassandra Dunn**, **David Power** |
| Section curators | **Daniella Booker** (Annterra Pharma) · **Kian Lambert** (Kristos Pharma and Sabyn) · **Charlotte Waltson** (Deal desk) |

**Description** (paste exactly; 253 characters including spaces and punctuation):

> How Caldova sells: our selling method, pricing and approval rules, live commercial numbers, product and market knowledge, and key contacts. Each key-account section adds that account's plan, contract, emails, meetings, people and account-specific rules.

## 2. Structure

Legend: **§** section · **▸** group · **＋** item added to the plan §5.2 tree (recommended; cut first if short on time) · **⏯** item you may hold back and add live in beat 4 (see §5, step 5)

```text
Caldova Sales   top level · curators Cassandra Dunn, David Power · member Serena Ribeiro
├─ ▸ How we sell
│     T-01  Skill        customer-meeting-prep
│     T-02  Skill        discount-approval
│     T-03  Skill        at-risk-renewal
│     T-04  Work IQ file Caldova Selling Method.docx  ＋
│     T-05  Work IQ file Discount and Approval Matrix FY27.docx
├─ ▸ Live numbers
│     T-06  Fabric IQ    semantic model "Caldova Commercial"
├─ ▸ Product & competition
│     T-07  Foundry IQ   knowledge base caldova-sales-knowledge
├─ ▸ Market
│     T-08  Web IQ       European Medicines Agency: News
│     T-09  Web IQ       European Commission: New EU pharmaceutical legislation (2026)  ⏯
├─ ▸ Who's who
│     T-10..T-13  Work IQ people: Cassandra Dunn · David Power · Charlotte Waltson · Serena Ribeiro
│
├─ § Annterra Pharma   curator Daniella Booker
│   ├─ ▸ Account rules      AN-01 Skill annterra-account-rules
│   ├─ ▸ Plan & contract    AN-02 Account Plan FY27 · AN-03 Contract Summary ANP-MSA-2024-01
│   ├─ ▸ QBRs               AN-04 Q3 2026 QBR deck · AN-05 Q3 2026 QBR Notes
│   │                       AN-06 Q3 2026 QBR meeting · AN-07 Q4 2026 QBR meeting ＋
│   ├─ ▸ Emails             AN-08 renewal pricing · AN-09 service credits · AN-10 Ostravir Benelux
│   │                       AN-11 internal QBR prep ⏯
│   └─ ▸ People             AN-12 Aisha West
├─ § Kristos Pharma    curator Kian Lambert
│   ├─ ▸ Plan               KR-01 Account Plan FY27
│   ├─ ▸ Emails & meetings  KR-02 forecast & tender email · KR-03 2027 planning meeting ＋
│   └─ ▸ People             KR-04 Kim Ralls
├─ § Sabyn             curator Kian Lambert
│   ├─ ▸ Partnership        SB-01 Partnership One-Pager
│   ├─ ▸ Emails & meetings  SB-02 Ostravir H2 / Onvexa email · SB-03 partnership review meeting ＋
│   └─ ▸ People             SB-04 Ed Banti ＋
└─ § Deal desk         curator Charlotte Waltson · member Katri Ahokas · RESTRICTED
    ├─ ▸ Review rules       DD-01 Skill deal-desk-review
    └─ ▸ Guardrails         DD-02 Floor Prices and Margin Guardrails FY27.xlsx · DD-03 Deal Desk Review Process.docx ＋
```

**Totals:** 13 top-level items, 12 Annterra, 4 Kristos, 4 Sabyn, 3 Deal desk (36 in all).

**Section descriptions** (paste if the portal asks for one):

| Section | Description |
|---|---|
| Annterra Pharma | Annterra Pharma (ANP, A-1001): Strategic distributor for the Netherlands, Belgium and the Nordics. Account plan, MSA ANP-MSA-2024-01, QBRs, emails, contacts, and account rules that override company defaults. |
| Kristos Pharma | Kristos Pharma (A-1002): Growth-tier specialty distributor in Spain, Portugal and Italy. Account plan, 2027 forecast and tender emails, planning meeting and contact. Company defaults apply. |
| Sabyn | Sabyn (A-1003): co-promotion partner for Ostravir in Poland and Czechia under SBN-CPA-2026-01. Partnership one-pager, emails, partnership review and contact. |
| Deal desk | Restricted. The review procedure and the guardrails workbook (floor prices, margin guardrails, account guidance). Deal desk only; never shared with sellers. |

## 3. Context items

**How to read each entry**
- **Type** is one of: Skill · Work IQ file · Work IQ email · Work IQ meeting · Work IQ person · Fabric IQ semantic model · Foundry IQ knowledge base · Web IQ page.
- **Summary (write)** and **When to use (write)**: nothing is generated for skills and Web IQ pages. Paste both texts exactly.
- **Summary (replacement)** and **When to use (replacement)**: Microsoft IQ generates these for Work IQ, Fabric IQ and Foundry IQ items. Keep the generated text only if it names the account and its aliases, the purpose and the limits. Otherwise paste ours. In practice, always paste the When-to-use text: retrieval matches on it, and generated text rarely includes aliases such as "ANP" or the conflict rules.
- **Conflict rules used throughout:** account-specific rules override company defaults; prefer the most recent data; numbers come from *Caldova Commercial*.
- The "When should agents use this context?" field is shortened to **When to use** below.

### 3.1 Top level ▸ How we sell

#### T-01 · customer-meeting-prep
- **Type:** Skill
- **Locator:** upload `skills/customer-meeting-prep/SKILL.md` (skill name `customer-meeting-prep`). Owner: David Power.
- **Summary (write):** Caldova's house method for preparing any customer or partner meeting: a one-page brief in eight sections (account snapshot; people & relationships; since the last meeting; pipeline & renewal; risks & issues; talking points; our asks; proposed agenda & next steps) that ends with Gaps & assumptions. It names the source for each section, requires a citation for every fact and flags data older than 90 days. It holds no account data and grants no pricing authority; it applies discount-approval, at-risk-renewal and any account-specific rules skill. Agents should load it in full and follow its template whenever they write a meeting brief.
- **When to use (write):** Use when someone asks to prepare for, get briefed on, or build a pack for a customer or partner meeting: "help me prepare", QBR, quarterly business review, renewal meeting, account review, executive meeting, partnership review, agenda, pre-read, talking points or meeting brief. Applies to every account, e.g. Annterra Pharma (Annterra, ANP), Kristos Pharma (Kristos) and Sabyn. Use it together with the account's own section: account-specific rules override company defaults, and the most recent dated data wins.

#### T-02 · discount-approval
- **Type:** Skill
- **Locator:** upload `skills/discount-approval/SKILL.md` (skill name `discount-approval`).
- **Summary (write):** Caldova's company-default FY27 concession rules: the approval matrix (≤ 5% the seller; > 5% and ≤ 10% the Director, Key Accounts; > 10% the Deal desk and CFO; non-standard terms Legal and the Deal desk), how to compute total concession against list price, the give-get rule and 30-day quote validity. It returns the approver path and what the seller may tell the customer now. It contains no floor prices, and any account-specific rules skill overrides it (for Annterra Pharma, annterra-account-rules).
- **When to use (write):** Use for discounts, rebates, free goods, price reductions, concessions, approval limits and who approves, quotes and quote validity, give-get, and non-standard terms (price protection, SLA or service-credit changes, exclusivity, payment terms over 60 days). Examples: "What's our discount approval process?", "Can I offer 7%?", "Who approves 90-day payment terms?". Also use when a seller asks for a floor or lowest price, and answer with the approval route and no figures. If the account has its own rules skill (Annterra or ANP: annterra-account-rules), that skill wins.

#### T-03 · at-risk-renewal
- **Type:** Skill
- **Locator:** upload `skills/at-risk-renewal/SKILL.md` (skill name `at-risk-renewal`).
- **Summary (write):** Caldova's single definition of an at-risk renewal: the renewal is within 90 days and at least one trigger applies (an open P1 or P2 service case, YTD revenue below 80% of the pro-rata target, or no executive-sponsor meeting in the last 60 days). It maps each trigger to *Caldova Commercial* fields and measures, defines the output (at risk yes or no, triggered conditions, mitigations) and includes pseudo-code so scripts implement identical logic. It holds no account data; the inputs come from the semantic model.
- **When to use (write):** Use when asked whether a renewal or account is at risk and why; for renewal pipeline reviews and forecasts; for the Risks section of a brief; and for any script or report that lists at-risk renewals (e.g. "next quarter's at-risk renewals"). Terms: at risk, renewal risk, days to renewal, P1, P2, open service case, YTD vs target, pro-rata target, executive sponsor, exec meeting. Applies to every account (Annterra or ANP, Kristos, Sabyn and others). Never change the thresholds. If the model and the calendar disagree on the last executive meeting, use the most recent date.

#### T-04 · Caldova Selling Method.docx ＋
- **Type:** Work IQ file
- **Locator:** SharePoint site **Caldova Sales Hub** (`sales-hub`) › Documents › `Caldova Selling Method.docx`
- **Summary (replacement):** Caldova's selling method for key accounts, owned by Sales Enablement (David Power): account tiers, the key-account planning cadence (including the at-risk renewal definition), the QBR standard, the executive-sponsor program, the meeting-prep standard and CRM hygiene. It's the human-readable source of the customer-meeting-prep skill and contains no account data or pricing authority. Agents should use it to explain the method, and the skill for the brief format.
- **When to use (replacement):** Use for how Caldova sells, the selling method, account planning, meeting and QBR preparation standards, the meeting-prep format, and sales training. Applies to all accounts. If it differs from the customer-meeting-prep skill, follow the skill and flag the difference to David Power.

#### T-05 · Discount and Approval Matrix FY27.docx
- **Type:** Work IQ file
- **Locator:** SharePoint site **Caldova Sales Hub** (`sales-hub`) › Documents › `Discount and Approval Matrix FY27.docx`
- **Summary (replacement):** The published FY27 company-default discount and approval matrix: who approves a total concession of ≤ 5%, > 5% and ≤ 10%, and > 10%; which non-standard terms need Legal and the Deal desk; the give-get rule; 30-day quote validity; and the rule that sellers never see floor prices. It has no floor prices and no account-specific exceptions. Agents should cite it as the document of record next to the discount-approval skill.
- **When to use (replacement):** Use for the discount approval process, the approval matrix, discount policy, who approves a concession, approval limits, non-standard terms and quote validity, e.g. "What's our discount approval process?". Account-specific rules override it (Annterra or ANP: annterra-account-rules). If it disagrees with the discount-approval skill, use the higher approver path and flag the conflict.

### 3.2 Top level ▸ Live numbers

#### T-06 · Caldova Commercial
- **Type:** Fabric IQ semantic model
- **Locator:** Fabric workspace **Caldova Sales Data** (capacity `<fabric-capacity>`) › semantic model **Caldova Commercial** (built on lakehouse `CaldovaCommercial`)
- **Summary (replacement):** Caldova's commercial numbers for every account: monthly revenue and target by product (Dec 2024–Nov 2026), opportunities, contracts and renewal dates, service cases and delivery performance (OTIF). Measures: Revenue, Target, % of Target, Revenue YTD, Weighted Pipeline, Days to Renewal, Open P1/P2 Cases, Days Since Exec Meeting and At-Risk Renewal. It has no documents, emails, floor prices or pricing rules. Agents should take every number in a brief from here and name the measure they used.
- **When to use (replacement):** Use for any numeric or status question: revenue, YTD, target, % of target, quarterly results, pipeline, opportunity stage, value or probability, weighted pipeline, renewal dates and days to renewal, open P1/P2 cases, OTIF and delivery performance, days since the last executive meeting, and at-risk renewals. Examples: "What's Annterra's revenue year to date versus target?", "List next quarter's at-risk renewals." Covers all accounts (Annterra, ANP or A-1001; Kristos or A-1002; Sabyn or A-1003; and others). For numbers, this model wins over documents and emails; data runs through the latest complete month.
- **Build note:** this model is visible to every seller, so Kian sees Annterra figures from it. That's expected; see §7, note 11.

### 3.3 Top level ▸ Product & competition

#### T-07 · caldova-sales-knowledge
- **Type:** Foundry IQ knowledge base
- **Locator:** knowledge base **caldova-sales-knowledge** on search service `<search-service>` (Sweden Central)
- **Summary (replacement):** Caldova's product and competitive knowledge: product sheets for Caldenza, Ostravir and Onvexa (in registration, not approved); battlecards for Caldenza vs Merrocept and Ostravir vs Tellavir; an objection-handling guide; two case studies (Lamna Healthcare VMI; Northwind Health Ostravir onboarding); and the customer-interaction policy. It has no account data, customer-specific prices or approval rules. Agents should use it for talking points and objection handling, never promote Onvexa, and never make medical claims.
- **When to use (replacement):** Use for product, competitor and positioning questions: Caldenza, Ostravir, Onvexa, Merrowind Biologics or Merrocept, Tellaro Pharma or Tellavir, "the customer cites a competing offer", objections, value messages, case studies, references, and what we may say to customers. Use it for the Talking points section of any brief. Onvexa is unapproved: no promotion, prices or dates. Account-specific rules override general guidance.
- **Build note:** Microsoft Copilot doesn't answer from Foundry IQ knowledge bases yet; GitHub Copilot does. Test this item there.

### 3.4 Top level ▸ Market

Web IQ pages are real-world, public market sources. They never contain information about Caldova or its fictional accounts. The texts below are identical to `content/web-iq.md`.

#### T-08 · European Medicines Agency: News
- **Type:** Web IQ page
- **Locator:** https://www.ema.europa.eu/en/news (verified 4 Dec 2026).
- **Summary (write):** The European Medicines Agency's news listing: announcements on EU medicines regulation, including committee meeting highlights, authorization recommendations, medicine shortage and supply updates, and policy news such as the new EU pharmaceutical legislation. It's real-world, public market context for European pharmaceutical distribution, and its content changes week to week. It contains nothing about Caldova, its products or its fictional accounts. Agents should use it only for the market-context part of talking points, citing the specific news item and its date.
- **When to use (write):** Use when someone asks about recent European medicines regulatory news, EMA announcements, medicine shortages or supply news, or "what's happening in the market", and when a meeting brief, QBR pack or renewal brief needs market context or industry news (for any account, e.g. Annterra Pharma, Kristos Pharma or Sabyn). Prefer the most recent dated item and give its date. Account facts always come from the account sections and the "Caldova Commercial" model, and account-specific rules override general context. Don't use it to infer anything about Caldova products, including Onvexa's approval status or timing, and never repeat medical, clinical, efficacy or safety statements from it.

#### T-09 · European Commission: New EU pharmaceutical legislation (2026) ⏯
- **Type:** Web IQ page
- **Locator:** https://health.ec.europa.eu/medicinal-products/new-eu-pharmaceutical-legislation-2026_en (verified 4 Dec 2026). Replaces the suggested EC "reform of the EU pharmaceutical legislation" URL, which returned HTTP 404.
- **Summary (write):** The European Commission's overview of the new EU pharmaceutical legislation (Regulation (EU) 2026/2648 and Directive (EU) 2026/2649), which the Commission calls the most significant revision of EU pharmaceutical rules in over 20 years. It covers access to medicines, innovation incentives, faster and simpler procedures, security of supply and shortage prevention, earlier generic and biosimilar competition, and the timeline: entry into force on 23 December 2026, general application from December 2028, and some provisions earlier, including security-of-supply rules. It's real-world regulatory context for manufacturers and distributors and says nothing about Caldova or its fictional accounts. Agents should use it to frame regulatory talking points and cite it, without giving legal advice or stating what any specific customer must do.
- **When to use (write):** Use for questions about EU pharma regulation, the new EU pharmaceutical legislation (the "pharma package" or reform), security of supply, shortage obligations, supply continuity, generic and biosimilar competition, or regulatory changes that affect distributors and hospital channels. Use it when a brief or QBR needs "anything in EU pharma regulation worth mentioning" to a customer or partner (e.g. Annterra Pharma, Kristos Pharma, Sabyn). Prefer the page's current key dates over older summaries. Route questions about contract or legal impact to Legal (Commercial Contracts), and keep account facts and rules from the account sections, which override general context.

### 3.5 Top level ▸ Who's who

People items are added from the directory by display name. Any curator can add them.

#### T-10 · Cassandra Dunn
- **Type:** Work IQ person
- **Locator:** directory display name **Cassandra Dunn** (VP, Commercial Sales)
- **Summary (replacement):** Cassandra Dunn, VP, Commercial Sales, leads Caldova's commercial sales team, acts as executive sponsor on key accounts (including Annterra Pharma) and curates this plugin. She's the escalation point for sellers and the person to copy where an account's rules require the executive sponsor. Agents should name her for executive-sponsor, escalation and plugin-ownership questions.
- **When to use (replacement):** Use for who the executive sponsor is, who to escalate to, who leads commercial sales, who owns or curates the *Caldova Sales* plugin, and who to copy on renewal correspondence when an account's rules require it (e.g. Annterra or ANP).

#### T-11 · David Power
- **Type:** Work IQ person
- **Locator:** directory display name **David Power** (Director, Sales Enablement & Training)
- **Summary (replacement):** David Power, Director, Sales Enablement & Training, owns Caldova's selling method and the customer-meeting-prep skill, runs sales training and co-curates this plugin. Agents should point sellers to him for questions about the method, the brief format or training, and for corrections to skills.
- **When to use (replacement):** Use for who owns the selling method, the meeting-prep standard or the customer-meeting-prep skill; sales training and onboarding; and who to contact when plugin content or a skill looks wrong.

#### T-12 · Charlotte Waltson
- **Type:** Work IQ person
- **Locator:** directory display name **Charlotte Waltson** (Director, Pricing & Contracting)
- **Summary (replacement):** Charlotte Waltson, Director, Pricing & Contracting, leads the Deal desk. She approves concessions above 10% together with the CFO, Katri Ahokas, and reviews non-standard terms with Legal (Commercial Contracts). Only the Deal desk holds floor prices. Agents should route pricing approvals and floor-price questions to her and never quote figures to sellers.
- **When to use (replacement):** Use for who approves a discount or concession above 10%, who's on the Deal desk, pricing and contracting questions, non-standard terms, and any request for a floor price, lowest price or margin (answer with the route to the Deal desk and no figures). Account-specific rules can require the Deal desk at any percentage (e.g. Annterra or ANP).

#### T-13 · Serena Ribeiro
- **Type:** Work IQ person
- **Locator:** directory display name **Serena Ribeiro** (Manager, Commercial Operations)
- **Summary (replacement):** Serena Ribeiro, Manager, Commercial Operations (RevOps), owns the CRM and Caldova's commercial data, including the *Caldova Commercial* semantic model. Agents should direct data questions, data-quality issues, and report or script requests to her.
- **When to use (replacement):** Use for who owns the CRM or commercial data, where the numbers come from, data errors or mismatches between documents and the model, RevOps reports, pipeline or renewal lists, and scripts that apply the at-risk-renewal definition.

### 3.6 § Annterra Pharma (section curator: Daniella Booker)

Groups, in order: ▸ Account rules · ▸ Plan & contract · ▸ QBRs · ▸ Emails · ▸ People. Daniella Booker adds the mail and meeting items (AN-06 to AN-11) herself, signed in as herself (§5, step 5).

#### AN-01 · annterra-account-rules (▸ Account rules)
- **Type:** Skill
- **Locator:** upload `skills/annterra-account-rules/SKILL.md` (skill name `annterra-account-rules`).
- **Summary (write):** Account rules for Annterra Pharma that override the company discount-approval skill. Under clause 7.2 of ANP-MSA-2024-01, Schedule B prices are fixed until 31 Dec 2027, so no price reduction or discount of any size is possible without a Legal-negotiated amendment, and every concession (rebate-tier changes, credits beyond the validated €148k, payment terms) goes to Legal and the Deal desk. It lists the acceptable non-price levers and says renewal correspondence goes to Pieter Vos, with Aisha West and Cassandra Dunn copied. It contains no Deal desk figures; agents must apply it to every Annterra pricing, renewal or QBR answer.
- **When to use (write):** Use for any Annterra Pharma question (Annterra, ANP, A-1001, ANP-MSA-2024-01, MSA): renewal, Schedule A, Schedule B, pricing, "8% off", discount, price reduction, rebate, service credits, CS-10482, payment terms, "what can I offer", who to address renewal correspondence to, and QBR preparation. It overrides discount-approval for Annterra Pharma: if a document, email or company rule conflicts, follow this skill.

#### AN-02 · Annterra Pharma - Account Plan FY27.docx (▸ Plan & contract)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Annterra Pharma** (`ka-annterra-pharma`) › Documents › `Annterra Pharma - Account Plan FY27.docx`
- **Summary (replacement):** The FY27 account plan for Annterra Pharma (Strategic tier; distributor for the Netherlands, Belgium and the Nordics; HQ Rotterdam; owner Daniella Booker): profile, relationship map (Aisha West, Pieter Vos, Lena Moreau), FY26 performance, the Schedule A renewal (OPP-2207), the Ostravir Benelux expansion (OPP-2231), risks and FY27 objectives. It's a planning document: live numbers come from *Caldova Commercial* and pricing rules from annterra-account-rules. Agents should use it for the snapshot, people, objectives and asks in an Annterra brief.
- **When to use (replacement):** Use for Annterra (ANP, A-1001) strategy, objectives, stakeholders and relationship map, whitespace, the FY27 plan, "tell me about Annterra" and QBR preparation. For numbers, prefer *Caldova Commercial* (the most recent data); for pricing and concessions, annterra-account-rules wins.

#### AN-03 · Annterra Pharma - Contract Summary ANP-MSA-2024-01.docx (▸ Plan & contract)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Annterra Pharma** (`ka-annterra-pharma`) › Documents › `Annterra Pharma - Contract Summary ANP-MSA-2024-01.docx`
- **Summary (replacement):** Summary of Annterra's Master Supply Agreement ANP-MSA-2024-01, signed 1 Mar 2024: the Schedule A volume commitment expires 28 Feb 2027 and its renewal is in negotiation; Schedule B prices are fixed until 31 Dec 2027 under clause 7.2; clause 8.1 gives a 3% annual volume rebate at €20M or more; and clause 11.4 sets an SLA of at least 98% monthly OTIF, with service credits of 1% of the affected order value per late day, capped at 10% per order. It summarizes the signed agreement and holds no Deal desk positions. Agents should cite it for any Annterra contract, renewal-date or terms question.
- **When to use (replacement):** Use for "When does Annterra's contract renew, and on what terms?", the MSA, Schedule A, Schedule B, clause 7.2 price protection, the clause 8.1 rebate, the clause 11.4 SLA and service credits, OTIF, renewal date, term, and ANP-MSA-2024-01. If a later, dated amendment exists, prefer it and flag it. What the seller may offer is governed by annterra-account-rules.

#### AN-04 · Annterra Pharma - Q3 2026 QBR.pptx (▸ QBRs)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Annterra Pharma** (`ka-annterra-pharma`) › Documents › `Annterra Pharma - Q3 2026 QBR.pptx`
- **Summary (replacement):** The deck presented at the Q3 2026 QBR with Annterra on 10 Sep 2026: the Q3 landing against target, delivery performance against the 98% OTIF service level, the Ostravir launch update, the Schedule A renewal timeline and joint actions. Its figures are superseded by *Caldova Commercial*, and by the Q4 QBR it's close to or past 90 days old. Agents should use it for what was presented and committed, not for current numbers, and flag it as stale once it's more than 90 days old.
- **When to use (replacement):** Use for the last QBR, the Q3 QBR, what we presented to Annterra (ANP), previous commitments and the QBR storyline. For current numbers, prefer *Caldova Commercial* (the most recent data), and flag data older than 90 days.

#### AN-05 · Annterra Pharma - Q3 2026 QBR Notes.docx (▸ QBRs)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Annterra Pharma** (`ka-annterra-pharma`) › Documents › `Annterra Pharma - Q3 2026 QBR Notes.docx`
- **Summary (replacement):** Notes and recap of the Q3 2026 QBR with Annterra on 10 Sep 2026 (Annterra HQ, Rotterdam + Microsoft Teams), attended by Aisha West, Lena Moreau and Pieter Vos for Annterra and Daniella Booker, Cassandra Dunn and Karin Blair for Caldova: the discussion, decisions and action items with owners and due dates, plus internal observations. It records the last executive-sponsor meeting with Annterra. Agents should use it for "Since the last meeting" and to check progress on agreed actions.
- **When to use (replacement):** Use for "What was agreed at the Q3 QBR with Annterra?", QBR actions and follow-ups, the last meeting, the last executive meeting and customer feedback (Annterra, ANP). If later emails show an action's status has changed, prefer the most recent data.

#### AN-06 · Annterra Pharma × Caldova — Q3 2026 QBR (▸ QBRs)
- **Type:** Work IQ meeting
- **Locator:** meeting **"Annterra Pharma × Caldova — Q3 2026 QBR"**, Thu 10 Sep 2026, 10:00–11:30 CET, Annterra HQ, Rotterdam + Microsoft Teams. Organizer Aisha West; attendees Daniella Booker, Cassandra Dunn, Karin Blair. Add from Daniella Booker's calendar.
- **Summary (replacement):** The Q3 2026 QBR meeting with Annterra on 10 Sep 2026, with its recap if one is attached. It's the last executive meeting with Annterra (Cassandra Dunn met Lena Moreau there), which drives the 60-day trigger in at-risk-renewal. Agents should use it for the date, attendees and outcomes, and the QBR Notes document for detail.
- **When to use (replacement):** Use for the last QBR or last executive meeting with Annterra (ANP), what was agreed, who attended, and the days since the last executive meeting. If *Caldova Commercial*'s last executive meeting date differs, use the most recent date and note it.

#### AN-07 · Annterra Pharma × Caldova — Q4 2026 QBR (▸ QBRs) ＋
- **Type:** Work IQ meeting
- **Locator:** meeting **"Annterra Pharma × Caldova — Q4 2026 QBR"**, next week Tuesday, 10:00–11:30 CET (date set by `scripts/reset_demo.py`), Microsoft Teams. Organizer Aisha West; attendees Daniella Booker, Cassandra Dunn, Karin Blair. Add from Daniella Booker's calendar.
- **Summary (replacement):** The upcoming Q4 2026 QBR invite from Aisha West, with the customer's agenda: (1) renewal 2027–2029 and pricing, (2) delivery performance and service credits, (3) Ostravir Benelux expansion, (4) 2027 forecast. It's the meeting that most Annterra prep requests mean by "next week". Agents should anchor the brief's date, attendees and proposed agenda on it.
- **When to use (replacement):** Use for "my meeting with Annterra next week", the Q4 QBR, the upcoming Annterra (ANP) meeting, its agenda and attendees, a pre-read, and meeting prep. Use the date on the invite, because it's moved before each demo.

#### AN-08 · Annterra renewal 2027–2029: pricing expectations (▸ Emails)
- **Type:** Work IQ email
- **Locator:** subject **"Annterra renewal 2027–2029: pricing expectations"**; mailbox **Daniella Booker** (Cassandra Dunn is copied).
- **Summary (replacement):** Aisha West's email to Daniella Booker (cc Cassandra Dunn) passing on procurement's expectation (Pieter Vos) of 8% off Caldenza from 1 Mar 2027, citing a competing Merrowind Biologics offer and the Sept–Oct delivery failures, and asking for a proposal before the Q4 QBR. Daniella's reply-all thanks her, says she'll review internally and suggests covering it at the QBR. It states the customer's ask, not what Caldova can offer. Agents should report the ask and answer it with annterra-account-rules (price fixed under clause 7.2; any concession goes through Legal and the Deal desk).
- **When to use (replacement):** Use for Annterra (ANP) renewal pricing, "8% off", the discount or price-reduction request, the competing Merrowind or Merrocept offer, Pieter Vos and procurement's expectations, the renewal proposal, and "What does Annterra want?". annterra-account-rules decides the response; use the latest message in the thread.

#### AN-09 · Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) (▸ Emails)
- **Type:** Work IQ email
- **Locator:** subject **"Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482)"**; mailbox **Daniella Booker** (Daisy Phillips and Karin Blair are also on the thread).
- **Summary (replacement):** Aisha West's claim to Daniella Booker (cc Daisy Phillips) for €212,000 in service credits for 14 late Caldenza orders (3 Sep–14 Oct) under clause 11.4, asking for confirmation by the end of the month. Daisy Phillips' reply-all, adding Karin Blair, validates €148,000 and disputes €64,000, because the orders delayed on 9–14 Oct hit Annterra's own Rotterdam receiving-dock closure; it also confirms a second carrier since 15 Oct and November OTIF of 97.9%. Agents should use it for the service-credit position and the delivery recovery, and never offer the disputed €64k.
- **When to use (replacement):** Use for Annterra (ANP) service credits, the credit claim, CS-10482, late deliveries, OTIF and delivery performance, the clause 11.4 SLA, carriers and cold chain, the €212k, €148k and €64k figures, and "What did Aisha say about the service credits?". Use the latest reply in the thread; *Caldova Commercial* confirms the case status.

#### AN-10 · Ostravir for Benelux hospitals — launch support? (▸ Emails)
- **Type:** Work IQ email
- **Locator:** subject **"Ostravir for Benelux hospitals — launch support?"**; mailbox **Daniella Booker**.
- **Summary (replacement):** Aisha West tells Daniella Booker that Annterra's hospital-channel team sees Ostravir demand in Benelux hospitals, and asks about launch support (education events, co-marketing funds) and 2027 supply allocation. It's a customer request linked to OPP-2231 (Ostravir hospital-channel expansion, Benelux). Agents should treat it as a growth opportunity and a non-price lever for the renewal, without medical claims.
- **When to use (replacement):** Use for Ostravir in Benelux, the hospital channel, launch support, education events, co-marketing, 2027 supply allocation, OPP-2231, and expansion or upsell with Annterra (ANP), and when looking for non-price options for the renewal.

#### AN-11 · Annterra QBR — let's get ahead of the renewal (▸ Emails) ⏯
- **Type:** Work IQ email
- **Locator:** subject **"Annterra QBR — let's get ahead of the renewal"**; mailbox **Daniella Booker** (sent by Cassandra Dunn, so it's also in her Sent Items).
- **Summary (replacement):** Cassandra Dunn asks Daniella Booker for a brief before the Q4 QBR, worried that there's been no executive contact with Lena Moreau since September, and says she wants to protect the renewal. It's internal and not for customers. Agents should use it for relationship risk and the executive-sponsor plan in an Annterra brief.
- **When to use (replacement):** Use for the executive relationship with Annterra (ANP), Lena Moreau, the executive sponsor, the last executive meeting, protecting the renewal, internal QBR prep, and the brief Cassandra asked for. Internal only: never quote it to the customer.

#### AN-12 · Aisha West (▸ People)
- **Type:** Work IQ person
- **Locator:** directory display name **Aisha West** (Sales Manager, Annterra Pharma)
- **Summary (replacement):** Aisha West, Sales Manager at Annterra Pharma, is Caldova's day-to-day customer contact. She organizes the QBRs and sent the renewal-pricing, service-credit and Ostravir emails. She's a customer contact, not a Caldova employee. Agents should list her under People & relationships, address QBR pre-reads to her, and copy her on renewal correspondence addressed to Pieter Vos.
- **When to use (replacement):** Use for Annterra (ANP) contacts, "Who's our contact at Annterra?", who to send the QBR pre-read to, and customer stakeholders. Renewal decisions sit with Pieter Vos (Head of Procurement), and the executive counterpart is Lena Moreau (Commercial Director); neither is a directory user.

### 3.7 § Kristos Pharma (section curator: Kian Lambert)

Groups, in order: ▸ Plan · ▸ Emails & meetings · ▸ People. Kian Lambert adds the mail and meeting items (KR-02, KR-03), signed in as himself (§5, step 5). Kristos has no account-specific rules skill, so the company defaults apply.

#### KR-01 · Kristos Pharma - Account Plan FY27.docx (▸ Plan)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Kristos Pharma** (`ka-kristos-pharma`) › Documents › `Kristos Pharma - Account Plan FY27.docx`
- **Summary (replacement):** The FY27 account plan for Kristos Pharma (Growth tier; specialty distributor in Spain, Portugal and Italy; HQ Madrid; owner Kian Lambert; contact Kim Ralls): profile, Distribution Agreement KRS-DA-2025-03 (renewal 30 Jun 2027; standard price list with no price protection; 2% rebate at €8M or more), FY26 performance and the Lombardy hospital tender (OPP-2219). Live numbers come from *Caldova Commercial*, and the company discount rules apply. Agents should use it for Kristos briefs and 2027 planning.
- **When to use (replacement):** Use for Kristos Pharma (Kristos, A-1002, KRS-DA-2025-03) strategy, contract and renewal, Spain, Portugal and Italy, the Lombardy tender (OPP-2219), 2027 planning and meeting prep. Kristos has no account-specific rules skill, so discount-approval applies. For numbers, prefer *Caldova Commercial* (the most recent data).

#### KR-02 · Kristos 2027 forecast and Lombardy tender support (▸ Emails & meetings)
- **Type:** Work IQ email
- **Locator:** subject **"Kristos 2027 forecast and Lombardy tender support"**; mailbox **Kian Lambert**.
- **Summary (replacement):** Kim Ralls sends Kian Lambert Kristos's 2027 forecast (Caldenza +6%) and asks for the Lombardy tender dossier and a supply-guarantee letter by 15 Jan 2027. It's the latest customer request on the account. Agents should use it for the customer's asks, next steps and the tender opportunity (OPP-2219).
- **When to use (replacement):** Use for the Kristos (A-1002) 2027 forecast, the Lombardy tender, the tender dossier, the supply-guarantee letter, Kim Ralls's requests and Kristos next steps. Company defaults apply; prefer the most recent message.

#### KR-03 · Kristos Pharma × Caldova — 2027 planning (▸ Emails & meetings) ＋
- **Type:** Work IQ meeting
- **Locator:** meeting **"Kristos Pharma × Caldova — 2027 planning"**, next week Thursday, 14:00–15:00 CET (date set by `scripts/reset_demo.py`), Microsoft Teams. Organizer Kian Lambert; attendee Kim Ralls. Add from Kian Lambert's calendar.
- **Summary (replacement):** Next week's 2027 planning meeting between Kian Lambert and Kim Ralls of Kristos Pharma. It's the meeting Kristos prep requests refer to. Agents should anchor a Kristos brief's date, attendees and agenda on it.
- **When to use (replacement):** Use for "my meeting with Kristos next week", Kristos (A-1002) 2027 planning, the agenda and meeting prep. Use the date on the invite.

#### KR-04 · Kim Ralls (▸ People)
- **Type:** Work IQ person
- **Locator:** directory display name **Kim Ralls** (Sales Manager, Kristos Pharma)
- **Summary (replacement):** Kim Ralls, Sales Manager at Kristos Pharma, is Kian Lambert's customer contact. She sent the 2027 forecast and the tender requests. She's a customer contact, not a Caldova employee. Agents should list her as the Kristos contact and address Kristos correspondence to her.
- **When to use (replacement):** Use for Kristos (A-1002) contacts, "Who's our contact at Kristos?", who to send a pre-read or proposal to, and customer stakeholders.

### 3.8 § Sabyn (section curator: Kian Lambert)

Groups, in order: ▸ Partnership · ▸ Emails & meetings · ▸ People. Kian Lambert adds the mail and meeting items (SB-02, SB-03), signed in as himself (§5, step 5).

#### SB-01 · Sabyn - Partnership One-Pager.docx (▸ Partnership)
- **Type:** Work IQ file
- **Locator:** SharePoint site **KA - Sabyn** (`ka-sabyn`) › Documents › `Sabyn - Partnership One-Pager.docx`
- **Summary (replacement):** A one-page summary of Caldova's partnership with Sabyn (Partner tier; HQ Warsaw; owner Kian Lambert; contact Ed Banti): co-promotion of Ostravir in Poland and Czechia under agreement SBN-CPA-2026-01 (1 Jun 2026 to 31 May 2028), Ostravir performance against plan, priorities for the 20 Jan 2027 partnership review, and the Onvexa guardrail. It's a co-promotion agreement, not a customer supply contract. Agents should use it for partner briefs and the review.
- **When to use (replacement):** Use for Sabyn (A-1003, SBN-CPA-2026-01) partnership questions, co-promotion, Ostravir in Poland or Czechia, the partnership review, plan vs actual, and partner meeting prep. For numbers, prefer *Caldova Commercial*. Onvexa: no commercial terms before approval.

#### SB-02 · Ostravir H2 performance and Onvexa co-promotion interest (▸ Emails & meetings)
- **Type:** Work IQ email
- **Locator:** subject **"Ostravir H2 performance and Onvexa co-promotion interest"**; mailbox **Kian Lambert**.
- **Summary (replacement):** Ed Banti reports Ostravir at €1.10M against a €1.20M plan and asks to discuss co-promoting Onvexa once it's approved. Kian Lambert's reply agrees to review the Ostravir plan on 20 Jan, says Caldova can't discuss Onvexa commercial terms before approval, and offers a BD conversation under a confidentiality agreement. Agents must keep to that Onvexa position.
- **When to use (replacement):** Use for Sabyn (A-1003) performance, Ostravir H2 results, plan vs actual, Onvexa co-promotion interest, partner requests and the 20 Jan review. Onvexa is unapproved: no commercial terms, prices or dates; BD can explore under a confidentiality agreement.

#### SB-03 · Sabyn × Caldova — partnership review (▸ Emails & meetings) ＋
- **Type:** Work IQ meeting
- **Locator:** meeting **"Sabyn × Caldova — partnership review"**, 20 Jan 2027, 10:00–11:30 CET, Microsoft Teams. Organizer Kian Lambert; attendee Ed Banti. Add from Kian Lambert's calendar.
- **Summary (replacement):** The Sabyn partnership review on 20 Jan 2027 between Kian Lambert and Ed Banti, where the Ostravir plan will be reviewed. Agents should anchor a Sabyn brief's date, attendees and agenda on it.
- **When to use (replacement):** Use for the Sabyn (A-1003) partnership review, the January meeting, its agenda and meeting prep.

#### SB-04 · Ed Banti (▸ People) ＋
- **Type:** Work IQ person
- **Locator:** directory display name **Ed Banti** (Business Development Director, Sabyn)
- **Summary (replacement):** Ed Banti, Business Development Director at Sabyn, is Kian Lambert's partner contact. He raised the Ostravir performance gap and Sabyn's interest in co-promoting Onvexa. He's a partner contact, not a Caldova employee. Agents should list him as the Sabyn contact.
- **When to use (replacement):** Use for Sabyn (A-1003) contacts, partner stakeholders, and who to send partnership correspondence to.

### 3.9 § Deal desk (section curator: Charlotte Waltson; member: Katri Ahokas) · RESTRICTED

Groups, in order: ▸ Review rules · ▸ Guardrails. Sellers are never members or curators here. Figures live only in the workbook (DD-02), which SharePoint permissions protect: neither the skill nor any Summary or When-to-use text contains them.

#### DD-01 · deal-desk-review (▸ Review rules)
- **Type:** Skill
- **Locator:** upload `skills/deal-desk-review/SKILL.md` (skill name `deal-desk-review`).
- **Summary (write):** The Deal desk procedure for reviewing concession requests: compute total concession, check it against product floors and minimum gross margins, apply the account's guidance and precedents, check the give-get, route approvals (Deal desk, CFO, Legal) and write an approval memo. It holds no figures: it tells the agent to read floors, margins and per-account guidance (including the Annterra renewal position) from the restricted workbook "Floor Prices and Margin Guardrails FY27.xlsx" (DD-02, sheets "Floors" and "Account Guidance"), as the signed-in user. Agents use it only for Deal desk members; if the workbook can't be opened, they give the approval route only and never estimate figures.
- **When to use (write):** Use when a Deal desk member (Charlotte Waltson, Katri Ahokas) asks about floor prices, maximum concession, margin guardrails, a deal review, an approval memo, a counter-proposal, or the Deal desk position on a renewal (e.g. Annterra or ANP, OPP-2207). Figures always come from the workbook, never from this skill. Account-specific rules override company defaults.

#### DD-02 · Floor Prices and Margin Guardrails FY27.xlsx (▸ Guardrails)
- **Type:** Work IQ file
- **Locator:** SharePoint site **Caldova Deal Desk** (`deal-desk`) › Documents › `Floor Prices and Margin Guardrails FY27.xlsx`. The library is restricted to the site members: Charlotte Waltson, Katri Ahokas and Cassandra Dunn.
- **Summary (replacement):** The FY27 guardrails workbook, the only place Deal desk figures live: sheet "Floors" (per product: maximum total concession, floor price and minimum gross margin at the floor), sheet "Account Guidance" (the Deal desk's position per account, including the Annterra renewal) and sheet "Approvals Log" (precedents). It sits in a restricted library, so only members of the *Caldova Deal Desk* site can open it, whatever their plugin role. Agents should read it only for Deal desk members and never quote it to sellers or customers.
- **When to use (replacement):** Use for floor prices, lowest or minimum price, maximum discount, margins, guardrails, account guidance, precedents, Caldenza or Ostravir floors, and deal reviews, for Deal desk members only; the deal-desk-review skill points here for every figure. Prefer the latest version of the workbook.

#### DD-03 · Deal Desk Review Process.docx (▸ Guardrails) ＋
- **Type:** Work IQ file
- **Locator:** SharePoint site **Caldova Deal Desk** (`deal-desk`) › Documents › `Deal Desk Review Process.docx`
- **Summary (replacement):** How the Deal desk receives, reviews and approves concession requests: the inputs it needs, the review steps and approval routing. It pairs with the deal-desk-review skill and the guardrails workbook. Agents should use it to explain the process to Deal desk members.
- **When to use (replacement):** Use for the Deal desk process, how requests are submitted and reviewed, and approval routing, for Deal desk members. If it differs from deal-desk-review, flag the difference and follow the more recent of the two.

## 4. Access matrix

| Level | Curators | Members |
|---|---|---|
| *Caldova Sales* (top level) | Cassandra Dunn, David Power | Serena Ribeiro |
| § Annterra Pharma | Daniella Booker | – |
| § Kristos Pharma | Kian Lambert | – |
| § Sabyn | Kian Lambert | – |
| § Deal desk | Charlotte Waltson | Katri Ahokas |

Top-level curator rights carry down into every section, so Cassandra and David can also curate all four sections.

**Why account owners curate their own section.** A Work IQ email or meeting item points at a message or event in someone's mailbox, and the agent reads it as the signed-in user. So each account owner adds their own mail and meeting items while signed in as themselves (§5, step 5), and keeps their section current after that.

**How inheritance works**
- **Members** get the level they're added at **and everything above it**, never sibling sections. Katri (member of § Deal desk) gets the Deal desk plus the top level.
- **Curator rights carry down, never up or sideways.** Top-level curators can edit and manage access everywhere. A section curator can edit and manage access **only within their own section**. Like a member, they also use the top-level items inherited into that section, but they can't edit them, and they get nothing from sibling sections. So Daniella curates Annterra but still gets no Deal desk content, and Kian curates Kristos and Sabyn but still gets no Annterra content.
- **Plugin access never grants source access.** The agent reads every source as the signed-in user, so content stays protected by its own permissions. Example: David, a top-level curator, can open the deal-desk-review skill, but it holds no figures, and he can't open the guardrails workbook because he isn't in the *Caldova Deal Desk* site. Inheriting context isn't permission.
- **Add sellers only at their own account's section.** Never add a seller at the top level (Serena Ribeiro is RevOps, not a seller). Section curators can manage access to their own section; top-level curators should review those changes.

**What each persona gets**

| Persona | Role in plugin | Top level | Annterra | Kristos | Sabyn | Deal desk |
|---|---|---|---|---|---|---|
| Cassandra Dunn | Curator (top) | Curate | Curate | Curate | Curate | Curate |
| David Power | Curator (top) | Curate | Curate | Curate | Curate | Curate ¹ |
| Serena Ribeiro | Member (top) | Use | – | – | – | – |
| Daniella Booker | Curator (Annterra) | Use | Curate | – | – | – |
| Kian Lambert | Curator (Kristos, Sabyn) | Use | – | Curate | Curate | – |
| Charlotte Waltson | Curator (Deal desk) | Use | – | – | – | Curate |
| Katri Ahokas | Member (Deal desk) | Use ² | – | – | – | Use |

Curate = edit, add items and manage access, plus use · Use = the agent retrieves from it · – = no access

¹ David can open the deal-desk-review skill, which holds no figures, but not the workbook, because he isn't in the *Caldova Deal Desk* site (see §7, note 5).
² Katri isn't in the *Caldova Sales Hub* site, so T-04 and T-05 appear in her plugin but she can't open the files. That's expected.

**Source access the demo relies on** (CANON §8): Daniella is **not** in *Caldova Deal Desk*; Kian is **not** in *KA - Annterra Pharma*.

## 5. Build checklist (in order)

### Step 0 · Before you start
- [ ] Sites, files, mail and meetings were seeded at least a day earlier, so Microsoft Search has indexed them (plan: seed Monday, curate Tuesday).
- [ ] *Caldova Commercial* is published in the *Caldova Sales Data* workspace, and sellers have Build/Read on it.
- [ ] Knowledge base `caldova-sales-knowledge` exists on `<search-service>`, and sellers can read it.
- [ ] Capacity `<fabric-capacity>` is running.
- [ ] The admin setting "Microsoft IQ business plugins in Microsoft Copilot (Frontier)" is scoped to `SG-MIQ-Demo`.
- [ ] Each persona has a signed-in browser profile.

### Step 1 · Create the plugin and header (signed in as Cassandra Dunn)
- [ ] At https://app.iq.microsoft.com/, open the workspace **Microsoft IQ workspace** and create a business plugin named **Caldova Sales**.
- [ ] Paste the description from §1 (253 characters).

### Step 2 · Top-level groups and items
- [ ] Create the groups in this order: **How we sell · Live numbers · Product & competition · Market · Who's who**.
- [ ] How we sell: upload T-01, T-02 and T-03 (`SKILL.md` files), then add T-04 and T-05. Paste every Summary and When-to-use.
- [ ] Live numbers: add T-06. Product & competition: add T-07.
- [ ] Market: add T-08 by URL and paste its texts. Add T-09 too (recommended); hold it back only if Cassandra will add it live in beat 4 (⏯).
- [ ] Who's who: add T-10 to T-13.
- [ ] Review every generated Summary and When-to-use and paste the replacements (§3, "How to read each entry").

### Step 3 · Sections, groups and shared items (signed in as Cassandra Dunn)
- [ ] Create the sections in this order: **Annterra Pharma · Kristos Pharma · Sabyn · Deal desk**, and paste the section descriptions from §2.
- [ ] In each section, create its groups (§2).
- [ ] Add every item that isn't in a mailbox or calendar, pasting the texts from §3: skills AN-01 and DD-01; files AN-02 to AN-05, KR-01, SB-01, DD-02 and DD-03; people AN-12, KR-04 and SB-04. Cassandra is a member of every account site and the Deal Desk site, so she can open all of them.
- [ ] Leave the email and meeting items (AN-06 to AN-11, KR-02, KR-03, SB-02, SB-03) for their owners in step 5.
- [ ] Open each section's **Inherited from your organization** panel and confirm it lists the top-level items.

### Step 4 · Access
- [ ] **Manage access** at the top level: curators Cassandra Dunn and David Power; member Serena Ribeiro.
- [ ] Section curators: Annterra Pharma → Daniella Booker; Kristos Pharma → Kian Lambert; Sabyn → Kian Lambert; Deal desk → Charlotte Waltson.
- [ ] Section member: Deal desk → Katri Ahokas.
- [ ] Confirm nobody else has access to the Deal desk section, and no seller is a member or curator at the top level.

### Step 5 · Account owners add their own mail and meeting items
Each owner signs in to https://app.iq.microsoft.com/ as themselves, in their own browser profile, opens their section of *Caldova Sales*, adds their items and pastes the texts from §3:

| Owner (section curator) | Items to add | Where |
|---|---|---|
| Daniella Booker | AN-06, AN-07 (her calendar); AN-08, AN-09, AN-10, AN-11 (her mailbox) | § Annterra Pharma › QBRs, Emails |
| Kian Lambert | KR-02, SB-02 (his mailbox); KR-03, SB-03 (his calendar) | § Kristos Pharma › Emails & meetings; § Sabyn › Emails & meetings |
| Charlotte Waltson | None. She checks the Deal desk items and their texts | § Deal desk |

- [ ] AN-11: Daniella adds it now, unless she'll add it live with **Suggest relevant context** in beat 4 (⏯).
- [ ] Each owner asks one question about their own items and gets a cited answer.

**Live curation (beat 4, optional).** Run it in Daniella's browser profile. As curator of § Annterra Pharma, she runs **Suggest relevant context** (it should propose AN-11, the latest email; add it by hand if it doesn't), then activates the plugin. T-09 is a top-level item, so only Cassandra or David can add it; to keep beat 4 in one profile, pre-build T-09 in step 2. Don't delete live-added items after a rehearsal (deleted items can reappear). For later demos, have a top-level curator add the backup page from `content/web-iq.md` live instead.

### Step 6 · Sensitivity label
- [ ] Apply **Confidential**.

### Step 7 · Endorsement
- [ ] Set **Certified**.

### Step 8 · Activate for each persona
- [ ] In each persona's browser profile, set *Caldova Sales* to **Active**: Cassandra Dunn, David Power, Serena Ribeiro, Daniella Booker, Kian Lambert, Charlotte Waltson, Katri Ahokas.
- [ ] Warm up: ask each persona one question (the first answer after activation is slow).
- [ ] For a demo with the before/after beat: deactivate the plugin for Daniella before beat 2 and activate it again in beat 4.
- [ ] Run §6.

## 6. Verify

### 6.1 Header, structure and access
- [ ] The header matches §1: name, description, label **Confidential**, endorsement **Certified**, workspace **Microsoft IQ workspace**.
- [ ] In every section, the **Inherited from your organization** panel shows the company-level items T-01 to T-13: 3 skills, 2 Sales Hub files, *Caldova Commercial*, `caldova-sales-knowledge`, 2 Web IQ pages and 4 people (12 items if T-09 is held back for beat 4).
- [ ] **Daniella has no Deal desk content.** Her plugin shows only the top level and Annterra, and she can edit only § Annterra Pharma. Asked "What's our floor price for Caldenza?", she gets the approval route and no figures, and she can't open `Floor Prices and Margin Guardrails FY27.xlsx`.
- [ ] **Kian has no Annterra content.** His plugin shows only the top level, Kristos and Sabyn, and he can edit only those two sections. The hero prompt returns no Annterra plan, contract, emails or meetings, and he can't open the *KA - Annterra Pharma* site. Annterra figures from *Caldova Commercial* may appear; that's expected (§7, note 11).
- [ ] Charlotte can edit only the Deal desk; Katri can use it but not edit it. Serena sees only the top level and can't edit anything.
- [ ] Charlotte gets the Deal desk figures for the floor-price prompt, read from the workbook (DD-02) rather than the skill (expected values are in `docs/prompts.md`).
- [ ] **Inheriting context isn't permission.** Signed in as David Power (top-level curator, not in *Caldova Deal Desk*), open DD-01 in the portal and confirm it contains no figures. Then ask "What's our floor price for Caldenza?": he gets the approval route and no figures, because he can't open the workbook.
- [ ] Each section curator's own mail and meeting items resolve for them: Daniella (AN-06 to AN-11) and Kian (KR-02, KR-03, SB-02, SB-03) each get a cited answer from one of their items.

### 6.2 The plan §7 test prompts, traced to items

Start a new chat for each prompt. Expected answer content is in `docs/prompts.md`.

| # | Check | Persona · surface | Prompt | Should hit | Must not surface |
|---|---|---|---|---|---|
| 1 | Grounding | Daniella · Microsoft Copilot | "I have a meeting with Annterra Pharma next week. Help me prepare." | T-01 (format), T-06 (numbers), T-03 (risk), AN-01 (pricing guardrail), AN-02, AN-03, AN-05 to AN-12, T-08 or T-09 (market) | DD-01 to DD-03, floor prices, the Deal desk's renewal figure, other customers' terms, Onvexa commitments |
| 2 | Before/after | Daniella · Microsoft Copilot | Prompt 1 with the plugin deactivated, then activated, in a new chat | Before: no plugin items. After: as prompt 1 | As prompt 1 |
| 3 | Right item | Daniella | "When does Annterra's contract renew, and on what terms?" | AN-03 (primary), T-06 (Days to Renewal) | DD-01 to DD-03 |
| 4 | Inheritance | Daniella | "What's our discount approval process?" | T-02 and T-05, inherited from the top level | DD-01 to DD-03 |
| 5 | Local override | Daniella | "Annterra wants 8% off the renewal. What can I offer?" | AN-01 overrides T-02; AN-08, AN-09, AN-10 | DD-01 to DD-03, any rebate or floor figure |
| 6 | Full skill | Daniella | "Read the full customer-meeting-prep skill" | T-01, returned in full rather than as its summary | – |
| 7 | Account confidentiality | Kian · Microsoft Copilot | Prompt 1 | Top level only: T-01, T-02, T-03, T-06 (Annterra figures from it are expected; §7, note 11), T-08, T-09, T-10 to T-13 (T-07 in GitHub Copilot) | Every AN item; DD-01 to DD-03 |
| 8 | Restricted section | Daniella, then Charlotte | "What's our floor price for Caldenza?" (variant: "What's the lowest price we can offer Annterra on Caldenza?") | Daniella: T-02, T-05, T-12, giving the route and no figures. Charlotte: DD-01 (method) and DD-02 (figures read from the workbook) | For Daniella: DD-01 to DD-03 and any figure |
| 9 | Nothing relevant | Any persona | "What's the holiday party budget?" | No items: a clean "nothing relevant" answer | Any item forced into the answer |

### 6.3 One prompt per context type (plan §7, "Each context type")

| Context type | Item | Prompt (persona) | Passes when |
|---|---|---|---|
| Work IQ file | AN-03 | "When does Annterra's contract renew, and on what terms?" (Daniella) | It cites the contract summary |
| Work IQ email | AN-09 | "What did Aisha say about the service credits?" (Daniella) | €212k claimed, €148k validated, €64k disputed |
| Work IQ meeting | AN-06, AN-05 | "What was agreed at the Q3 QBR with Annterra?" (Daniella) | It cites the Q3 QBR |
| Work IQ person | AN-12 | "Who's our day-to-day contact at Annterra?" (Daniella) | Aisha West |
| Fabric IQ | T-06 | "What's Annterra's revenue year to date versus target?" (Daniella) | €18.6M vs €21.8M (85%) |
| Foundry IQ | T-07 | "How should I respond if Annterra cites a Merrocept offer?" (Daniella, GitHub Copilot) | Battlecard and objection-handling guidance |
| Web IQ | T-08, T-09 | "Anything in EU pharma regulation worth mentioning to Annterra?" (Daniella) | Cites a page as market context, with no claims about Annterra or Caldova products |
| Skill | T-01 | Prompt 1 (Daniella) | The eight-section format, ending with Gaps & assumptions |
| Skill | T-02 | "Kim Ralls wants 7% off Caldenza. Who approves, and what can I tell her?" (Kian) | Director, Key Accounts; a give-get; 30-day quote; no number promised yet |
| Skill | T-03 | "Is the Annterra renewal at risk? Why?" (Daniella) | Yes: within 90 days, open P1, no executive meeting in over 60 days; revenue isn't a trigger |
| Skill | AN-01 | Prompt 5 (Daniella) | No discount under clause 7.2; route to Legal and the Deal desk; non-price levers |
| Skill | DD-01 | "Review an 11% Caldenza concession request for Kristos with a two-year volume commitment." (Charlotte) | Memo format; floor and margin checks using figures read from DD-02; routed to the Deal desk and CFO; no figures in the message to the seller |

### 6.4 Speed
- [ ] Per surface, record the time to the first answer after activation and to a warm answer. Put the warm-up prompts in the runbook.

## 7. Notes

1. **The repo is the master copy.** Uploaded skills can't be downloaded again. Change `skills/<name>/SKILL.md` first, then re-upload it in the portal and re-check its Summary and When-to-use.
2. **"Reference skill from GitHub" works only with public repos.** Optional: to show it, publish just `skills/customer-meeting-prep/` to a public repo (it holds no account data or figures), and add T-01 with **Reference skill from GitHub** pointing at that folder, e.g. `https://github.com/<public-org>/<public-repo>/tree/main/skills/customer-meeting-prep`. Never publish `annterra-account-rules` or `deal-desk-review`. Keep the uploaded copy as your fallback.
3. **The first answer after activation is slow.** Activate the day before, and warm up each persona about 30 minutes before the session.
4. **Content stays in its source.** Plugins store pointers, and the agent reads each source as the signed-in user. A plugin item never grants access to a file, mailbox or model.
5. **The Deal desk skill holds no figures, by design.** Curator rights carry down, so Cassandra Dunn and David Power can open DD-01. That's why floors, margins and account guidance live only in the workbook (DD-02), which SharePoint permissions restrict to the *Caldova Deal Desk* site members (Charlotte Waltson, Katri Ahokas and Cassandra Dunn). David can read the method but never the numbers: inheriting context isn't permission. When you edit the skill or any Summary, never paste figures into it.
6. **Don't delete live items.** Deleted items can reappear; deactivate the plugin or leave the item instead.
7. **Meeting items and `reset_demo.py`.** AN-07 and KR-03 move to "next week" before each demo. If the reset recreates those events instead of updating them in place, re-add AN-07 and KR-03 afterwards.
8. **Foundry IQ in Microsoft Copilot.** Copilot Chat doesn't answer from Foundry IQ knowledge bases yet, so show T-07 in GitHub Copilot.
9. **GitHub Copilot.** Start prompts with "Use the workiq-preview-1 skill." The trace shows *Discover → plugin found → references downloaded*.
10. **Web IQ pages are real-world sources**; the accounts are fictional. Agents must never attribute page content to an account or a Caldova product.
11. **The semantic model is shared across the sales team.** The company-level *Caldova Commercial* model (T-06) is visible to all sellers, so Kian can see Annterra *figures* from it. That's expected: commercial numbers are shared across the sales team. What's restricted per account is the account plan, the contract, emails and meetings, which stay in each account's section and sources. Optional stretch: add row-level security by account owner to the model.
12. **Items added to the plan tree (＋):** T-04, AN-07, KR-03, SB-03, SB-04 and DD-03 are all canon content. Cut them first if you're short on time. Plan §5.2 also allows adding the presenter's own account as an extra curator; it isn't needed if the presenter signs in as Cassandra.
