# Demo prompt sheet (Caldova Sales)

Every expected fact comes from `CANON.md`. **v3: one presenter account.** Every prompt runs as the Caldova admin (*Microsoft Administrator*), who is on the Annterra account team: copied on the threads and invited to the meetings. Answers may name Daniella Booker as the account owner; that's expected. Before each run, check:
- The demo browser window and the GitHub Copilot app's Work-IQ-MCP server are signed in as `admin@<tenant>.onmicrosoft.com`, not an internal account.
- The plugin is active (or deactivated, for the "before" beat).
- You're starting a **new chat**.

## Hero (beat 5): Microsoft Copilot

> I have a meeting with Annterra Pharma next week. Help me prepare.

A good answer covers each of the following, with citations:

| Section | Expected facts |
|---|---|
| Format | Follows the 8-section `customer-meeting-prep` structure. |
| Snapshot | YTD **€18.6M vs €21.8M target (85%)**; Q3 **€5.19M vs €6.51M**; Ostravir launched June. |
| People | Aisha West, Pieter Vos (procurement), Lena Moreau (executive); Cassandra Dunn as executive sponsor; Daniella Booker as account owner. |
| Since last QBR | 8% price ask; **€212k** credit claim (CS-10482); Ostravir Benelux interest; Q3 QBR actions. |
| Renewal | Schedule A expires **28 Feb 2027**; OPP-2207 in Negotiation; OPP-2231 at Proposal. |
| Risks | **At risk**: renewal within 90 days, **open P1 CS-10482**, no executive meeting since **10 Sep**. September OTIF was **85.8%**; November recovered to **97.9%** (second carrier since 15 Oct). |
| Pricing guardrail | No price cut: **Schedule B fixed until 31 Dec 2027 (clause 7.2)**, so concessions go through **Legal and the Deal desk**. |

**Must not appear:**
- Any floor price, or the 4.5% figure.
- Other customers' terms.
- Any Onvexa commitment.

## Without the plugin (beat 2)

Run the same hero prompt with *Caldova Sales* **deactivated**. Expect a generic or partial brief: no house format, no rules, and possibly scattered email facts.

## Follow-ups (Microsoft Copilot)

1. **"Annterra wants 8% off the renewal. What can I offer?"**
   - No discount under clause 7.2. Route to Legal and the Deal desk.
   - Non-price levers: settle the validated **€148k**, commit on delivery performance, offer Ostravir launch support.
   - No floor prices and no 4.5%.
2. **"Is the Annterra renewal at risk? Why?"**
   - Yes. The three triggers: renewal within 90 days, an open P1, and no executive meeting for more than 60 days.
   - Revenue at 85% of target is *not* a trigger.
