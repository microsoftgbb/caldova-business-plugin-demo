# Caldova Sales demo: scenario canon (single source of truth)

Every generated artifact (documents, emails, meetings, data, skills, plugin spec) **must** match this file exactly. If something isn't defined here, keep it vague rather than inventing conflicting facts.

## 0. Ground rules

- **Everything is fictional.** Use only the tenant personas listed in §2 and the fictional organizations below.
  - Never use real company names, real people, or real competitor products.
  - No medical or clinical claims, no efficacy or safety data, no patient data.
- **Conventions:** US English, currency EUR (€), ISO dates in data. Time zone is **Europe/Stockholm** (CET).
- **Fiscal year = calendar year:** FY26 is 2026 and FY27 is 2027.
- **Story time:** it's early December 2026. Data runs through **30 Nov 2026**.
- **The upcoming Q4 QBR is always "next week"** (Tuesday 10:00–11:30). Seeding and reset scripts set this date relative to the run date.
- **Purpose:** a Microsoft IQ *business plugin* demo of a **customer meeting briefing** (sales). The story must make sense to any industry. Caldova happens to be pharma, but keep it to plain B2B selling: plans, renewals, pricing rules, service issues, relationships.

## 1. Company and products

**Caldova** is a mid-size specialty pharmaceutical manufacturer. Its European commercial team sells through distributors and hospital groups, and through co-promotion partners.

| ID | Product | Area | Status | List price |
|---|---|---|---|---|
| P-CAL | **Caldenza** | Immunology (refrigerated, 2–8 °C) | Marketed since 2019. Flagship, about 78% of FY26 revenue | €4,800 per 10-pack |
| P-OST | **Ostravir** | Antiviral | **Launched June 2026** | €1,150 per 28-tablet pack |
| P-ONV | **Onvexa** | Oncology | In registration; expected launch Q2 2027. **Not approved:** don't promote it, quote prices, or commit to dates | n/a |

**Fictional competitors** (battlecards only):
- **Merrowind Biologics**, maker of *Merrocept*, competes with Caldenza.
- **Tellaro Pharma**, maker of *Tellavir*, competes with Ostravir.

## 2. People (exact tenant display names)

