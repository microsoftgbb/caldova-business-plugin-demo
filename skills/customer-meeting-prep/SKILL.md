---
name: customer-meeting-prep
description: Builds Caldova's one-page, cited customer meeting brief in the eight-section house format. Use when a seller asks to prepare for, or be briefed before, a customer or partner meeting such as a QBR, renewal meeting, account review or partnership review.
---

# Customer meeting prep

Company standard for every account; owner David Power (Sales Enablement).

## Steps

1. Identify the account, the meeting (title, date, attendees) and the as-of date (today). Find the invite in Work IQ meetings. If the account is ambiguous, ask once.
2. Apply `at-risk-renewal` and `discount-approval`. If an account-specific rules skill exists (e.g. `annterra-account-rules`), apply it; it overrides company defaults.
3. Gather each section from its sources. Account documents (account plan, contract summary, QBR deck and notes) are Work IQ files on the account's site.

| Section | Sources |
|---|---|
| 1 Account snapshot | Fabric IQ model "Caldova Commercial" (Revenue YTD, Target, % of Target, Days to Renewal); account plan |
| 2 People & relationships | Work IQ people and meetings; account plan |
| 3 Since the last meeting | Work IQ emails and meetings since the last meeting; QBR deck and notes |
| 4 Pipeline & renewal | Caldova Commercial (Weighted Pipeline); contract summary |
| 5 Risks & issues | `at-risk-renewal` result; Open P1/P2 Cases; emails |
| 6 Talking points | Foundry IQ knowledge base "caldova-sales-knowledge"; Web IQ pages for market context |
| 7 Our asks | Account plan; approver path from the rules skills |
| 8 Proposed agenda & next steps | Meeting invite; open actions |

4. Cite every fact as [n]. Mark any item dated more than 90 days before the as-of date with `[stale: YYYY-MM-DD]`.
5. Keep the brief to about one page. Run the Do-not check, then end with Gaps & assumptions.

## Missing or conflicting information

- Numbers: Caldova Commercial wins over documents and emails; note the difference.
- Other facts: use the most recent dated source; note the conflict.
- Missing or unreachable source: write "Not available" in that section and list it under Gaps & assumptions. Never estimate or invent.
- No meeting found: brief on the account and state the assumed date.

## Do not

- Include floor prices, Deal desk positions or margin data.
- Include other customers' prices, discounts or terms. Case-study outcomes only.
- Promote Onvexa, quote its price or commit to dates. It is not approved.
- Offer concessions. State the approver path instead.
- Make medical, clinical, efficacy or safety claims.

## Output template

```markdown
# <Account> – <meeting title>, <date> <time> CET
As of <YYYY-MM-DD> · Prepared for <seller>
## 1. Account snapshot
- Revenue YTD €<x>M vs pro-rata target €<y>M (<z>%) [n]
- <contract ID>: renewal <date> (<d> days) [n]
## 2. People & relationships
- <name>, <role>: <stance, last contact> [n]
## 3. Since the last meeting (<date>)
- <date>: <event> [n]
## 4. Pipeline & renewal
- <OPP-ID> <name>: <stage>, €<value>, <prob>%, close <date> [n]
## 5. Risks & issues
- At-risk renewal: YES/NO. Triggers: <list> [n]
- <issue>: owner <name>, <status> [n]
## 6. Talking points
- <point> [n]
## 7. Our asks
- <ask>. Give-get: <commitment>. Approver: <role> [n]
## 8. Proposed agenda & next steps
1. <agenda item>
- <action> – <owner> – <due date>
## Sources
[1] <type> – <locator> – <date>
## Gaps & assumptions
- <missing, stale or conflicting item>: <assumption made>
```