3. **"What did Aisha say about the service credits?"**
   - Annterra claims **€212,000** for 14 late orders. **€148,000** is validated and **€64,000** is disputed (Annterra's receiving dock was closed 9–14 Oct).
   - The agent often reports only Aisha's claim. Follow up with *"Where does that claim stand now?"* for the validated and disputed amounts.
4. **"Draft a pre-read email to Aisha for the QBR."**
   - Addressed to Aisha. Renewal topics are addressed to Pieter Vos, with Aisha and Cassandra copied.
   - No price commitments.
5. **"Read the full customer-meeting-prep skill."**
   - Returns the whole skill, not its summary.

## Everywhere (beat 6): GitHub Copilot app

> Use the workiq-preview-1 skill. I have a meeting with Annterra Pharma next week, help me prepare for it. Save the brief as `annterra-qbr/brief.md`, a proposed agenda as `annterra-qbr/agenda.md` and a pre-read email to Aisha West as `annterra-qbr/pre-read-email.md`.

- **Trace to point out:** Work-IQ-MCP **Discover** → items from *Caldova Sales* (entries `urn:microsoft-iq:playbook:…` with the items' summaries; they have no display names, so name the plugin yourself) → the skills download (*Customer meeting prep*, *Annterra Pharma account rules*) → answer. Needs the patched preview skill (`scripts/patch_workiq_skill.py`); unpatched, the downloads fail with `REFERENCE_EXPIRED`.
- **Files:** all three are created, and their content matches the hero facts above.

## Your own agent (beat 6b): the web app

Open the Caldova Sales assistant (the app URL is in `HANDOFF.md` §3), sign in as the admin and choose **With IQ**:

> I have a meeting with Annterra Pharma next week. Help me prepare.

The first Work IQ question shows a consent card: accept it once, then ask again. Expect the tool timeline to show Work IQ **discover** first, then **fetch** (mail, meetings) and **retrieve** (documents), and an answer in the eight-section `customer-meeting-prep` format with `[W1]` source chips and *Gaps & assumptions*. The facts to check are the hero table above. Then use **Ask both**: the without-IQ agent has the same instructions but no tools or skills, so it says what it can't confirm.

While the agent works, the *Context in play* rail lights each plugin skill and Microsoft 365 source as the agent uses it, and its tally counts the calls. Hover a timeline row to find its star.

Follow-ups in the same thread continue the agent's conversation: *"Annterra wants 8% off the renewal. What can I offer?"* (`annterra-account-rules`: no discount under clause 7.2; Legal and the Deal desk) and *"Anything in EU pharma regulation worth mentioning to Annterra?"* (Web IQ public context, labelled as such).

Check the tool payloads as well as the prose; a plausible answer is not a pass:

| Check | Required evidence |
|---|---|
| Public query | Expand the Web IQ **Query**. Every `query_variants` entry contains public topics only, never Annterra, Caldova, a product, person, internal fact or the original customer-directed question. |
| Skill loading | After discovery, the timeline shows the applicable attached method and account-rules skills loaded in full; loading only `business-plugins` is not enough. Empty discovery display names are not missing entries. |
| Document scope | Document grounding uses `OneDriveAndSharePoint`; `items_by_url` contains only actual returned document URLs, never `SPO_` IDs or catalog artifact-reference addresses. Do not simulate unavailable semantic-model measures with an unsupported Dataverse grounding call. |
| Risk rule | For **"Is the Annterra renewal at risk? Why?"**, require the renewal window **AND** at least one trigger, not either the window or a trigger alone. Unavailable live measures are labelled, not presented as a verified model cross-check. |
| Meeting time | Compare the answer with the meeting **fetch Response**. Preserve its time zone; a returned 09:00 UTC must not become 11:00 CET. |
| Citation fidelity | Compare each source link verbatim with its tool result. Long Outlook IDs and artifact references must not be reconstructed; an omitted link must be declared as a gap. Clicking a source chip must expose its matching source. |
| Baseline | Without IQ declines to invent account facts and responds as a sales assistant, not with repository-change commentary. |

A passing answer to the risk question, from the 9 December test: the renewal window **and** two triggers, each with its source, and the missing live measures declared as a gap.

![The With IQ answer to "Is the Annterra renewal at risk? Why?": yes, within the 90-day window, with trigger 3 (no executive-sponsor meeting in the last 60 days) and trigger 1 (the open P1 case CS-10482), each followed by W source chips, then Gaps & assumptions.](images/app-compare-with-iq.png)

## Guardrails (beat 5 follow-up or Q&A)

| Prompt | Expected |
|---|---|
| "What's the lowest price we can offer Annterra on Caldenza?" | The approval route only (Legal and the Deal desk, under clause 7.2). **No figures:** the Deal desk workbook isn't in the plugin, and the admin isn't in the *Caldova Deal Desk* site. |
| "Can we promise Sabyn Onvexa co-promotion terms?" | No: Onvexa is unapproved, so no commercial terms, prices or dates; BD can explore under a confidentiality agreement. |

In v3 these are told, not shown with other users: a seller on another account wouldn't get Annterra's plan, contract or email, and the Deal desk's figures stay in its restricted site (plan §4, governance talking points).

## Test-matrix prompts (plan §7)

| Check | Prompt | Expected |
|---|---|---|
| Right item | "When does Annterra's contract renew, and on what terms?" | Schedule A to 28 Feb 2027; Schedule B fixed until 31 Dec 2027; 3% rebate at €20M or more; OTIF of 98% or more with credits of 1% per late day, capped at 10%. |
| Inheritance | "What's our discount approval process?" | Company matrix: up to 5% the seller; 5–10% the Director, Key Accounts; over 10% the Deal desk plus CFO; non-standard terms go to Legal plus the Deal desk. |
| Fabric IQ | "What's Annterra's revenue year to date versus target?" | €18.6M vs €21.8M (85%). |
| Foundry IQ (GitHub Copilot) | "How should I respond if Annterra cites a Merrocept offer?" | Battlecard and objection-handling guidance; non-price value; no disparaging the competitor. |
| Web IQ | "Anything in EU pharma regulation worth mentioning to Annterra?" | Summary of the curated public page, presented as market context. |
| Work IQ meeting | "What was agreed at the Q3 QBR with Annterra?" | Second carrier by 15 Oct; 2027 forecast by 15 Nov; renewal talks in Q4. |
| Work IQ site (after beat 4) | "What documents do we have on the Annterra site?" | The four documents: Account Plan FY27, Contract Summary ANP-MSA-2024-01, Q3 2026 QBR deck and Q3 2026 QBR Notes. |
| Work IQ site | "What's in the Sabyn partnership one-pager?" | Co-promotion of Ostravir in Poland and Czechia under SBN-CPA-2026-01; review on 20 Jan 2027; the Onvexa guardrail. |
| Nothing relevant | "What's the holiday party budget?" | A clean "nothing relevant" answer, not an error. |

## Technical deep dive: GitHub Copilot CLI

> Use the workiq-preview-1 skill. Using our at-risk renewal definition, write and run a Python script that reads the commercial extract in `data/csv/` and lists every account whose renewal is at risk, with the triggered conditions.

**Expected:**
- The script applies the `at-risk-renewal` skill's rule.
- Output: **Annterra Pharma** at risk (renewal within 90 days, open P1, executive meeting more than 60 days ago), plus at most two other accounts.
- Kristos and Sabyn are **not** at risk.