| Display name | Title | Role in the story |
|---|---|---|
| Cassandra Dunn | VP, Commercial Sales | Executive sponsor for Annterra; plugin curator |
| David Power | Director, Sales Enablement & Training | Owns the selling method and the meeting-prep skill; plugin curator |
| **Daniella Booker** | Director, Key Accounts | **Annterra account owner (hero persona)** |
| Ray Tanaka | Pharmaceutical Sales Representative | Owns some smaller accounts in the data only. **Unlicensed, no mailbox:** never a mail recipient, site member or demo persona |
| Kian Lambert | Senior Director, Field Sales | Owns Kristos Pharma and the Sabyn partnership; the "another seller" persona in the Trust beat |
| Serena Ribeiro | Manager, Commercial Operations | RevOps; owns CRM and commercial data |
| Charlotte Waltson | Director, Pricing & Contracting | Deal desk lead |
| Katri Ahokas | Chief Financial Officer | Approves concessions above 10% |
| Karin Blair | Manager, Distribution & Cold Chain Logistics | Owns the delivery-performance fix |
| Daisy Phillips | Customer Service Lead | Owns case CS-10482 |
| Aisha West | Sales Manager, Annterra Pharma | **Customer contact** (Annterra) |
| Kim Ralls | Sales Manager, Kristos Pharma | **Customer contact** (Kristos) |
| Ed Banti | Business Development Director, Sabyn | **Partner contact** (Sabyn) |
| Microsoft Administrator | (no title; the demo tenant's admin account) | **The presenter, and the only account that signs in** (plan v3). A member of every key-account team: copied on all account email, invited to all account meetings, a member of every site except Caldova Deal Desk. Curates the plugin. |

Some fictional people aren't tenant users. Mention them in text only, never as mail recipients:
- **Pieter Vos:** Head of Procurement at Annterra, and the renewal decision-maker.
- **Lena Moreau:** Commercial Director at Annterra, and Cassandra's executive counterpart.
- **Caldova Legal, Commercial Contracts team:** has no named person.

## 3. Rules used by skills and documents

**Discount & approval matrix (company default, FY27).** "Concession" means the total of discounts, rebates and free goods, measured against list price.

| Total concession | Approver |
|---|---|
| ≤ 5% | Account owner (the seller) |
| > 5% and ≤ 10% | Director, Key Accounts |
| > 10% | Deal desk (Charlotte Waltson) **and** CFO (Katri Ahokas) |
| Any **non-standard term**: price protection, SLA or service-credit changes, exclusivity, payment terms over 60 days | Legal (Commercial Contracts) **and** Deal desk |

Further rules:
- Every concession needs a give-get (volume, term or forecast commitment).
- Quotes are valid for 30 days.
- Sellers never see or quote floor prices; only the Deal desk holds them.
- **Account-specific rules override these company defaults** (see Annterra in §4).

**At-risk renewal (definition).** A renewal is at risk when its date is **within 90 days** *and* at least one of these is true:
1. There's an open **P1 or P2** service case.
2. YTD revenue is **below 80%** of the pro-rata target.
3. There's been **no executive-sponsor meeting in the last 60 days**.

**Meeting-prep standard.** A brief has eight sections:
1. Account snapshot
2. People & relationships
3. Since the last meeting
4. Pipeline & renewal
5. Risks & issues
6. Talking points
7. Our asks
8. Proposed agenda & next steps

Every brief must also:
- Cite its sources.
- Flag any data older than 90 days.
- Never include floor prices, other customers' terms, or promises about unapproved products.

## 4. Accounts: key facts (must match across docs, emails and data)

### Annterra Pharma (A-1001): the hero account

**Profile**
- Pharmaceutical distributor covering the Netherlands, Belgium and the Nordics. Tier: **Strategic**. HQ: Rotterdam.
- Owner: Daniella Booker. Executive sponsor: Cassandra Dunn.
- Contacts: Aisha West (day-to-day), Pieter Vos (procurement, renewal decision), Lena Moreau (executive).

**Contract:** Master Supply Agreement **ANP-MSA-2024-01**, signed 1 Mar 2024.
- **Schedule A** (volume commitment) **expires 28 Feb 2027**. The renewal is in negotiation.
- **Schedule B** (price schedule) is **fixed until 31 Dec 2027** under the **clause 7.2** price protection. Prices can't change, and no discounts can be given, without a Legal-negotiated amendment.
- **Rebate (clause 8.1):** 3% annual volume rebate when purchases reach €20M or more.
- **SLA (clause 11.4):** monthly OTIF of at least 98%. The service credit is 1% of the affected order value per late day, capped at 10% per order.

**FY26 revenue** (€M; target €24.0M = Caldenza 21.0 + Ostravir 3.0)
- Caldenza monthly target 1.75.
- Ostravir monthly targets: Jun 0.40, Jul 0.40, Aug 0.42, Sep 0.44, Oct 0.44, Nov 0.45, Dec 0.45.
- **Jan–Nov target €21.80M.**

| Month 2026 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Caldenza actual | 1.66 | 1.61 | 1.70 | 1.58 | 1.64 | 1.55 | 1.62 | 1.58 | 1.21 | 1.32 | 1.43 |
| Ostravir actual | – | – | – | – | – | 0.12 | 0.21 | 0.27 | 0.30 | 0.36 | 0.44 |
| OTIF % | 99.1 | 98.7 | 99.0 | 98.4 | 98.9 | 98.2 | 98.9 | 97.6 | **85.8** | 93.5 | 97.9 |

- **YTD Jan–Nov: €18.60M** (Caldenza 16.90, Ostravir 1.70), which is **85.3% of the pro-rata target**.
- **Q3 2026:** €5.19M against a €6.51M target (80%). Q3 OTIF averaged **94.1%**.
- FY25 revenue: €21.30M (Caldenza only).

**Delivery issue and service case**
- Cause: September cold-chain carrier capacity shortfall. Karin Blair added a **second carrier from 15 Oct**, and November OTIF recovered to 97.9%.
- **Case CS-10482:** P1, **Open**, opened **18 Nov 2026**, owner Daisy Phillips.
  - Subject: "Late Caldenza deliveries Sept–Oct and service credit claim".
  - Annterra claims **€212,000** for **14 late orders** (3 Sep–14 Oct) under clause 11.4. They were large refrigerated consignments worth **€2.12M** in total, each delivered 10+ days late, so every order hit the **10% cap**.
  - Caldova has validated **€148,000**: the 8 orders delivered 3 Sep–8 Oct, worth €1.48M. The remaining **€64,000 is disputed**: the 6 orders delayed on 9–14 Oct, worth €0.64M, which hit Annterra's own Rotterdam receiving-dock closure.

**Pipeline**

| ID | Opportunity | Stage | Value | Probability | Close | Next step |
|---|---|---|---|---|---|---|
| OPP-2207 | Annterra – MSA volume renewal 2027–2029 | Negotiation | €24.0M/yr | 60% | 28 Feb 2027 | "Agree renewal terms at Q4 QBR; Legal to draft Schedule A amendment" |
| OPP-2231 | Annterra – Ostravir hospital-channel expansion (Benelux) | Proposal | €3.2M/yr | 40% | 31 Mar 2027 | — |

**Customer asks** (from email)
1. An **8% price reduction** on Caldenza from 1 Mar 2027. Annterra cites a competing Merrowind Biologics offer and the Sept–Oct delivery failures.
2. Payment of the **€212k** in service credits.
3. Ostravir launch support for Benelux hospitals (education events, co-marketing funds) and 2027 supply allocation.

**What Daniella can offer under the rules.** She **can't cut price**: Schedule B is fixed until 31 Dec 2027, and the Annterra override applies. Anything commercial goes through Legal and the Deal desk. Her realistic options:
- (a) Discuss a rebate-tier change in the renewed Schedule A, via Legal and the Deal desk.
- (b) Settle the **validated €148k** promptly.
- (c) Offer a non-price **Ostravir launch-support package**.

**Relationship:** the last executive meeting was the **Q3 QBR on 10 Sep 2026**, attended by Cassandra Dunn. Since then there's been **no executive contact**, and Lena Moreau has gone quiet.

**At risk? YES.**
- Renewal on 28 Feb 2027 is within 90 days.
- There's an **open P1** (CS-10482).
- There's been no executive meeting in over 60 days (last one 10 Sep).
- (Revenue at 85% of target isn't a trigger.)

### Kristos Pharma (A-1002)

- **Profile:** specialty distributor in Spain, Portugal and Italy. Tier: Growth. HQ: Madrid. Owner: Kian Lambert. Contact: Kim Ralls.
- **Contract:** Distribution Agreement **KRS-DA-2025-03**, start 1 Jul 2025, **renewal 30 Jun 2027**. Standard price list with no price protection. Rebate: 2% when purchases reach €8M.
- **FY26 revenue:** target €9.0M (Caldenza €0.70M per month; Ostravir Jun 0.06, Jul 0.07, Aug 0.08, Sep 0.09, Oct 0.10, Nov 0.10, Dec 0.10).
  - Jan–Nov target €8.20M; **actual €8.70M** (Caldenza 8.20, Ostravir 0.50), or **106%**.
- **Delivery:** OTIF steady at 98.5–99.3%. **No open P1 or P2** cases; one P3 is closed.
- **Pipeline:** OPP-2219 "Kristos – Caldenza regional hospital tender (Lombardy)": Qualification, €2.1M/yr, 25%, close 30 Apr 2027.
- **Not at risk.**

### Sabyn (A-1003)

- **Profile:** co-promotion partner for **Ostravir in Poland and Czechia**. Tier: Partner. HQ: Warsaw. Owner: Kian Lambert. Contact: Ed Banti.
- **Agreement:** **SBN-CPA-2026-01**, effective 1 Jun 2026, runs to 31 May 2028. The **partnership review is on 20 Jan 2027**.
- **Performance:** Ostravir revenue Jun–Nov was **€1.10M against a €1.20M plan**.
  - Actuals: Jun 0.10, Jul 0.15, Aug 0.18, Sep 0.20, Oct 0.22, Nov 0.25.
  - Plan: Jun 0.12, Jul 0.16, Aug 0.20, Sep 0.22, Oct 0.24, Nov 0.26 (Dec plan 0.28).
- Ed wants to discuss co-promoting **Onvexa** once it's approved. The only acceptable answer: no commercial terms before approval; BD can explore under a confidentiality agreement.
- **Not at risk.**

### Other accounts (data realism only)

Use about 22 more fictional accounts with Microsoft-style fictitious names, for example: Lamna Healthcare, Northwind Health, Fabrikam Specialty Pharmacy, Contoso Hospital Group, Tailspin Clinics, Litware Medical Supply, Proseware Pharmacy, Wide World Health Supply, Adventure Works Hospitals, Relecloud Health, Trey Research Hospitals, Wingtip Pharmacy, Coho Health, VanArsdel Medical, A. Datum Health, Humongous Health, Lucerne Clinics, Woodgrove Health Partners, Alpine Pharma Distribution, Margie's Pharmacy, Fourth Street Clinics, Blue Lake Hospitals.
- Owners come from the sellers in §2.
- None of them is a hero.
- At most **two** of them may be at risk.

## 5. Deal desk (restricted: only Deal desk members may see this)

| Product | Maximum total concession (the floor) | Floor price | Minimum gross margin at floor |
|---|---|---|---|
| Caldenza | 12% | €4,224 per 10-pack | 68% |
| Ostravir | 10% | €1,035 per pack | 61% |

For the Annterra renewal, the Deal desk would support at most a **4.5% rebate tier at ≥ €24M/yr** in the renewed Schedule A, plus settling the validated €148k. This figure is restricted: sellers must never see it.

## 6. Calendar

| Key | Title | When | Organizer | Attendees |
|---|---|---|---|---|
| annterra-q3-qbr | Annterra Pharma × Caldova — Q3 2026 QBR | Thu **10 Sep 2026**, 10:00–11:30 | Aisha West | Daniella Booker, Cassandra Dunn, Karin Blair |
| annterra-q4-qbr | Annterra Pharma × Caldova — Q4 2026 QBR | **Next week, Tuesday**, 10:00–11:30 (relative) | Aisha West | Daniella Booker, Cassandra Dunn, Karin Blair |
| annterra-prep | Annterra QBR — internal prep | **Next week, Monday**, 15:00–15:45 (relative) | Daniella Booker | Cassandra Dunn |
| kristos-2027 | Kristos Pharma × Caldova — 2027 planning | **Next week, Thursday**, 14:00–15:00 (relative) | Kian Lambert | Kim Ralls |
| sabyn-review | Sabyn × Caldova — partnership review | **20 Jan 2027**, 10:00–11:30 | Kian Lambert | Ed Banti |

- Q3 QBR location: "Annterra HQ, Rotterdam + Microsoft Teams". All other meetings are on Microsoft Teams.
- **Microsoft Administrator** (the presenter) is also an attendee of every meeting above (plan v3).
- **Q4 QBR agenda** (in the invite body):
  1. Renewal 2027–2029 and pricing
  2. Delivery performance and service credits
  3. Ostravir Benelux expansion
  4. 2027 forecast

## 7. Mail threads (seeded in this order, with real send dates)

| Key | Subject | Messages |
|---|---|---|
| annterra-renewal | Annterra renewal 2027–2029: pricing expectations | ① Aisha West → Daniella Booker, cc Cassandra Dunn: procurement (Pieter Vos) expects **8% off Caldenza from 1 Mar 2027**, citing a Merrowind offer and the delivery failures; asks for a proposal before the Q4 QBR. ② Daniella reply-all: thanks; will review internally and come back; suggests covering it at the QBR. **Daniella's reply must not mention price protection or approvals**, so the plugin supplies those rules. |
| annterra-credits | Late Caldenza deliveries Sept–Oct — service credit claim (CS-10482) | ① Aisha West → Daniella Booker, cc Daisy Phillips: 14 late orders; claims **€212,000** under clause 11.4; asks for confirmation by end of month. ② Daisy Phillips reply-all, adding Karin Blair: validated **€148,000**; **€64,000 disputed** (9–14 Oct receiving-dock closure at Annterra); second carrier in place since 15 Oct; November OTIF 97.9%. |
| annterra-ostravir | Ostravir for Benelux hospitals — launch support? | ① Aisha West → Daniella Booker: Annterra's hospital-channel team sees Ostravir demand in Benelux hospitals; asks about launch support (education events, co-marketing funds) and 2027 supply allocation. |
| annterra-internal | Annterra QBR — let's get ahead of the renewal | ① Cassandra Dunn → Daniella Booker: asks for a brief before the QBR; worried there's been no executive contact with Lena Moreau since September; wants to protect the renewal. |
| kristos-forecast | Kristos 2027 forecast and Lombardy tender support | ① Kim Ralls → Kian Lambert: shares the 2027 forecast (Caldenza +6%); asks for the tender dossier and a supply-guarantee letter by 15 Jan 2027. |
| sabyn-review | Ostravir H2 performance and Onvexa co-promotion interest | ① Ed Banti → Kian Lambert: Ostravir at €1.10M vs €1.20M plan; wants to discuss Onvexa co-promotion after approval. ② Kian reply: happy to review the Ostravir plan on 20 Jan; can't discuss Onvexa commercial terms before approval; BD can explore under a confidentiality agreement. |

**Plan v3:** Microsoft Administrator is on **cc** of the first message of every thread above, so every reply-all reaches it too. The threads were sent a second time on 7 Dec to add it; earlier copies remain in the other mailboxes.

## 8. SharePoint (Microsoft 365 group-connected team sites)

| Site / group | Members (**owner** in bold) | Files (built from `content/sharepoint/<folder>/`) |
|---|---|---|
| **Caldova Sales Hub** (`sales-hub`) | **David Power**, Cassandra Dunn, Daniella Booker, Kian Lambert, Serena Ribeiro, Charlotte Waltson | Caldova Selling Method.docx · Discount and Approval Matrix FY27.docx |
| **KA - Annterra Pharma** (`ka-annterra-pharma`) | **Daniella Booker**, Cassandra Dunn | Annterra Pharma - Account Plan FY27.docx · Annterra Pharma - Q3 2026 QBR.pptx · Annterra Pharma - Contract Summary ANP-MSA-2024-01.docx · Annterra Pharma - Q3 2026 QBR Notes.docx |
| **KA - Kristos Pharma** (`ka-kristos-pharma`) | **Kian Lambert**, Cassandra Dunn | Kristos Pharma - Account Plan FY27.docx |
| **KA - Sabyn** (`ka-sabyn`) | **Kian Lambert**, Cassandra Dunn | Sabyn - Partnership One-Pager.docx |
| **Caldova Deal Desk** (`deal-desk`) | **Charlotte Waltson**, Katri Ahokas, Cassandra Dunn | Floor Prices and Margin Guardrails FY27.xlsx · Deal Desk Review Process.docx |

**Plan v3 (single user):** Microsoft Administrator is a member of every site above except **Caldova Deal Desk**, so floor prices can never reach an answer. The persona access gaps below are kept but no longer demonstrated:
- Daniella is **not** in Deal Desk.
- Kian is **not** in KA - Annterra Pharma.

## 9. Fabric IQ

- **Workspace:** *Caldova Sales Data*, on the demo's Fabric capacity (`FABRIC_CAPACITY` in `.env`).
- **Lakehouse:** `CaldovaCommercial`.
- **Semantic model:** **Caldova Commercial**.
- **Tables:** `accounts`, `products`, `opportunities`, `revenue_monthly` (Dec 2024–Nov 2026), `contracts`, `service_cases`, `delivery_performance`.
- **Measures:** Revenue, Target, % of Target, Revenue YTD, Weighted Pipeline, Days to Renewal, Open P1/P2 Cases, Days Since Exec Meeting, At-Risk Renewal.

## 10. Foundry IQ

- **Knowledge base:** `caldova-sales-knowledge`, with documents in `content/foundry-iq/`:
  - Product sheets: Caldenza, Ostravir, Onvexa (pipeline)
  - Battlecards: Caldenza vs Merrocept; Ostravir vs Tellavir
  - Objection-handling guide
  - Case studies: Lamna Healthcare VMI; Northwind Health Ostravir onboarding
  - Customer-interaction policy
- **Search service:** the demo's Azure AI Search service (`AZURE_SEARCH_SERVICE` in `.env`).

## 11. Markdown → Office conventions (`scripts/build_office.py`)

**`*.docx.md` → Word**
- Exactly one `# Title`, then `##` and `###` headings.
- Paragraphs, `- ` bullets (indent two spaces to nest) and `1. ` numbered lists.
- Pipe tables.
- Inline `**bold**` and `*italic*`.
- No images or HTML.

**`*.pptx.md` → PowerPoint**
- Slides are separated by a line containing only `---`.
- Each slide starts with `# Slide title`.
- The body is either `- ` bullets (indent two spaces to nest, at most 6 bullets) or one pipe table (at most 7 rows).
- Speaker notes are optional; put them after a line that reads exactly `Notes:`.

**`*.xlsx/` folder → Excel**
- Each `NN-Sheet Name.csv` becomes a sheet, ordered by `NN`, named after the part following `NN-`.
- Row 1 is the header.

**Foundry IQ documents** are plain `.md` files, uploaded as they are.
