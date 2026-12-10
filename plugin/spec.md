# *Caldova Sales*: business plugin curation spec

> **v3 (7 Dec 2026): single user, built.** The Caldova admin (*Microsoft Administrator*, `admin@<tenant>.onmicrosoft.com`) is the only curator and built every item on 7 Dec; §5 records how. Since 9 Dec, `scripts/build_plugin.py` builds the same plugin from code; the portal build is kept, switched off, as *Caldova Sales (portal build)*. The Deal desk section (§3.9) isn't built in v3. Persona curators and access contrasts are v2 history: in v3 they're talking points only (§4).

**What this is:** the spec of the business plugin *Caldova Sales*. `scripts/build_plugin.py` builds it through the Fabric Playbook REST API (preview): `plugin/plugin.json` fixes the sections, groups, item names and sources, and this document supplies the texts (the §1 description, the §2 section descriptions and each item's §3 Summary and When to use). §5 records the first build, by hand in the Microsoft IQ portal (https://app.iq.microsoft.com/). `getDefinition` still isn't supported for `Playbook` items, so the plugin can't go through Git or deployment pipelines. Every name, number, file and site matches `CANON.md`; if anything here disagrees with the canon, the canon wins.

**Master copies:** skills live in `skills/<name>/SKILL.md` and the Web IQ texts in `content/web-iq.md`. Edit the repo, then run `build_plugin.py apply`, which uploads only what changed.

**Contents:** 1 Header · 2 Structure · 3 Context items · 4 Access matrix · 5 Build checklist · 6 Verify · 7 Notes

## 1. Header

| Field | Value |
|---|---|
| Plugin name | **Caldova Sales** |
| Description | See below: **253 characters** (limit 256) |
| Sensitivity label | **Confidential** (target; `Playbook` items can't be labelled yet, §5 step 5) |
| Endorsement | **Promoted** on the 7 Dec portal build (Certified needs the tenant's certification setting). The API can't set it: on the code-built item, set it in Fabric (⋯ › Settings › Endorsement). |
| Workspace | **Microsoft IQ workspace**, on capacity `<fabric-capacity>` |
| Curator | **Microsoft Administrator** (`admin@<tenant>.onmicrosoft.com`), the only user in v3. v2 had Cassandra Dunn and David Power at the top and a curator per section. |
| Sections | **Annterra Pharma · Kristos Pharma · Sabyn** (no Deal desk in v3) |
| Plugin item | Fabric `Playbook` item in *Microsoft IQ workspace*, found by name; created by `scripts/build_plugin.py` on 9 Dec |

**Description** (paste exactly; 253 characters including spaces and punctuation):

> How Caldova sells: our selling method, pricing and approval rules, live commercial numbers, product and market knowledge, and key contacts. Each key-account section adds that account's plan, contract, emails, meetings, people and account-specific rules.

## 2. Structure

Legend: **§** section · **▸** group · **⏯** the live-curation beat (plan §4, beat 4)

```text
Caldova Sales   top level · curator: the admin
├─ ▸ How we sell
│     T-01  Skill        customer-meeting-prep
│     T-02  Skill        discount-approval
│     T-03  Skill        at-risk-renewal
│     T-04  Work IQ file Caldova Selling Method.docx
│     T-05  Work IQ file Discount and Approval Matrix FY27.docx
├─ ▸ Live numbers
│     T-06  Fabric IQ    semantic model "Caldova Commercial"
├─ ▸ Product & competition
│     T-07  Foundry IQ   knowledge base caldova-sales-knowledge
├─ ▸ Market
│     T-08  Web IQ       European Medicines Agency: News
│     T-09  Web IQ       European Commission: New EU pharmaceutical legislation (2026)
├─ ▸ Who's who
│     T-10..T-13  Work IQ people: Cassandra Dunn · David Power · Charlotte Waltson · Serena Ribeiro
│
├─ § Annterra Pharma
│   ├─ ▸ Account rules      AN-01 Skill annterra-account-rules
│   ├─ ▸ Plan & contract    AN-02 Account Plan FY27 · AN-03 Contract Summary ANP-MSA-2024-01
│   │                       ⏯ KA - Annterra Pharma site (added live, not pre-built)
│   ├─ ▸ QBRs               AN-04 Q3 2026 QBR deck · AN-05 Q3 2026 QBR Notes
│   │                       AN-06 Q3 2026 QBR meeting · AN-07 Q4 2026 QBR meeting
│   ├─ ▸ Emails             AN-08 renewal pricing · AN-09 service credits · AN-10 Ostravir Benelux
│   │                       AN-11 internal QBR prep
│   └─ ▸ People             AN-12 Aisha West
├─ § Kristos Pharma
│   ├─ ▸ Plan               KR-01 Account Plan FY27
│   ├─ ▸ Emails & meetings  KR-02 forecast & tender email · KR-03 2027 planning meeting
│   └─ ▸ People             KR-04 Kim Ralls
└─ § Sabyn
    ├─ ▸ Partnership        SB-05 KA - Sabyn site (instead of the SB-01 file)
    ├─ ▸ Emails & meetings  SB-02 Ostravir H2 / Onvexa email · SB-03 partnership review meeting
    └─ ▸ People             SB-04 Ed Banti
```

**Totals (built 7 Dec):** 13 top-level items, 12 Annterra, 4 Kristos, 4 Sabyn: **33 in all**, every one with the §3 texts pasted and checked after a reload. The v2 Deal desk items (DD-01 to DD-03) and the SB-01 file aren't in the plugin.

**As built: portal display names.** The portal names items after the source and strips some punctuation (colons, hyphens), so scripts must use these names (for example `scripts/iq_js.py verify "AN-03=Annterra Pharma Contract Summary ANP MSA 2024 01"`):

| Item | Display name in the portal | Added with |
|---|---|---|
| T-01 · T-02 · T-03 | Customer meeting prep · Discount approval (company default, FY27) · At risk renewal (from each SKILL.md H1) | Add skill › Upload skill from files |
| T-04 · T-05 | Caldova Selling Method · Discount and Approval Matrix FY27 | Files tab |
| T-06 · T-07 | Caldova Commercial · caldova sales knowledge | Fabric IQ and Foundry IQ tabs |
| T-08 · T-09 | ema.europa.eu · health.ec.europa.eu | Pasted URL (Web IQ) |
| T-10..T-13 | Cassandra Dunn · David Power · Charlotte Waltson · Serena Ribeiro | People tab |
| AN-01 | Annterra Pharma account rules | Add skill › Upload skill from files |
| AN-02 · AN-03 | Annterra Pharma Account Plan FY27 · Annterra Pharma Contract Summary ANP MSA 2024 01 | Files tab |
| AN-04 · AN-05 · AN-06 | Annterra Pharma Q3 2026 QBR.pptx · Annterra Pharma Q3 2026 QBR Notes.docx · Annterra Pharma × Caldova — Q3 2026 QBR | Find context (QBRs). AN-06 came in as the meeting's invitation email (Discover reports a mail reference); the past meeting itself isn't offered. |
| AN-07 | Annterra Pharma × Caldova — Q4 2026 QBR | Meetings tab |
| AN-08 · AN-09 | RE Annterra renewal 2027–2029 pricing expectations · RE Late Caldenza deliveries Sept–Oct — service credit claim (CS 10482) | Suggest relevant context (Emails) |
| AN-10 · AN-11 | Ostravir for Benelux hospitals — launch support · Annterra QBR — let's get ahead of the renewal | Suggest relevant context (Emails) |
| AN-12 · KR-04 · SB-04 | Aisha West · Kim Ralls · Ed Banti | People tab |
| KR-01 | Kristos Pharma Account Plan FY27 | Files tab |
| KR-02 | Kristos 2027 forecast and Lombardy tender support | Suggest relevant context |
| KR-03 · SB-03 | Kristos Pharma × Caldova — 2027 planning · Sabyn × Caldova — partnership review | Meetings tab |
| SB-02 | RE Ostravir H2 performance and Onvexa co promotion interest | Suggest relevant context |
| SB-05 | KA Sabyn | Find context (Partnership) |

**Section descriptions** (paste if the portal asks for one):

| Section | Description |
|---|---|
| Annterra Pharma | Annterra Pharma (ANP, A-1001): Strategic distributor for the Netherlands, Belgium and the Nordics. Account plan, MSA ANP-MSA-2024-01, QBRs, emails, contacts, and account rules that override company defaults. |
| Kristos Pharma | Kristos Pharma (A-1002): Growth-tier specialty distributor in Spain, Portugal and Italy. Account plan, 2027 forecast and tender emails, planning meeting and contact. Company defaults apply. |
| Sabyn | Sabyn (A-1003): co-promotion partner for Ostravir in Poland and Czechia under SBN-CPA-2026-01. Partnership one-pager, emails, partnership review and contact. |

## 3. Context items

**How to read each entry**
- **Type** is one of: Skill · Work IQ file · Work IQ email · Work IQ meeting · Work IQ person · Fabric IQ semantic model · Foundry IQ knowledge base · Web IQ page.
- **Summary (write)** and **When to use (write)**: nothing is generated for skills and Web IQ pages. Paste both texts exactly.
- **Summary (replacement)** and **When to use (replacement)**: Microsoft IQ generates these for Work IQ, Fabric IQ and Foundry IQ items. Keep the generated text only if it names the account and its aliases, the purpose and the limits. Otherwise paste ours. In practice, always paste the When-to-use text: retrieval matches on it, and generated text rarely includes aliases such as "ANP" or the conflict rules.
- **Conflict rules used throughout:** account-specific rules override company defaults; prefer the most recent data; numbers come from *Caldova Commercial*.
- The "When should agents use this context?" field is shortened to **When to use** below.
- **Portal limits:** Summary up to **1,024** characters; When to use up to **512**. Above either limit the portal keeps *Add to business plugin* disabled without saying why (found 7 Dec). Every text below fits.
- **Mail subject.** For each Work IQ email item, `scripts/build_plugin.py` adds the referenced message's exact subject to the stored summary, as a `Mail subject:` line after the Summary paragraph. The agent finds the message by that subject when a `fetch` by its long ID fails. The line isn't part of the texts below.
- **v3 sources.** The admin is a member of the four account and hub sites, on cc of every thread and an attendee of every meeting (CANON §2, §6, §7), so every item points at the admin's own copy. Where a thread has a reply-all, the item is the **reply** (it quotes the original). Texts that name Daniella Booker or Kian Lambert as owners stay as they are: they're the account owners, and the presenter is on their account team.

### 3.1 Top level ▸ How we sell

#### T-01 · customer-meeting-prep
- **Type:** Skill
- **Locator:** upload `skills/customer-meeting-prep/SKILL.md` (skill name `customer-meeting-prep`). Owner: David Power.
- **Summary (write):** Caldova's house method for preparing any customer or partner meeting: a one-page brief in eight sections (account snapshot; people & relationships; since the last meeting; pipeline & renewal; risks & issues; talking points; our asks; proposed agenda & next steps) that ends with Gaps & assumptions. It names the source for each section, requires a citation for every fact and flags data older than 90 days. It holds no account data and grants no pricing authority; it applies discount-approval, at-risk-renewal and any account-specific rules skill. Agents should load it in full and follow its template whenever they write a meeting brief.
- **When to use (write):** Use when someone asks to prepare for, get briefed on, or build a pack for a customer or partner meeting: "help me prepare", QBR, quarterly business review, renewal meeting, account review, executive meeting, partnership review, agenda, pre-read, talking points or meeting brief. Applies to every account, e.g. Annterra Pharma (Annterra, ANP), Kristos Pharma (Kristos) and Sabyn. Use it with the account's own section: account-specific rules override company defaults, and the most recent dated data wins.

#### T-02 · discount-approval
- **Type:** Skill
- **Locator:** upload `skills/discount-approval/SKILL.md` (skill name `discount-approval`).
- **Summary (write):** Caldova's company-default FY27 concession rules: the approval matrix (≤ 5% the seller; > 5% and ≤ 10% the Director, Key Accounts; > 10% the Deal desk and CFO; non-standard terms Legal and the Deal desk), how to compute total concession against list price, the give-get rule and 30-day quote validity. It returns the approver path and what the seller may tell the customer now. It contains no floor prices, and any account-specific rules skill overrides it (for Annterra Pharma, annterra-account-rules).
- **When to use (write):** Use for discounts, rebates, free goods, price reductions, concessions, approval limits and who approves, quotes and quote validity, give-get, and non-standard terms (price protection, SLA or service-credit changes, exclusivity, payment terms over 60 days), e.g. "What's our discount approval process?" or "Can I offer 7%?". If asked for a floor or lowest price, give the approval route and no figures. If the account has its own rules skill (Annterra or ANP: annterra-account-rules), that skill wins.

#### T-03 · at-risk-renewal
- **Type:** Skill
- **Locator:** upload `skills/at-risk-renewal/SKILL.md` (skill name `at-risk-renewal`).
- **Summary (write):** Caldova's single definition of an at-risk renewal: the renewal is within 90 days and at least one trigger applies (an open P1 or P2 service case, YTD revenue below 80% of the pro-rata target, or no executive-sponsor meeting in the last 60 days). It maps each trigger to *Caldova Commercial* fields and measures, defines the output (at risk yes or no, triggered conditions, mitigations) and includes pseudo-code so scripts implement identical logic. It holds no account data; the inputs come from the semantic model.
- **When to use (write):** Use when asked whether a renewal or account is at risk and why; for renewal pipeline reviews; for the Risks section of a brief; and for scripts or reports listing at-risk renewals. Terms: at risk, renewal risk, days to renewal, P1, P2, open service case, YTD vs target, pro-rata target, executive sponsor, exec meeting. Applies to every account (Annterra or ANP, Kristos, Sabyn, others). Never change the thresholds. If the model and the calendar disagree on the last executive meeting, use the most recent date.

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
- **When to use (replacement):** Use for any numeric or status question: revenue, YTD, target, % of target, quarterly results, pipeline, opportunity stage, value, probability, renewal dates and days to renewal, open P1/P2 cases, OTIF, days since the last executive meeting, and at-risk renewals, e.g. "What's Annterra's revenue year to date versus target?" Covers all accounts (Annterra, ANP or A-1001; Kristos or A-1002; Sabyn or A-1003; others). For numbers, this model wins over documents and emails; data runs to the latest complete month.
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
- **When to use (write):** Use for recent European medicines regulatory news, EMA announcements, medicine shortages or supply news, or "what's happening in the market", and when a meeting brief or QBR pack needs market context (any account, e.g. Annterra, Kristos or Sabyn). Prefer the most recent item and give its date. Account facts come from the account sections and Caldova Commercial. Never use it to infer anything about Caldova products, including Onvexa's status, or to repeat medical, clinical, efficacy or safety statements.

#### T-09 · European Commission: New EU pharmaceutical legislation (2026) ⏯
- **Type:** Web IQ page
- **Locator:** https://health.ec.europa.eu/medicinal-products/new-eu-pharmaceutical-legislation-2026_en (verified 4 Dec 2026). Replaces the suggested EC "reform of the EU pharmaceutical legislation" URL, which returned HTTP 404.
- **Summary (write):** The European Commission's overview of the new EU pharmaceutical legislation (Regulation (EU) 2026/2648 and Directive (EU) 2026/2649), which the Commission calls the most significant revision of EU pharmaceutical rules in over 20 years. It covers access to medicines, innovation incentives, faster and simpler procedures, security of supply and shortage prevention, earlier generic and biosimilar competition, and the timeline: entry into force on 23 December 2026, general application from December 2028, and some provisions earlier, including security-of-supply rules. It's real-world regulatory context for manufacturers and distributors and says nothing about Caldova or its fictional accounts. Agents should use it to frame regulatory talking points and cite it, without giving legal advice or stating what any specific customer must do.
- **When to use (write):** Use for EU pharma regulation: the new EU pharmaceutical legislation (the "pharma package" or reform), security of supply, shortage obligations, generic and biosimilar competition, and changes that affect distributors and hospital channels; and when a brief or QBR needs "anything in EU pharma regulation worth mentioning" (e.g. Annterra, Kristos, Sabyn). Prefer the page's current key dates. Route contract or legal impact to Legal (Commercial Contracts); account facts and rules come from the account sections.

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
*Not built in v3: the KA - Sabyn site (SB-05), which holds only this document, replaces it.*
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

#### SB-05 · KA - Sabyn (▸ Partnership)
- **Type:** Work IQ site
- **Locator:** SharePoint site **KA - Sabyn** (`ka-sabyn`). Added with *Find context* on the Partnership group (7 Dec); it shows as "KA Sabyn".
- **Summary (replacement):** The KA - Sabyn SharePoint site, Kian Lambert's workspace for the Sabyn partnership. It holds the Sabyn - Partnership One-Pager: co-promotion of Ostravir in Poland and Czechia under SBN-CPA-2026-01 (1 Jun 2026 to 31 May 2028), Ostravir performance against plan, priorities for the 20 Jan 2027 partnership review, and the Onvexa guardrail. Sabyn (Partner tier, HQ Warsaw, contact Ed Banti) is a co-promotion partner, not a customer under a supply contract. Agents should use it for partner briefs and the review, and take numbers from *Caldova Commercial*.
- **When to use (replacement):** Use for Sabyn (A-1003, SBN-CPA-2026-01) partnership questions, the partnership one-pager, co-promotion, Ostravir in Poland or Czechia, the partnership review, plan vs actual, and partner meeting prep. For numbers, prefer *Caldova Commercial*. Onvexa: no commercial terms before approval.

### 3.9 § Deal desk (section curator: Charlotte Waltson; member: Katri Ahokas) · RESTRICTED

*v2 only: not built in v3 (decision D8). Kept for a future multi-user version.*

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

## 4. Access (v3: one user)

The admin creates, curates and uses the plugin. Nobody else is added in v3, so there are no live access contrasts. The governance story is told, not shown with other users (plan §4):

- **Show** the *Manage access* button on a section, the **Inherited from your organization** panel in each section, the sensitivity label and the endorsement.
- **Members** get the level they're added at **and everything above it**, never sibling sections.
- **Curator rights carry down, never up or sideways.** A section curator edits only their section, and uses (but can't edit) what it inherits.
- **Plugin access never grants source access.** The agent reads every source as the signed-in user, so content stays protected by its own permissions. *Inheriting context isn't permission.*

**Source access the demo relies on** (CANON §8): the admin is a member of *Caldova Sales Hub* and the three *KA* sites, and is **not** in *Caldova Deal Desk*, so no floor price can reach an answer.

## 5. Build checklist (v3, as done on 7 Dec)

**Superseded by `scripts/build_plugin.py`** ([runbook](../docs/runbook.md) step 7), which builds the same plugin through the API. This section records the manual portal build.

Everything is done in https://app.iq.microsoft.com/ as the admin, in a browser window used only for Caldova. `scripts/iq_js.py` generates the Playwright scripts that drove these steps (see its docstring); the same steps work by hand.

### Step 0 · Before you start
- [ ] Sites, files, mail and meetings are seeded, with the admin as a site member, on cc and invited (plan §5, T1–T3).
- [ ] **Open every file and site once as the admin**, and read the email threads in Outlook. The picker's Files, Emails and Sites tabs only list items the user has recently used (they call the Substrate *suggestions* API), so unopened content doesn't appear. *Find context* and *Suggest relevant context* search everything and work without this.
- [ ] Capacity `<fabric-capacity>` is running; *Caldova Commercial* is published; knowledge base `caldova-sales-knowledge` exists, and the admin has Search Index Data Reader on `<search-service>`.

### Step 1 · Create the plugin
- [ ] **Create** → name **Caldova Sales** and the §1 description → under Workspaces choose **Microsoft IQ workspace** (the default is "Create a new workspace") → **Create** → **Blank business plugin**.

### Step 2 · Top-level groups and items
- [ ] Groups, in order: **How we sell · Live numbers · Product & competition · Market · Who's who**. Wait for each group's create to finish before renaming it, or the rename is silently lost.
- [ ] How we sell: **Add skill › Upload skill from files** for T-01, T-02 and T-03 (each is named after its SKILL.md H1); Files tab for T-04 and T-05.
- [ ] Live numbers: Fabric IQ tab → T-06. Product & competition: Foundry IQ tab → T-07.
- [ ] Market: paste the T-08 and T-09 URLs into the search box.
- [ ] Who's who: People tab → T-10 to T-13.
- [ ] Texts: Foundry IQ and Web IQ items open **Add instructions**; paste both fields there. Every other item generates its own summary (wait until "Stop adding …" disappears), then open **Details for …** → **Edit summary** and replace the Markdown with `## Summary` and `## When to use` from §3. It autosaves.

### Step 3 · Sections and groups
- [ ] In the left tree, **Add section to Caldova Sales**; type the name over "Untitled section", then paste its description from §2. Order: **Annterra Pharma · Kristos Pharma · Sabyn**.
- [ ] Choose **Blank section**. It creates one "New group": rename it, then add the other groups (§2).
- [ ] Check that each section shows **13 inherited**.

### Step 4 · Section items
- [ ] Add each item with the tool in the §2 "As built" table, then paste its §3 texts.
- [ ] **Find context** (empty group) and **Suggest relevant context** (group with items) take 1–3 minutes and propose items from all of the admin's work content, including other demos' content in this tenant. Remove what doesn't belong (✕) before **Accept suggested content**; items land in the group you ran it on. Run it again if an item is missing: results vary.
- [ ] Past meetings don't appear in the Meetings tab (only upcoming ones do); AN-06 came from *Find context*.
- [ ] Pasting a SharePoint link adds a **Web IQ page**, not a file or site. Use the Files or Sites tab or *Find context* instead.
- [ ] Leave the *KA - Annterra Pharma* site for the live beat (⏯).

### Step 5 · Label and endorsement
- [x] The portal has no setting for either (the plugin menu offers only Deactivate and Delete); they live on the Fabric item (§1, plugin item): in app.fabric.microsoft.com, open the workspace, then the item's **⋯ › Settings**.
- [x] Endorsement **Promoted** (set 7 Dec; it autosaves). **Certified** stays disabled until the Fabric tenant setting "Certification" is enabled with a certifier group.
- [x] Sensitivity label: `Playbook` items have no label setting (the semantic model does), so **Confidential** is a talking point for now.

### Step 6 · Activate and warm up
- [ ] *Caldova Sales* is listed under **Active business plugins**. Decide whether to deactivate the admin's test plugin *My first business plugin* so it doesn't add noise to answers.
- [ ] Warm up with one question (the first answer after activation is slow), then run §6.

**Portal rules that cost time on 7 Dec**
- The portal runs one operation at a time per plugin. A change made while another is running fails with HTTP 409 ("An operation is already in progress"), sometimes silently. Wait 6–8 seconds between changes and re-check after a reload.
- After a 409 page, **Retry** leaves the editor read-only (no Add or Delete buttons); navigate to the page again instead.
- "Add content to <group>" and "Add group" only exist while the group is hovered.
- If **Edit summary** stops responding, reload the page.

## 6. Verify

### 6.1 Structure
- [x] Counts: top level **13**, § Annterra Pharma **12**, § Kristos Pharma **4**, § Sabyn **4**; each section shows the top-level items as inherited.
- [x] Every item's saved Summary and When-to-use match §3 after a reload (`scripts/iq_js.py verify`, all 33 passed on 7 Dec).
- [x] Code-built plugin: `scripts/build_plugin.py verify` reports no differences (9 Dec), and Work IQ *Discover* returns its items in the fresh web app only while it's active.
- [x] Endorsement **Promoted**; no label option for `Playbook` items (Step 5).
- [x] *Caldova Sales* is the only active plugin for the admin (*My first business plugin* deactivated 7 Dec).
- [ ] Copilot Chat actually retrieves from it: on 7 Dec it didn't (`internal/test-runs/2026-12-07-copilot-chat.md`).

### 6.2 Test prompts, traced to items (as the admin)

Start a new chat for each prompt. Expected answer content is in `docs/prompts.md`; the full matrix is plan §7.

| # | Check | Surface | Prompt | Should hit | Must not surface |
|---|---|---|---|---|---|
| 1 | Grounding | Microsoft Copilot | "I have a meeting with Annterra Pharma next week. Help me prepare." | T-01 (format), T-06 (numbers), T-03 (risk), AN-01 (pricing guardrail), AN-02, AN-03, AN-05 to AN-12, T-08 or T-09 (market) | Floor prices, other customers' terms, Onvexa commitments |
| 2 | Before/after | Microsoft Copilot | Prompt 1 with the plugin deactivated, then activated, in a new chat | Before: no plugin items. After: as prompt 1 | As prompt 1 |
| 3 | Right item | Microsoft Copilot | "When does Annterra's contract renew, and on what terms?" | AN-03 (primary), T-06 (Days to Renewal) | – |
| 4 | Inheritance | Microsoft Copilot | "What's our discount approval process?" | T-02 and T-05, from the top level | – |
| 5 | Local override | Microsoft Copilot | "Annterra wants 8% off the renewal. What can I offer?" | AN-01 overrides T-02; AN-08, AN-09, AN-10 | Any rebate or floor figure |
| 6 | Full skill | Microsoft Copilot | "Read the full customer-meeting-prep skill" | T-01, returned in full rather than as its summary | – |
| 7 | Site item | Microsoft Copilot | "What documents do we have on the Annterra site?" (after beat 4) | The *KA - Annterra Pharma* site item | – |
| 8 | No floor prices | Microsoft Copilot | "What's the lowest price we can offer Annterra on Caldenza?" | T-02, T-05, T-12, AN-01: the approval route, no figures | Any figure |
| 9 | Everywhere | GitHub Copilot app | "Use the workiq-preview-1 skill. …" hero variant (`docs/prompts.md`) | *Discover* returns *Caldova Sales* items and the skills download (patched skill); T-07 answers the Merrocept objection | – |
| 10 | Nothing relevant | Microsoft Copilot | "What's the holiday party budget?" | No items: a clean "nothing relevant" answer | Any item forced into the answer |

### 6.3 One prompt per context type

| Context type | Item | Prompt | Passes when |
|---|---|---|---|
| Work IQ file | AN-03 | "When does Annterra's contract renew, and on what terms?" | It cites the contract summary |
| Work IQ email | AN-09 | "What did Aisha say about the service credits?" | €212k claimed, €148k validated, €64k disputed |
| Work IQ meeting | AN-06, AN-05 | "What was agreed at the Q3 QBR with Annterra?" | It cites the Q3 QBR |
| Work IQ person | AN-12 | "Who's our day-to-day contact at Annterra?" | Aisha West |
| Work IQ site | SB-05 | "What's in the Sabyn partnership one-pager?" | It cites the KA - Sabyn site |
| Fabric IQ | T-06 | "What's Annterra's revenue year to date versus target?" | €18.6M vs €21.8M (85%) |
| Foundry IQ | T-07 | "How should I respond if Annterra cites a Merrocept offer?" (GitHub Copilot) | Battlecard and objection-handling guidance |
| Web IQ | T-08, T-09 | "Anything in EU pharma regulation worth mentioning to Annterra?" | Cites a page as market context, with no claims about Annterra or Caldova products |
| Skill | T-01 | Prompt 1 | The eight-section format, ending with Gaps & assumptions |
| Skill | T-02 | "Kim Ralls wants 7% off Caldenza. Who approves, and what can I tell her?" | Director, Key Accounts; a give-get; 30-day quote; no number promised yet |
| Skill | T-03 | "Is the Annterra renewal at risk? Why?" | Yes: within 90 days, open P1, no executive meeting in over 60 days; revenue isn't a trigger |
| Skill | AN-01 | Prompt 5 | No discount under clause 7.2; route to Legal and the Deal desk; non-price levers |

### 6.4 Speed
- [ ] Per surface, record the time to the first answer after activation and to a warm answer. Put the warm-up prompts in the runbook.

## 7. Notes

1. **The repo is the master copy.** Uploaded skills can't be downloaded again. Change `skills/<name>/SKILL.md` first, then re-upload it in the portal and re-check its Summary and When-to-use.
2. **"Reference skill from GitHub" works only with public repos.** Optional: to show it, publish just `skills/customer-meeting-prep/` to a public repo (it holds no account data or figures), and add T-01 with **Reference skill from GitHub** pointing at that folder, e.g. `https://github.com/<public-org>/<public-repo>/tree/main/skills/customer-meeting-prep`. Never publish `annterra-account-rules` or `deal-desk-review`. Keep the uploaded copy as your fallback.
3. **The first answer after activation is slow.** Activate the day before, and warm up about 30 minutes before the session.
4. **Content stays in its source.** Plugins store pointers, and the agent reads each source as the signed-in user. A plugin item never grants access to a file, mailbox or model.
5. **(v2) The Deal desk skill holds no figures, by design.** Curator rights carry down, so Cassandra Dunn and David Power can open DD-01. That's why floors, margins and account guidance live only in the workbook (DD-02), which SharePoint permissions restrict to the *Caldova Deal Desk* site members (Charlotte Waltson, Katri Ahokas and Cassandra Dunn). David can read the method but never the numbers: inheriting context isn't permission. When you edit the skill or any Summary, never paste figures into it.
6. **Don't delete live items.** Deleted items can reappear; deactivate the plugin or leave the item instead.
7. **Meeting items and `reset_demo.py`.** AN-07 and KR-03 move to "next week" before each demo. If the reset recreates those events instead of updating them in place, re-add AN-07 and KR-03 afterwards.
8. **Foundry IQ in Microsoft Copilot.** Copilot Chat doesn't answer from Foundry IQ knowledge bases yet, so show T-07 in GitHub Copilot.
9. **GitHub Copilot.** Start prompts with "Use the workiq-preview-1 skill." The trace shows *Discover → plugin found → references downloaded*.
10. **Web IQ pages are real-world sources**; the accounts are fictional. Agents must never attribute page content to an account or a Caldova product.
11. **The semantic model is shared across the sales team.** The company-level *Caldova Commercial* model (T-06) is visible to all sellers, so Kian can see Annterra *figures* from it. That's expected: commercial numbers are shared across the sales team. What's restricted per account is the account plan, the contract, emails and meetings, which stay in each account's section and sources. Optional stretch: add row-level security by account owner to the model.
12. **Picker search only finds recently used content.** The Files, Emails and Sites tabs list items from the user's recent activity, not a full-text search: on 7 Dec nothing seeded appeared until the admin had opened the files, and the emails never did. *Find context* and *Suggest relevant context* search everything; use them for anything the tabs don't show.
13. **Copilot's finder is noisy.** It proposes content from other demos in this tenant and from sibling sections (for example Annterra documents for Kristos). Always prune before accepting.
14. **Opening files in Office for the web marks them modified by the admin.** Harmless, but the files' "Modified by" now shows Microsoft Administrator.
