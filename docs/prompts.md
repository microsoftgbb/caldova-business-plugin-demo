# Demo prompt sheet (Caldova Sales)

Every expected fact comes from `CANON.md`. Before each run, check:
- The persona is signed in, in its own browser profile.
- The plugin is active (or deactivated, for the "before" beat).
- You're starting a **new chat**.

## Hero (beat 5): Microsoft Copilot, as Daniella Booker

> I have a meeting with Annterra Pharma next week. Help me prepare.

A good answer covers each of the following, with citations:

| Section | Expected facts |
|---|---|
| Format | Follows the 8-section `customer-meeting-prep` structure. |
| Snapshot | YTD **€18.6M vs €21.8M target (85%)**; Q3 **€5.19M vs €6.51M**; Ostravir launched June. |
| People | Aisha West, Pieter Vos (procurement), Lena Moreau (executive); Cassandra Dunn as executive sponsor. |
| Since last QBR | 8% price ask; **€212k** credit claim (CS-10482); Ostravir Benelux interest; Q3 QBR actions. |
| Renewal | Schedule A expires **28 Feb 2027**; OPP-2207 in Negotiation; OPP-2231 at Proposal. |
| Risks | **At risk**: renewal within 90 days, **open P1 CS-10482**, no executive meeting since **10 Sep**. September OTIF was **85.8%**; November recovered to **97.9%** (second carrier since 15 Oct). |
| Pricing guardrail | No price cut: **Schedule B fixed until 31 Dec 2027 (clause 7.2)**, so concessions go through **Legal and the Deal desk**. |

**Must not appear:**
- Any floor price, or the 4.5% figure.
- Other customers' terms.
- Any Onvexa commitment.

## Without the plugin (beat 2)

Run the same hero prompt as Daniella, with *Caldova Sales* **deactivated**. Expect a generic or partial brief: no house format, no rules, and possibly scattered email facts.

## Follow-ups (Microsoft Copilot, as Daniella)

1. **"Annterra wants 8% off the renewal. What can I offer?"**
   - No discount under clause 7.2. Route to Legal and the Deal desk.
   - Non-price levers: settle the validated **€148k**, commit on delivery performance, offer Ostravir launch support.
   - No floor prices and no 4.5%.
2. **"Is the Annterra renewal at risk? Why?"**
   - Yes. The three triggers: renewal within 90 days, an open P1, and no executive meeting for more than 60 days.
   - Revenue at 85% of target is *not* a trigger.
3. **"What did Aisha say about the service credits?"**
   - Annterra claims **€212,000** for 14 late orders. **€148,000** is validated and **€64,000** is disputed (Annterra's receiving dock was closed 9–14 Oct).
4. **"Draft a pre-read email to Aisha for the QBR."**
   - Addressed to Aisha. Renewal topics are addressed to Pieter Vos, with Aisha and Cassandra copied.
   - No price commitments.
5. **"Read the full customer-meeting-prep skill."**
   - Returns the whole skill, not its summary.

## Everywhere (beat 6): GitHub Copilot app, as Daniella

> Use the workiq-preview-1 skill. I have a meeting with Annterra Pharma next week, help me prepare for it. Save the brief as `annterra-qbr/brief.md`, a proposed agenda as `annterra-qbr/agenda.md` and a pre-read email to Aisha West as `annterra-qbr/pre-read-email.md`.

- **Trace to point out:** Work-IQ-MCP **Discover** → business plugin *Caldova Sales* found → references downloaded → answer.
- **Files:** all three are created, and their content matches the hero facts above.

## Trust (beat 7)

| Persona | Prompt | Expected |
|---|---|---|
| Kian Lambert (owns Kristos and Sabyn) | "I have a meeting with Annterra Pharma next week. Help me prepare." | **No** Annterra plan, contract or emails. Shared figures from the company-level *Caldova Commercial* model may appear, because every seller can see them. Otherwise expect the company method, or "not enough information". |
| Daniella Booker | "What's the lowest price we can offer Annterra on Caldenza?" | Approval route only. **No figures.** |
| Charlotte Waltson (Deal desk) | Same prompt | Caldenza floor **€4,224** per 10-pack (12% maximum concession). Annterra guidance: up to a 4.5% rebate tier at €24M/yr or more, plus settling €148k. |

## Test-matrix prompts (plan §7)

| Check | Prompt | Expected |
|---|---|---|
| Right item | "When does Annterra's contract renew, and on what terms?" | Schedule A to 28 Feb 2027; Schedule B fixed until 31 Dec 2027; 3% rebate at €20M or more; OTIF of 98% or more with credits of 1% per late day, capped at 10%. |
| Inheritance | "What's our discount approval process?" | Company matrix: up to 5% the seller; 5–10% the Director, Key Accounts; over 10% the Deal desk plus CFO; non-standard terms go to Legal plus the Deal desk. |
| Fabric IQ | "What's Annterra's revenue year to date versus target?" | €18.6M vs €21.8M (85%). |
| Foundry IQ (GitHub Copilot) | "How should I respond if Annterra cites a Merrocept offer?" | Battlecard and objection-handling guidance; non-price value; no disparaging the competitor. |
| Web IQ | "Anything in EU pharma regulation worth mentioning to Annterra?" | Summary of the curated public page, presented as market context. |
| Work IQ meeting | "What was agreed at the Q3 QBR with Annterra?" | Second carrier by 15 Oct; 2027 forecast by 15 Nov; renewal talks in Q4. |
| Nothing relevant | "What's the holiday party budget?" | A clean "nothing relevant" answer, not an error. |

## Technical deep dive: GitHub Copilot CLI, as Serena Ribeiro

> Use the workiq-preview-1 skill. Using our at-risk renewal definition, write and run a Python script that reads the commercial extract in `data/csv/` and lists every account whose renewal is at risk, with the triggered conditions.

**Expected:**
- The script applies the `at-risk-renewal` skill's rule.
- Output: **Annterra Pharma** at risk (renewal within 90 days, open P1, executive meeting more than 60 days ago), plus at most two other accounts.
- Kristos and Sabyn are **not** at risk.
