---
name: discount-approval
description: Caldova's company-default FY27 discount and approval matrix. Use when a seller asks how much they can discount, who must approve a concession or non-standard term, or what they may tell a customer about price now.
---

# Discount approval (company default, FY27)

If an account-specific rules skill exists for the account (e.g., annterra-account-rules), it overrides this skill.

## Approval matrix

"Concession" means the total of discounts, rebates and free goods, measured against list price.

| Total concession | Approver |
|---|---|
| ≤ 5% | Account owner (the seller) |
| > 5% and ≤ 10% | Director, Key Accounts |
| > 10% | Deal desk (Charlotte Waltson) **and** CFO (Katri Ahokas) |
| Any **non-standard term**: price protection, SLA or service-credit changes, exclusivity, payment terms over 60 days | Legal (Commercial Contracts) **and** Deal desk |

## Steps

1. Check for an account-specific rules skill. If one exists, its rules win; use this skill only where it is silent.
2. Compute the total concession: convert every discount, rebate and free good to € at list price, add them, and divide by the list value of the deal (units the customer pays for × list price). Round to one decimal. Example: 4% discount + 2% rebate + free goods worth 1% of list = 7.0%.
3. Pick the band. Exactly 5.0% is the seller's; exactly 10.0% is the Director, Key Accounts'.
4. If the deal includes any non-standard term, add Legal (Commercial Contracts) and the Deal desk on top of the band's approver.
5. Give-get: every concession needs a customer commitment (volume, term or forecast). If there is none, say the request can't go forward until one is agreed.
6. Record the approval and give-get on the CRM opportunity before the quote goes out. Quotes are valid for 30 days from issue; state the expiry date.

## Output format

- **Total concession:** <x.x>% (discount <a>% + rebate <b>% + free goods <c>%)
- **Non-standard terms:** none | <list>
- **Approver path:** <roles, with names where known, in order>
- **Give-get:** <commitment> | missing
- **What you can say to the customer now:** <one or two sentences>
- **Quote validity:** 30 days, until <YYYY-MM-DD>

What the seller may say now:
- Within the seller's own band, with no non-standard terms: make the offer, tied to the give-get.
- Anything else: "Thank you, I'll review this internally and come back to you by <date>." No number, hint or commitment.

## Missing or conflicting information

- Missing list price, volume or concession components: ask for them. Don't estimate.
- If the "Discount and Approval Matrix FY27" document disagrees with this skill, use the higher approver path and flag the conflict.

## Do not

- Quote, estimate or hint at floor prices. Only the Deal desk holds them. If asked, give the approver path only.
- Assess concession components separately, or round down into a lower band.
- Approve or promise anything above the seller's band, or without a give-get.
- Tell customers about internal approval bands or Deal desk positions.
- Share other customers' terms.
