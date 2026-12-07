#!/usr/bin/env python3
"""Recompute the CANON.md anchors from data/csv/*.csv and evaluate the at-risk rule.

Exits with status 1 if any assertion fails. Standard library only.

Run:  .venv/bin/python data/check_anchors.py
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

CSV_DIR = Path(__file__).resolve().parent / "csv"
CUTOFF = date(2026, 11, 30)
CHECK_DAYS = [date(2026, 12, 4), date(2026, 12, 11), date(2026, 12, 18)]
SWEEP = [date(2026, 12, 1) + timedelta(days=i) for i in range(18)]   # 1-18 Dec 2026
ANNTERRA, KRISTOS, SABYN = "A-1001", "A-1002", "A-1003"
CAL, OST, ONV = "P-CAL", "P-OST", "P-ONV"

failures: list[str] = []
passed = 0


def check(condition: bool, label: str) -> None:
    global passed
    if condition:
        passed += 1
    else:
        failures.append(label)
        print(f"  FAIL  {label}")


def eq(actual, expected, label: str) -> None:
    check(actual == expected, f"{label}: expected {expected!r}, got {actual!r}")


def load(name: str) -> list[dict]:
    with (CSV_DIR / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def d(value: str) -> date | None:
    return date.fromisoformat(value) if value else None


def m_eur(millions: float) -> int:
    return int(round(millions * 1_000_000))


def pct1(numerator: float, denominator: float) -> float:
    """Percentage rounded half-up to one decimal."""
    return int(numerator * 1000 / denominator + 0.5) / 10


accounts = {r["account_id"]: r for r in load("accounts")}
products = {r["product_id"]: r for r in load("products")}
opportunities = load("opportunities")
revenue = load("revenue_monthly")
contracts = load("contracts")
cases = load("service_cases")
delivery = load("delivery_performance")
tables = {"accounts": list(accounts.values()), "products": list(products.values()), "opportunities": opportunities,
          "revenue_monthly": revenue, "contracts": contracts, "service_cases": cases,
          "delivery_performance": delivery}


def rev(account: str, product: str | None = None, months: set[str] | None = None, field: str = "revenue_eur") -> int:
    return sum(int(r[field]) for r in revenue if r["account_id"] == account
               and (product is None or r["product_id"] == product) and (months is None or r["month"] in months))


def months_of(year: int, first: int, last: int) -> set[str]:
    return {date(year, m, 1).isoformat() for m in range(first, last + 1)}


YTD26, Q3_26, FY25 = months_of(2026, 1, 11), months_of(2026, 7, 9), months_of(2025, 1, 12)


# ======================================================================================
print("Structure and hygiene")
expected_months = [date(2024, 12, 1).isoformat()] + sorted(months_of(2025, 1, 12)) + sorted(months_of(2026, 1, 11))
eq(sorted({r["month"] for r in revenue}), expected_months, "revenue_monthly months Dec 2024-Nov 2026")
eq(len(expected_months), 24, "revenue_monthly month count")
check(all(int(r["year"]) == d(r["month"]).year for r in revenue), "revenue_monthly year matches month")
eq(len(accounts), 25, "account count")
for name, rows in tables.items():
    check(all('"' not in v for row in rows for v in row.values()), f"{name}: no double quotes in values")
for key, rows in (("opportunity_id", opportunities), ("contract_id", contracts), ("case_id", cases)):
    eq(len({r[key] for r in rows}), len(rows), f"{key} is unique")
eq(len({(r["month"], r["account_id"], r["product_id"]) for r in revenue}), len(revenue), "revenue grain is unique")
eq(len({(r["month"], r["account_id"]) for r in delivery}), len(delivery), "delivery grain is unique")
for name, rows in tables.items():
    if name != "accounts" and "account_id" in rows[0]:
        check(all(r["account_id"] in accounts for r in rows), f"{name}: account_id references accounts")
    if name != "products" and "product_id" in rows[0]:
        check(all(r["product_id"] in products for r in rows), f"{name}: product_id references products")
canon_names = {"Annterra Pharma", "Kristos Pharma", "Sabyn", "Lamna Healthcare", "Northwind Health",
               "Fabrikam Specialty Pharmacy", "Contoso Hospital Group", "Tailspin Clinics", "Litware Medical Supply",
               "Proseware Pharmacy", "Wide World Health Supply", "Adventure Works Hospitals", "Relecloud Health",
               "Trey Research Hospitals", "Wingtip Pharmacy", "Coho Health", "VanArsdel Medical", "A. Datum Health",
               "Humongous Health", "Lucerne Clinics", "Woodgrove Health Partners", "Alpine Pharma Distribution",
               "Margie's Pharmacy", "Fourth Street Clinics", "Blue Lake Hospitals"}
eq({a["account_name"] for a in accounts.values()}, canon_names, "account names match CANON")
check({a["owner"] for a in accounts.values()} <= {"Daniella Booker", "Ray Tanaka", "Kian Lambert"},
      "account owners are CANON sellers")
check({o["owner"] for o in opportunities} <= {"Daniella Booker", "Ray Tanaka", "Kian Lambert"},
      "opportunity owners are CANON sellers")
check({a["tier"] for a in accounts.values()} <= {"Strategic", "Growth", "Partner"},
      "tiers are those of the Caldova Selling Method")
expected_sponsor = {"Strategic": lambda a: "Cassandra Dunn", "Growth": lambda a: "", "Partner": lambda a: a["owner"]}
check(all(a["exec_sponsor"] == expected_sponsor[a["tier"]](a) for a in accounts.values()),
      "executive sponsor follows the tier (Strategic: VP; Growth: none named; Partner: agreement owner)")
check(all(d(a["last_exec_meeting_date"]) <= CUTOFF for a in accounts.values()), "exec meetings on/before cut-off")
check(all(d(c["opened_date"]) <= CUTOFF and (not c["closed_date"] or d(c["closed_date"]) <= CUTOFF) for c in cases),
      "case dates on/before cut-off")
check(all((c["status"] == "Open") == (c["closed_date"] == "") for c in cases), "only open cases lack a closed date")
check({c["status"] for c in cases} <= {"Open", "Closed"}, "case status is Open or Closed")
for o in opportunities:
    closed = o["stage"] in ("Closed Won", "Closed Lost")
    check((d(o["close_date"]) <= CUTOFF) == closed, f"{o['opportunity_id']}: close date vs stage")
for r in delivery:
    eq(float(r["otif_pct"]), pct1(int(r["on_time_in_full"]), int(r["orders"])),
       f"delivery {r['month']} {r['account_id']}: otif_pct consistent with orders")

print("Products")
eq((products[CAL]["product_name"], products[CAL]["list_price_eur"]), ("Caldenza", "4800"), "Caldenza list price")
eq((products[OST]["product_name"], products[OST]["list_price_eur"], products[OST]["launch_date"]),
   ("Ostravir", "1150", "2026-06-01"), "Ostravir list price and launch")
eq((products[ONV]["product_name"], products[ONV]["status"], products[ONV]["list_price_eur"],
    products[ONV]["launch_date"]), ("Onvexa", "In registration", "", ""), "Onvexa has no price or launch date")
check(not any(r["product_id"] == ONV for r in revenue), "no Onvexa revenue")
check(not any(o["product_id"] == ONV and o["annual_value_eur"] not in ("", "0") for o in opportunities),
      "no Onvexa opportunity with a value")
check(all(r["month"] >= "2026-06-01" for r in revenue if r["product_id"] == OST), "Ostravir revenue only from Jun 2026")
fy26_total = sum(int(r["revenue_eur"]) for r in revenue if r["month"] in YTD26)
fy26_cal = sum(int(r["revenue_eur"]) for r in revenue if r["month"] in YTD26 and r["product_id"] == CAL)
share = fy26_cal / fy26_total
check(0.77 <= share <= 0.79, f"Caldenza share of FY26 revenue ~78% (got {share:.1%})")

# ======================================================================================
print("Annterra Pharma (A-1001)")
a = accounts[ANNTERRA]
eq((a["account_name"], a["tier"], a["owner"], a["exec_sponsor"], a["last_exec_meeting_date"], a["fy26_target_eur"]),
   ("Annterra Pharma", "Strategic", "Daniella Booker", "Cassandra Dunn", "2026-09-10", str(m_eur(24.0))),
   "Annterra account row")
cal_2026 = [1.66, 1.61, 1.70, 1.58, 1.64, 1.55, 1.62, 1.58, 1.21, 1.32, 1.43]
ost_2026 = {6: 0.12, 7: 0.21, 8: 0.27, 9: 0.30, 10: 0.36, 11: 0.44}
ost_tgt_2026 = {6: 0.40, 7: 0.40, 8: 0.42, 9: 0.44, 10: 0.44, 11: 0.45}
for mo in range(1, 12):
    key = {date(2026, mo, 1).isoformat()}
    eq(rev(ANNTERRA, CAL, key), m_eur(cal_2026[mo - 1]), f"Annterra Caldenza actual 2026-{mo:02d}")
    eq(rev(ANNTERRA, CAL, key, "target_eur"), m_eur(1.75), f"Annterra Caldenza target 2026-{mo:02d}")
    eq(rev(ANNTERRA, OST, key), m_eur(ost_2026.get(mo, 0)), f"Annterra Ostravir actual 2026-{mo:02d}")
    eq(rev(ANNTERRA, OST, key, "target_eur"), m_eur(ost_tgt_2026.get(mo, 0)), f"Annterra Ostravir target 2026-{mo:02d}")
ytd, ytd_target = rev(ANNTERRA, months=YTD26), rev(ANNTERRA, months=YTD26, field="target_eur")
eq(ytd, m_eur(18.60), "Annterra YTD revenue Jan-Nov 2026")
eq(rev(ANNTERRA, CAL, YTD26), m_eur(16.90), "Annterra YTD Caldenza")
eq(rev(ANNTERRA, OST, YTD26), m_eur(1.70), "Annterra YTD Ostravir")
eq(ytd_target, m_eur(21.80), "Annterra pro-rata YTD target Jan-Nov 2026")
eq(pct1(ytd, ytd_target), 85.3, "Annterra YTD % of target")
eq(rev(ANNTERRA, months=Q3_26), m_eur(5.19), "Annterra Q3 2026 revenue")
eq(rev(ANNTERRA, months=Q3_26, field="target_eur"), m_eur(6.51), "Annterra Q3 2026 target")
eq(round(rev(ANNTERRA, months=Q3_26) / rev(ANNTERRA, months=Q3_26, field="target_eur") * 100), 80,
   "Annterra Q3 % of target (~80%)")
eq(rev(ANNTERRA, CAL, FY25), m_eur(21.30), "Annterra FY25 Caldenza revenue")
eq(rev(ANNTERRA, months=FY25), m_eur(21.30), "Annterra FY25 revenue is Caldenza only")

otif = {r["month"]: r for r in delivery if r["account_id"] == ANNTERRA}
canon_otif = {1: 99.1, 2: 98.7, 3: 99.0, 4: 98.4, 5: 98.9, 6: 98.2, 7: 98.9, 8: 97.6, 9: 85.8, 10: 93.5, 11: 97.9}
for mo, value in canon_otif.items():
    eq(float(otif[date(2026, mo, 1).isoformat()]["otif_pct"]), value, f"Annterra OTIF 2026-{mo:02d}")
q3 = [otif[k] for k in sorted(Q3_26)]
eq(int(sum(float(r["otif_pct"]) for r in q3) / 3 * 10 + 0.5) / 10, 94.1, "Annterra Q3 OTIF (average of months)")
eq(pct1(sum(int(r["on_time_in_full"]) for r in q3), sum(int(r["orders"]) for r in q3)), 94.1,
   "Annterra Q3 OTIF (order-weighted)")
check(all(float(r["otif_pct"]) >= 98.0 for k, r in otif.items() if k < "2026-01-01"),
      "Annterra OTIF met the 98% SLA before 2026")

contract = [c for c in contracts if c["account_id"] == ANNTERRA]
eq(len(contract), 1, "Annterra has one contract")
c = contract[0]
eq((c["contract_id"], c["contract_type"], c["start_date"], c["renewal_date"], c["price_protected_until"],
    c["rebate_pct"], c["rebate_threshold_eur"], c["sla_otif_pct"]),
   ("ANP-MSA-2024-01", "Master Supply Agreement", "2024-03-01", "2027-02-28", "2027-12-31", "3.0",
    str(m_eur(20.0)), "98.0"), "Annterra contract ANP-MSA-2024-01")

cs = {x["case_id"]: x for x in cases}
eq(cs.get("CS-10482", {}).get("account_id"), ANNTERRA, "CS-10482 belongs to Annterra")
x = cs["CS-10482"]
eq((x["priority"], x["status"], x["opened_date"], x["closed_date"], x["owner"], x["amount_claimed_eur"], x["subject"]),
   ("P1", "Open", "2026-11-18", "", "Daisy Phillips", "212000",
    "Late Caldenza deliveries Sept–Oct and service credit claim"), "CS-10482 details")
eq([x["case_id"] for x in cases if x["account_id"] == ANNTERRA and x["status"] == "Open"], ["CS-10482"],
   "CS-10482 is Annterra's only open case")

opp = {o["opportunity_id"]: o for o in opportunities}
eq({k: opp["OPP-2207"][k] for k in ("account_id", "opportunity_name", "product_id", "stage", "annual_value_eur",
                                       "probability", "close_date", "next_step", "owner")},
   {"account_id": ANNTERRA, "opportunity_name": "Annterra – MSA volume renewal 2027–2029", "product_id": CAL,
    "stage": "Negotiation", "annual_value_eur": str(m_eur(24.0)), "probability": "0.60", "close_date": "2027-02-28",
    "next_step": "Agree renewal terms at Q4 QBR; Legal to draft Schedule A amendment", "owner": "Daniella Booker"},
   "OPP-2207")
eq({k: opp["OPP-2231"][k] for k in ("account_id", "opportunity_name", "product_id", "stage", "annual_value_eur",
                                       "probability", "close_date", "next_step")},
   {"account_id": ANNTERRA, "opportunity_name": "Annterra – Ostravir hospital-channel expansion (Benelux)",
    "product_id": OST, "stage": "Proposal", "annual_value_eur": str(m_eur(3.2)), "probability": "0.40",
    "close_date": "2027-03-31", "next_step": ""}, "OPP-2231")
eq(sorted(o["opportunity_id"] for o in opportunities if o["account_id"] == ANNTERRA), ["OPP-2207", "OPP-2231"],
   "Annterra pipeline is OPP-2207 and OPP-2231")

# ======================================================================================
print("Kristos Pharma (A-1002)")
a = accounts[KRISTOS]
eq((a["tier"], a["owner"], a["fy26_target_eur"]), ("Growth", "Kian Lambert", str(m_eur(9.0))), "Kristos account row")
check((CUTOFF - d(a["last_exec_meeting_date"])).days <= 45, "Kristos exec meeting within 45 days of 30 Nov 2026")
eq(rev(KRISTOS, months=YTD26), m_eur(8.70), "Kristos YTD revenue")
eq(rev(KRISTOS, CAL, YTD26), m_eur(8.20), "Kristos YTD Caldenza")
eq(rev(KRISTOS, OST, YTD26), m_eur(0.50), "Kristos YTD Ostravir")
eq(rev(KRISTOS, months=YTD26, field="target_eur"), m_eur(8.20), "Kristos YTD target")
eq(round(rev(KRISTOS, months=YTD26) / rev(KRISTOS, months=YTD26, field="target_eur") * 100), 106, "Kristos 106%")
for mo in range(1, 12):
    eq(rev(KRISTOS, CAL, {date(2026, mo, 1).isoformat()}, "target_eur"), m_eur(0.70), f"Kristos Caldenza target {mo}")
for mo, t in {6: 0.06, 7: 0.07, 8: 0.08, 9: 0.09, 10: 0.10, 11: 0.10}.items():
    eq(rev(KRISTOS, OST, {date(2026, mo, 1).isoformat()}, "target_eur"), m_eur(t), f"Kristos Ostravir target {mo}")
k_otif = [float(r["otif_pct"]) for r in delivery if r["account_id"] == KRISTOS]
check(bool(k_otif) and all(98.5 <= v <= 99.3 for v in k_otif), "Kristos OTIF steady at 98.5-99.3%")
k_cases = [x for x in cases if x["account_id"] == KRISTOS]
eq([(x["priority"], x["status"]) for x in k_cases], [("P3", "Closed")], "Kristos has one closed P3 case")
eq({k: opp["OPP-2219"][k] for k in ("account_id", "opportunity_name", "product_id", "stage", "annual_value_eur",
                                       "probability", "close_date")},
   {"account_id": KRISTOS, "opportunity_name": "Kristos – Caldenza regional hospital tender (Lombardy)",
    "product_id": CAL, "stage": "Qualification", "annual_value_eur": str(m_eur(2.1)), "probability": "0.25",
    "close_date": "2027-04-30"}, "OPP-2219")
k_contract = [c for c in contracts if c["account_id"] == KRISTOS]
eq([(c["contract_id"], c["start_date"], c["renewal_date"], c["price_protected_until"], c["rebate_pct"],
     c["rebate_threshold_eur"]) for c in k_contract],
   [("KRS-DA-2025-03", "2025-07-01", "2027-06-30", "", "2.0", str(m_eur(8.0)))], "Kristos contract")

# ======================================================================================
print("Sabyn (A-1003)")
a = accounts[SABYN]
eq((a["tier"], a["owner"], a["fy26_target_eur"]), ("Partner", "Kian Lambert", str(m_eur(1.48))), "Sabyn account row")
check((CUTOFF - d(a["last_exec_meeting_date"])).days <= 45, "Sabyn exec meeting within 45 days of 30 Nov 2026")
for mo, (act, plan) in {6: (0.10, 0.12), 7: (0.15, 0.16), 8: (0.18, 0.20), 9: (0.20, 0.22), 10: (0.22, 0.24),
                        11: (0.25, 0.26)}.items():
    key = {date(2026, mo, 1).isoformat()}
    eq((rev(SABYN, OST, key), rev(SABYN, OST, key, "target_eur")), (m_eur(act), m_eur(plan)), f"Sabyn Ostravir {mo}")
eq((rev(SABYN, OST), rev(SABYN, OST, field="target_eur")), (m_eur(1.10), m_eur(1.20)), "Sabyn Jun-Nov vs plan")
eq(rev(SABYN, CAL), 0, "Sabyn has no Caldenza revenue")
eq([(c["contract_id"], c["start_date"], c["renewal_date"]) for c in contracts if c["account_id"] == SABYN],
   [("SBN-CPA-2026-01", "2026-06-01", "2028-05-31")], "Sabyn agreement")
eq([o["opportunity_id"] for o in opportunities if o["account_id"] == SABYN], [], "Sabyn has no opportunities")

# ======================================================================================
print("At-risk renewal rule (CANON section 3)")
renewals: dict[str, list[date]] = defaultdict(list)
for c in contracts:
    renewals[c["account_id"]].append(d(c["renewal_date"]))


def evaluate(account: str, today: date, prorata: str = "monthly",
             strict: bool = True) -> tuple[bool, int | None, list[str]]:
    """At risk = renewal within 90 days AND (open P1/P2 OR YTD < 80% of pro-rata target OR no exec meeting in 60 days).

    prorata: "monthly" sums the monthly targets of the completed months this year (the canonical reading);
    "days" and "cutoff" pro-rate the FY26 target by elapsed days (robustness checks only).
    strict=False uses the inclusive/exclusive boundary variants (< 90 days, >= 60 days).
    """
    upcoming = [r for r in renewals[account] if r >= today]
    days_to_renewal = (min(upcoming) - today).days if upcoming else None
    due = days_to_renewal is not None and (days_to_renewal <= 90 if strict else days_to_renewal < 90)
    triggers = []
    open_p1p2 = [f"{x['priority']} {x['case_id']}" for x in cases
                 if x["account_id"] == account and x["status"] == "Open" and x["priority"] in ("P1", "P2")]
    if open_p1p2:
        triggers.append("open " + ", ".join(open_p1p2))
    ytd_months = {k for k in {r["month"] for r in revenue} if d(k).year == today.year and d(k) < today.replace(day=1)}
    actual = rev(account, months=ytd_months)
    if prorata == "monthly":
        target = rev(account, months=ytd_months, field="target_eur")
    else:
        day_of_year = (today if prorata == "days" else CUTOFF).timetuple().tm_yday
        target = int(accounts[account]["fy26_target_eur"]) * day_of_year / 365
    if target and actual / target < 0.80:
        triggers.append(f"YTD revenue at {actual / target:.0%} of pro-rata target")
    last = d(accounts[account]["last_exec_meeting_date"])
    gap = (today - last).days if last else None
    if gap is None or (gap > 60 if strict else gap >= 60):
        triggers.append(f"no executive meeting for {gap} days")
    return due and bool(triggers), days_to_renewal, triggers


for today in CHECK_DAYS:
    print(f"  today = {today}")
    flagged = []
    for acc_id, acc in accounts.items():
        at_risk, days, triggers = evaluate(acc_id, today)
        if at_risk or acc_id in (ANNTERRA, KRISTOS, SABYN):
            print(f"    {acc['account_name']:<26} renewal in {days} d  {'AT RISK' if at_risk else 'not at risk':<11} "
                  f"{'; '.join(triggers) if at_risk else ''}")
        if at_risk:
            flagged.append(acc_id)
    print(f"    -> {len(flagged)} at-risk renewal(s)")

stable: set[frozenset] = set()
for variant in (("monthly", True), ("days", True), ("cutoff", True), ("monthly", False), ("days", False)):
    for today in SWEEP:
        label = f"{today} ({variant[0]}, {'strict' if variant[1] else 'loose'} bounds)"
        at_risk, days, triggers = evaluate(ANNTERRA, today, *variant)
        check(at_risk, f"Annterra at risk on {label}")
        check(days is not None and days <= 90, f"Annterra renewal within 90 days on {label}")
        check(any(t.startswith("open P1 CS-10482") for t in triggers), f"Annterra open P1 trigger on {label}")
        check(any(t.startswith("no executive meeting") for t in triggers), f"Annterra exec-gap trigger on {label}")
        if variant[0] == "monthly":
            check(not any(t.startswith("YTD revenue") for t in triggers), f"Annterra revenue is not a trigger, {label}")
        check(not evaluate(KRISTOS, today, *variant)[0], f"Kristos not at risk on {label}")
        check(not evaluate(SABYN, today, *variant)[0], f"Sabyn not at risk on {label}")
        others = frozenset(a for a in accounts
                           if a not in (ANNTERRA, KRISTOS, SABYN) and evaluate(a, today, *variant)[0])
        check(len(others) <= 2, f"at most two other accounts at risk on {label} (got {sorted(others)})")
        stable.add(others)
check(len(stable) == 1, "the set of other at-risk accounts is the same for every day and variant")
print(f"  other at-risk accounts: {', '.join(accounts[a]['account_name'] for a in sorted(next(iter(stable))))}")

# ======================================================================================
print(f"\n{passed} checks passed, {len(failures)} failed")
sys.exit(1 if failures else 0)
