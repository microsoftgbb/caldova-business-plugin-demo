---
name: at-risk-renewal
description: Caldova's single definition of an at-risk renewal and the fields and measures used to evaluate it. Use whenever a brief, pipeline review, report or script must say whether a renewal is at risk and why.
---

# At-risk renewal

## Definition (company standard)

A renewal is at risk when its date is **within 90 days** *and* at least one of these is true:
1. There's an open **P1 or P2** service case.
2. YTD revenue is **below 80%** of the pro-rata target.
3. There's been **no executive-sponsor meeting in the last 60 days**.

## Steps

1. Set the as-of date: today, unless the user gives one. State it.
2. Window: days = `contracts.renewal_date` − as-of date (measure "Days to Renewal"). In window when 0 ≤ days ≤ 90. Otherwise answer At risk: NO (not in window) and stop.
3. Trigger 1: count the account's `service_cases` with `priority` P1 or P2 and `status` not Closed or Resolved ("Open P1/P2 Cases"). Triggered when ≥ 1. List the case IDs.
4. Trigger 2: from `revenue_monthly`, sum revenue and target for the as-of year (FY = calendar year), January through the latest month with actuals ("Revenue YTD", "% of Target"). Triggered when revenue < 80% of that pro-rata target.
5. Trigger 3: days since = as-of date − `accounts.last_exec_meeting_date` ("Days Since Exec Meeting"). Triggered when > 60 or empty.
6. At risk = in window AND (T1 OR T2 OR T3). Cross-check against the "At-Risk Renewal" measure in the "Caldova Commercial" semantic model.

## Logic (implement exactly)

```text
as_of = today or the user's date
for each contract c:
    days = c.renewal_date - as_of
    if days < 0 or days > 90: skip
    t1 = count(service_cases where account_id = c.account_id
               and priority in (P1, P2)
               and status not in (Closed, Resolved)) >= 1
    m  = months of year(as_of), January .. latest month with actuals
    t2 = sum(revenue_monthly.revenue, m) < 0.80 * sum(revenue_monthly.target, m)
    last = accounts.last_exec_meeting_date
    t3 = last is null or (as_of - last) > 60
    at_risk = t1 or t2 or t3
```

## Output format

- **At risk:** YES | NO (as of <YYYY-MM-DD>)
- **Renewal:** <contract>, <date>, <days> days, in window: yes | no
- **Conditions:** T1 <case IDs> · T2 <x.x>% of pro-rata target · T3 last exec meeting <date> (<n> days); mark each triggered or not triggered
- **Suggested mitigations**, one per triggered condition:
  - T1: agree a resolution plan and date with the case owner; settle validated amounts; share recovery data.
  - T2: review the forecast with the customer and agree recovery actions.
  - T3: book an executive-sponsor meeting before the renewal date.
- **Sources:** measures, tables and documents used

## Missing or conflicting information

- Table or measure unavailable: mark that trigger "not evaluable". If no other trigger fires, answer At risk: UNKNOWN and list what's missing.
- Measure and calculation disagree: report both, with inputs.
- The Work IQ calendar shows a newer executive meeting than `last_exec_meeting_date`: use the newer date and note it.
- Renewal date already passed: report "renewal date passed; check contract status".
- Asked about a period (e.g. next quarter): still measure the window from the as-of date and list later renewals as "not yet in window".

## Do not

- Change the thresholds (90 days, P1/P2, 80%, 60 days) or add triggers.
- Flag a renewal outside the 90-day window as at risk.
- Compare YTD revenue with the full-year target.
