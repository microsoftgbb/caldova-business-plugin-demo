#!/usr/bin/env python3
"""Generate the synthetic Caldova commercial extract for the Fabric IQ demo.

Writes seven UTF-8 CSV files (comma-separated, header row) to data/csv/:
accounts, products, opportunities, revenue_monthly, contracts, service_cases and
delivery_performance.

- Standard library only, with a fixed random seed: every run produces identical files.
- Annterra Pharma (A-1001), Kristos Pharma (A-1002) and Sabyn (A-1003) are anchored
  exactly to CANON.md section 4. The other 22 accounts are plausible filler.
- revenue_monthly covers Dec 2024 to Nov 2026; the data cut-off is 30 Nov 2026.
- Amounts are whole euros. Caldenza is calibrated to ~78% of FY26 (Jan-Nov) revenue.

Run:  .venv/bin/python data/generate.py && .venv/bin/python data/check_anchors.py
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261130
OUT_DIR = Path(__file__).resolve().parent / "csv"
DATA_CUTOFF = date(2026, 11, 30)
CALDENZA_SHARE_FY26 = 0.78

rng = random.Random(SEED)

CAL, OST, ONV = "P-CAL", "P-OST", "P-ONV"
CASSANDRA, DANIELLA, RAY, KIAN = "Cassandra Dunn", "Daniella Booker", "Ray Tanaka", "Kian Lambert"
DAISY, KARIN, CHARLOTTE = "Daisy Phillips", "Karin Blair", "Charlotte Waltson"


def month(y: int, m: int) -> date:
    return date(y, m, 1)


MONTHS = [month(2024, 12)] + [month(2025, m) for m in range(1, 13)] + [month(2026, m) for m in range(1, 12)]


def eur(millions: float) -> int:
    """CANON figures are in EUR M; the data is in whole euros."""
    return int(round(millions * 1_000_000))


def round_to(x: float, step: int) -> int:
    return int(round(x / step)) * step


def d(iso: str) -> date:
    return date.fromisoformat(iso)


def add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:  # 29 Feb
        return day.replace(year=day.year + years, day=28)


def fit_total(values: list[float], total: int) -> list[int]:
    """Scale values to whole euros that sum exactly to total."""
    scale = total / sum(values)
    out = [int(round(v * scale)) for v in values]
    out[-1] += total - sum(out)
    return out


def jitter_exact(base_millions: list[float], total: int, spread: int) -> list[int]:
    """Granular whole-euro values around a monthly pattern, summing exactly to total."""
    out = [eur(v) + rng.randint(-spread, spread) for v in base_millions]
    out[-1] += total - sum(out)
    return out


# --------------------------------------------------------------------------------------
# Products (CANON section 1). Onvexa is not approved: no launch date, no price.
# Caldenza is "marketed since 2019"; the canon gives only the year, so 2019-01-01 is used.
# --------------------------------------------------------------------------------------
PRODUCTS = [
    {"product_id": CAL, "product_name": "Caldenza", "therapy_area": "Immunology", "status": "Marketed",
     "launch_date": "2019-01-01", "pack": "10-pack (refrigerated, 2–8 °C)", "list_price_eur": 4800},
    {"product_id": OST, "product_name": "Ostravir", "therapy_area": "Antiviral", "status": "Marketed",
     "launch_date": "2026-06-01", "pack": "28-tablet pack", "list_price_eur": 1150},
    {"product_id": ONV, "product_name": "Onvexa", "therapy_area": "Oncology", "status": "In registration",
     "launch_date": "", "pack": "", "list_price_eur": ""},
]

# --------------------------------------------------------------------------------------
# Anchored accounts (CANON section 4). Figures in EUR M.
# --------------------------------------------------------------------------------------
ANNTERRA_DEC24 = (1.72, 1.70)                                  # (actual, target)
ANNTERRA_CAL_2025 = [1.71, 1.69, 1.80, 1.74, 1.79, 1.82, 1.73, 1.70, 1.84, 1.81, 1.86, 1.81]  # FY25 = 21.30
ANNTERRA_CAL_TARGET_2025 = 1.75
ANNTERRA_CAL_2026 = [1.66, 1.61, 1.70, 1.58, 1.64, 1.55, 1.62, 1.58, 1.21, 1.32, 1.43]
ANNTERRA_CAL_TARGET_2026 = 1.75
ANNTERRA_OST_2026 = {6: 0.12, 7: 0.21, 8: 0.27, 9: 0.30, 10: 0.36, 11: 0.44}
ANNTERRA_OST_TARGET_2026 = {6: 0.40, 7: 0.40, 8: 0.42, 9: 0.44, 10: 0.44, 11: 0.45, 12: 0.45}
# Monthly (orders, orders not on time in full). OTIF % = CANON value; Q3 order-weighted = 94.1%.
ANNTERRA_ORDERS_2026 = {1: (107, 1), 2: (79, 1), 3: (104, 1), 4: (122, 2), 5: (94, 1), 6: (113, 2),
                        7: (92, 1), 8: (125, 3), 9: (106, 15), 10: (123, 8), 11: (144, 3)}
ANNTERRA_OTIF_2026 = {1: 99.1, 2: 98.7, 3: 99.0, 4: 98.4, 5: 98.9, 6: 98.2,
                      7: 98.9, 8: 97.6, 9: 85.8, 10: 93.5, 11: 97.9}

# Kristos: distribution agreement from 1 Jul 2025. Monthly split is not in the canon;
# the Jan-Nov 2026 totals are (Caldenza 8.20, Ostravir 0.50 = 8.70 vs 8.20 target).
KRISTOS_CAL_2025 = {7: 0.52, 8: 0.58, 9: 0.63, 10: 0.66, 11: 0.68, 12: 0.69}
KRISTOS_CAL_TARGET_2025 = 0.60
KRISTOS_CAL_2026 = [0.72, 0.71, 0.76, 0.73, 0.75, 0.74, 0.76, 0.70, 0.77, 0.78, 0.78]
KRISTOS_CAL_TARGET_2026 = 0.70
KRISTOS_OST_2026 = {6: 0.04, 7: 0.07, 8: 0.08, 9: 0.09, 10: 0.10, 11: 0.12}
KRISTOS_OST_TARGET_2026 = {6: 0.06, 7: 0.07, 8: 0.08, 9: 0.09, 10: 0.10, 11: 0.10, 12: 0.10}

# Sabyn: Ostravir co-promotion (Poland, Czechia) from 1 Jun 2026.
SABYN_OST_2026 = {6: 0.10, 7: 0.15, 8: 0.18, 9: 0.20, 10: 0.22, 11: 0.25}
SABYN_OST_PLAN_2026 = {6: 0.12, 7: 0.16, 8: 0.20, 9: 0.22, 10: 0.24, 11: 0.26, 12: 0.28}

ANCHORED_ACCOUNTS = [
    {"account_id": "A-1001", "account_name": "Annterra Pharma", "segment": "Distributor", "tier": "Strategic",
     "country": "Netherlands", "region": "Benelux & Nordics", "owner": DANIELLA, "exec_sponsor": CASSANDRA,
     "last_exec_meeting_date": "2026-09-10", "fy26_target_eur": eur(24.0)},
    {"account_id": "A-1002", "account_name": "Kristos Pharma", "segment": "Distributor", "tier": "Growth",
     "country": "Spain", "region": "Southern Europe", "owner": KIAN, "exec_sponsor": "",
     "last_exec_meeting_date": "2026-11-05", "fy26_target_eur": eur(9.0)},
    {"account_id": "A-1003", "account_name": "Sabyn", "segment": "Co-promotion partner", "tier": "Partner",
     "country": "Poland", "region": "Central & Eastern Europe", "owner": KIAN, "exec_sponsor": KIAN,
     "last_exec_meeting_date": "2026-11-12", "fy26_target_eur": eur(sum(SABYN_OST_PLAN_2026.values()))},
]

ANCHORED_CONTRACTS = [
    {"contract_id": "ANP-MSA-2024-01", "account_id": "A-1001", "contract_type": "Master Supply Agreement",
     "start_date": "2024-03-01", "renewal_date": "2027-02-28", "annual_value_eur": eur(21.0),
     "price_protected_until": "2027-12-31", "rebate_pct": "3.0", "rebate_threshold_eur": eur(20.0),
     "sla_otif_pct": "98.0"},
    {"contract_id": "KRS-DA-2025-03", "account_id": "A-1002", "contract_type": "Distribution Agreement",
     "start_date": "2025-07-01", "renewal_date": "2027-06-30", "annual_value_eur": eur(9.0),
     "price_protected_until": "", "rebate_pct": "2.0", "rebate_threshold_eur": eur(8.0), "sla_otif_pct": "97.0"},
    {"contract_id": "SBN-CPA-2026-01", "account_id": "A-1003", "contract_type": "Co-promotion Agreement",
     "start_date": "2026-06-01", "renewal_date": "2028-05-31", "annual_value_eur": eur(0.28 * 12),
     "price_protected_until": "", "rebate_pct": "", "rebate_threshold_eur": "", "sla_otif_pct": ""},
]

# --------------------------------------------------------------------------------------
# Other accounts (data realism only). cal = 2026 Caldenza monthly target (EUR k, 0 = none),
# att = Jan-Nov 2026 attainment, g25 = 2025 run-rate vs the 2026 target. Ostravir: w = relative
# size (scaled so Caldenza is ~78% of FY26 revenue), start = first month in 2026, oatt = attainment.
# Renewal and executive-meeting dates keep the at-risk result stable for any "today" from
# 30 Nov 2026 to 24 Jan 2027: Annterra, Trey Research and Blue Lake (see check_anchors.py).
# --------------------------------------------------------------------------------------
OTHERS = [
    dict(id="A-1004", name="Lamna Healthcare", short="Lamna", code="LMN", segment="Distributor", tier="Growth",
         country="Germany", region="DACH", owner=DANIELLA, exec_meeting="2026-11-17", renewal="2027-09-30",
         cal=480, att=1.04, g25=0.93, w=0.50, start=7, oatt=1.03, otif=0.997, rebate=1.5, sla=98.0, term=3),
    dict(id="A-1005", name="Northwind Health", short="Northwind", code="NWH", segment="Distributor", tier="Growth",
         country="United Kingdom", region="UK & Ireland", owner=DANIELLA, exec_meeting="2026-10-29",
         renewal="2027-06-30", cal=360, att=0.97, g25=0.95, w=1.40, start=6, oatt=1.09, otif=0.988, rebate=1.0, term=3),
    dict(id="A-1006", name="Fabrikam Specialty Pharmacy", short="Fabrikam", code="FSP", segment="Specialty pharmacy",
         tier="Growth", country="United Kingdom", region="UK & Ireland", owner=RAY, exec_meeting="2026-11-23",
         renewal="2027-01-15", cal=280, att=1.01, g25=0.96, w=1.00, start=6, oatt=1.02, otif=0.986, rebate=1.5, term=2),
    dict(id="A-1007", name="Contoso Hospital Group", short="Contoso", code="CHG", segment="Hospital group",
         tier="Strategic", country="France", region="France", owner=DANIELLA, exec_meeting="2026-09-22",
         renewal="2027-11-30", cal=820, att=0.94, g25=0.98, w=0.70, start=7, oatt=0.92, otif=0.985, rebate=2.0,
         sla=98.0, term=3, protected=True),
    dict(id="A-1008", name="Tailspin Clinics", short="Tailspin", code="TSC", segment="Clinic group", tier="Growth",
         country="Germany", region="DACH", owner=KIAN, exec_meeting="2026-10-07", renewal="2028-05-31",
         cal=0, w=1.00, start=6, oatt=1.05, otif=0.990, rebate=None, term=2),
    dict(id="A-1009", name="Litware Medical Supply", short="Litware", code="LMS", segment="Distributor", tier="Growth",
         country="United Kingdom", region="UK & Ireland", owner=RAY, exec_meeting="2026-11-19", renewal="2026-12-31",
         cal=240, att=0.99, g25=0.97, w=0.80, start=6, oatt=1.00, otif=0.984, rebate=2.0, term=2),
    dict(id="A-1010", name="Proseware Pharmacy", short="Proseware", code="PRW", segment="Specialty pharmacy",
         tier="Growth", country="France", region="France", owner=RAY, exec_meeting="2026-07-14", renewal="2027-08-31",
         cal=130, att=1.03, g25=0.94, w=0.90, start=6, oatt=1.06, otif=0.987, rebate=1.0, term=2),
    dict(id="A-1011", name="Wide World Health Supply", short="Wide World", code="WWH", segment="Distributor",
         tier="Strategic", country="Germany", region="DACH", owner=DANIELLA, exec_meeting="2026-11-24",
         renewal="2027-12-31", cal=1050, att=1.02, g25=0.96, w=1.60, start=6, oatt=1.04, otif=0.989, rebate=2.5,
         sla=98.0, term=3),
    dict(id="A-1012", name="Adventure Works Hospitals", short="Adventure Works", code="AWH", segment="Hospital group",
         tier="Growth", country="France", region="France", owner=RAY, exec_meeting="2026-10-20", renewal="2027-09-30",
         cal=420, att=0.96, g25=0.99, w=0.40, start=8, oatt=0.95, otif=0.986, rebate=1.0, term=3, protected=True),
    dict(id="A-1013", name="Relecloud Health", short="Relecloud", code="RCH", segment="Hospital group", tier="Growth",
         country="France", region="France", owner=RAY, exec_meeting="2026-06-30", renewal="2027-05-31",
         cal=200, att=0.91, g25=1.00, w=0.30, start=9, oatt=0.88, otif=0.984, rebate=None, term=2),
    dict(id="A-1014", name="Trey Research Hospitals", short="Trey Research", code="TRH", segment="Hospital group",
         tier="Growth", country="United Kingdom", region="UK & Ireland", owner=RAY, exec_meeting="2026-11-03",
         renewal="2027-01-31", cal=230, att=0.93, g25=0.98, w=0.30, start=8, oatt=0.90, otif=0.983, rebate=None,
         term=2, protected=True),
    dict(id="A-1015", name="Wingtip Pharmacy", short="Wingtip", code="WTP", segment="Specialty pharmacy", tier="Growth",
         country="Ireland", region="UK & Ireland", owner=KIAN, exec_meeting="2026-08-12", renewal="2027-10-31",
         cal=85, att=1.05, g25=0.92, w=0.60, start=6, oatt=1.08, otif=0.988, rebate=1.0, term=2),
    dict(id="A-1016", name="Coho Health", short="Coho", code="COH", segment="Hospital group", tier="Growth",
         country="United Kingdom", region="UK & Ireland", owner=RAY, exec_meeting="2026-09-08", renewal="2027-07-31",
         cal=160, att=0.90, g25=1.01, w=0.25, start=9, oatt=0.85, otif=0.982, rebate=None, term=2),
    dict(id="A-1017", name="VanArsdel Medical", short="VanArsdel", code="VAM", segment="Hospital group", tier="Growth",
         country="Austria", region="DACH", owner=KIAN, exec_meeting="2026-11-26", renewal="2027-03-15",
         cal=180, att=0.99, g25=0.96, w=0.25, start=7, oatt=1.00, otif=0.989, rebate=1.0, term=2, protected=True),
    dict(id="A-1018", name="A. Datum Health", short="A. Datum", code="ADH", segment="Hospital group", tier="Growth",
         country="Austria", region="DACH", owner=KIAN, exec_meeting="2026-05-19", renewal="2027-10-31",
         cal=150, att=1.06, g25=0.95, w=0.20, start=8, oatt=1.02, otif=0.990, rebate=None, term=3),
    dict(id="A-1019", name="Humongous Health", short="Humongous", code="HUH", segment="Distributor", tier="Growth",
         country="Germany", region="DACH", owner=KIAN, exec_meeting="2026-07-02", renewal="2027-09-30",
         cal=300, att=0.78, g25=1.08, w=0.80, start=6, oatt=0.76, otif=0.981, rebate=1.5, term=2),
    dict(id="A-1020", name="Lucerne Clinics", short="Lucerne", code="LUC", segment="Clinic group", tier="Growth",
         country="Switzerland", region="DACH", owner=KIAN, exec_meeting="2026-09-29", renewal="2028-06-30",
         cal=0, w=0.70, start=7, oatt=1.04, otif=0.991, rebate=None, term=2),
    dict(id="A-1021", name="Woodgrove Health Partners", short="Woodgrove", code="WGP", segment="Hospital group",
         tier="Growth", country="Ireland", region="UK & Ireland", owner=KIAN, exec_meeting="2026-11-25",
         renewal="2027-03-31", cal=140, att=1.00, g25=0.90, cal_start=month(2025, 4), w=0.30, start=7, oatt=1.01,
         otif=0.987, rebate=None, term=2),
    dict(id="A-1022", name="Alpine Pharma Distribution", short="Alpine", code="APD", segment="Distributor",
         tier="Growth", country="Switzerland", region="DACH", owner=KIAN, exec_meeting="2026-10-14",
         renewal="2027-06-30", cal=400, att=1.07, g25=0.93, w=1.10, start=6, oatt=1.10, otif=0.988, rebate=2.0, term=3),
    dict(id="A-1023", name="Margie's Pharmacy", short="Margie's", code="MGP", segment="Specialty pharmacy",
         tier="Growth", country="France", region="France", owner=RAY, exec_meeting="2026-06-18", renewal="2028-01-31",
         cal=65, att=0.97, g25=0.95, w=0.55, start=6, oatt=1.00, otif=0.986, rebate=None, term=2),
    dict(id="A-1024", name="Fourth Street Clinics", short="Fourth Street", code="FSC", segment="Clinic group",
         tier="Growth", country="Ireland", region="UK & Ireland", owner=KIAN, exec_meeting="2026-10-01",
         renewal="2028-07-31", cal=0, w=0.50, start=8, oatt=0.98, otif=0.990, rebate=None, term=2),
    dict(id="A-1025", name="Blue Lake Hospitals", short="Blue Lake", code="BLH", segment="Hospital group",
         tier="Growth", country="Germany", region="DACH", owner=KIAN, exec_meeting="2026-08-20", renewal="2027-02-15",
         cal=220, att=0.76, g25=1.05, w=0.25, start=8, oatt=0.75, otif=0.984, rebate=None, term=2),
]
OTHER_BY_ID = {a["id"]: a for a in OTHERS}
SHORT_NAME = {"A-1001": "Annterra", "A-1002": "Kristos", "A-1003": "Sabyn", **{a["id"]: a["short"] for a in OTHERS}}


def exec_sponsor(acc: dict) -> str:
    """Caldova Selling Method: Strategic accounts have a named VP-level sponsor; Growth accounts escalate through
    the VP, Commercial Sales (no named sponsor, but executive meetings are still logged)."""
    return CASSANDRA if acc["tier"] == "Strategic" else ""


# --------------------------------------------------------------------------------------
# revenue_monthly
# --------------------------------------------------------------------------------------
revenue: list[dict] = []
dec26_target: dict[str, int] = {}   # Dec 2026 monthly target (not in revenue_monthly; data ends Nov 2026)


def add_revenue(m: date, account_id: str, product_id: str, actual: int, target: int) -> None:
    revenue.append({"month": m.isoformat(), "year": m.year, "account_id": account_id, "product_id": product_id,
                    "revenue_eur": int(actual), "target_eur": int(target)})


def build_anchored_revenue() -> None:
    add_revenue(month(2024, 12), "A-1001", CAL, eur(ANNTERRA_DEC24[0]), eur(ANNTERRA_DEC24[1]))
    for i, v in enumerate(ANNTERRA_CAL_2025, 1):
        add_revenue(month(2025, i), "A-1001", CAL, eur(v), eur(ANNTERRA_CAL_TARGET_2025))
    for i, v in enumerate(ANNTERRA_CAL_2026, 1):
        add_revenue(month(2026, i), "A-1001", CAL, eur(v), eur(ANNTERRA_CAL_TARGET_2026))
    for mo, v in ANNTERRA_OST_2026.items():
        add_revenue(month(2026, mo), "A-1001", OST, eur(v), eur(ANNTERRA_OST_TARGET_2026[mo]))

    for mo, v in KRISTOS_CAL_2025.items():
        add_revenue(month(2025, mo), "A-1002", CAL, eur(v) + rng.randint(-4000, 4000), eur(KRISTOS_CAL_TARGET_2025))
    for i, v in enumerate(jitter_exact(KRISTOS_CAL_2026, eur(8.20), 6000), 1):
        add_revenue(month(2026, i), "A-1002", CAL, v, eur(KRISTOS_CAL_TARGET_2026))
    kristos_ost = jitter_exact(list(KRISTOS_OST_2026.values()), eur(0.50), 3000)
    for mo, v in zip(KRISTOS_OST_2026, kristos_ost):
        add_revenue(month(2026, mo), "A-1002", OST, v, eur(KRISTOS_OST_TARGET_2026[mo]))

    for mo, v in SABYN_OST_2026.items():
        add_revenue(month(2026, mo), "A-1003", OST, eur(v), eur(SABYN_OST_PLAN_2026[mo]))


SEASON_2025 = [0.97, 0.95, 1.02, 0.99, 1.01, 1.00, 0.98, 0.94, 1.03, 1.03, 1.04, 1.04]
SEASON_2026 = [0.98, 0.96, 1.03, 0.99, 1.01, 1.00, 0.99, 0.95, 1.03, 1.02, 1.04]


def build_other_caldenza(a: dict) -> None:
    if not a["cal"]:
        return
    t26 = a["cal"] * 1000
    level25 = t26 * a["g25"]
    t25 = round_to(level25 * rng.uniform(0.96, 1.05), 5000)
    start = a.get("cal_start", month(2024, 12))
    if start <= month(2024, 12):
        add_revenue(month(2024, 12), a["id"], CAL, int(level25 * 0.96 * rng.uniform(0.95, 1.05)),
                    round_to(t25 * 0.97, 5000))
    for i in range(1, 13):
        m = month(2025, i)
        if m < start:
            continue
        ramp = 1.0 if "cal_start" not in a else min(1.0, 0.55 + 0.15 * (i - start.month))
        add_revenue(m, a["id"], CAL, int(level25 * SEASON_2025[i - 1] * ramp * rng.uniform(0.94, 1.06)),
                    round_to(t25 * ramp, 5000))
    weights = [SEASON_2026[i] * rng.uniform(0.95, 1.05) for i in range(11)]
    for i, v in enumerate(fit_total(weights, int(round(t26 * 11 * a["att"]))), 1):
        add_revenue(month(2026, i), a["id"], CAL, v, t26)
    dec26_target[a["id"]] = dec26_target.get(a["id"], 0) + t26


# Ostravir launch curves by months since an account's first Ostravir month (index 6 = December for June).
OST_TARGET_CURVE = [0.55, 0.70, 0.80, 0.88, 0.95, 1.00, 1.04]
OST_ACTUAL_CURVE = [0.42, 0.62, 0.77, 0.88, 0.96, 1.02]


def build_other_ostravir() -> None:
    """Scale the other accounts' Ostravir so Caldenza is ~78% of Jan-Nov 2026 revenue."""
    caldenza_ytd = sum(r["revenue_eur"] for r in revenue if r["product_id"] == CAL and r["year"] == 2026)
    ostravir_anchored = sum(r["revenue_eur"] for r in revenue if r["product_id"] == OST)
    needed = caldenza_ytd * (1 - CALDENZA_SHARE_FY26) / CALDENZA_SHARE_FY26 - ostravir_anchored
    units = sum(a["w"] * a["oatt"] * sum(OST_TARGET_CURVE[: 12 - a["start"]]) for a in OTHERS)
    scale = needed / units
    for a in OTHERS:
        level = scale * a["w"]
        n = 12 - a["start"]
        targets = [round_to(level * OST_TARGET_CURVE[k], 1000) for k in range(n)]
        weights = [targets[k] * OST_ACTUAL_CURVE[k] / OST_TARGET_CURVE[k] * rng.uniform(0.95, 1.05) for k in range(n)]
        actuals = fit_total(weights, int(round(sum(targets) * a["oatt"])))
        for k in range(n):
            add_revenue(month(2026, a["start"] + k), a["id"], OST, actuals[k], targets[k])
        dec26_target[a["id"]] = dec26_target.get(a["id"], 0) + round_to(level * OST_TARGET_CURVE[n], 1000)


def fy26_target(account_id: str) -> int:
    jan_nov = sum(r["target_eur"] for r in revenue if r["account_id"] == account_id and r["year"] == 2026)
    return jan_nov + dec26_target.get(account_id, 0)


# --------------------------------------------------------------------------------------
# opportunities (CANON pipeline for Annterra and Kristos; Sabyn has none; no Onvexa)
# --------------------------------------------------------------------------------------
ANCHORED_OPPORTUNITIES = [
    {"opportunity_id": "OPP-2207", "account_id": "A-1001",
     "opportunity_name": "Annterra – MSA volume renewal 2027–2029",
     "product_id": CAL, "stage": "Negotiation", "annual_value_eur": eur(24.0), "probability": 0.60,
     "close_date": "2027-02-28", "next_step": "Agree renewal terms at Q4 QBR; Legal to draft Schedule A amendment",
     "owner": DANIELLA},
    {"opportunity_id": "OPP-2231", "account_id": "A-1001",
     "opportunity_name": "Annterra – Ostravir hospital-channel expansion (Benelux)", "product_id": OST,
     "stage": "Proposal", "annual_value_eur": eur(3.2), "probability": 0.40, "close_date": "2027-03-31",
     "next_step": "", "owner": DANIELLA},
    {"opportunity_id": "OPP-2219", "account_id": "A-1002",
     "opportunity_name": "Kristos – Caldenza regional hospital tender (Lombardy)", "product_id": CAL,
     "stage": "Qualification", "annual_value_eur": eur(2.1), "probability": 0.25, "close_date": "2027-04-30",
     "next_step": "Send tender dossier and supply-guarantee letter to Kim Ralls by 15 Jan 2027", "owner": KIAN},
]

WON, LOST = "Closed Won", "Closed Lost"
OTHER_OPPORTUNITIES = [
    # account, name (after "<short> – "), product, stage, annual value EUR, probability, close date, next step
    ("A-1004", "Caldenza vendor-managed inventory (three warehouses)", CAL, WON, 2_200_000, 1.0, "2025-02-14", ""),
    ("A-1004", "Ostravir listing (three warehouses)", OST, WON, 1_800_000, 1.0, "2026-07-15", ""),
    ("A-1004", "Ostravir added to vendor-managed inventory", OST, "Proposal", 900_000, 0.45, "2027-03-31",
     "Run VMI readiness review with logistics in January"),
    ("A-1004", "Distribution agreement renewal 2027–2030", CAL, "Qualification", 7_800_000, 0.20, "2027-09-30",
     "Agree renewal timeline with procurement in Q1"),
    ("A-1005", "Caldenza regional hospital tender 2025", CAL, WON, 1_800_000, 1.0, "2025-09-30", ""),
    ("A-1005", "Ostravir onboarding phase 1", OST, WON, 3_100_000, 1.0, "2026-05-29", ""),
    ("A-1005", "Ostravir onboarding phase 2 (remaining hospital pharmacies)", OST, "Negotiation", 2_600_000, 0.65,
     "2027-01-29", "Agree follow-up plan for hospitals not yet ordering"),
    ("A-1005", "Distribution agreement renewal 2027–2030", CAL, "Proposal", 4_500_000, 0.50, "2027-06-30",
     "Send draft renewal terms to procurement"),
    ("A-1006", "Supply agreement renewal 2027–2029", CAL, "Negotiation", 7_200_000, 0.80, "2027-01-15",
     "Terms agreed; countersignature pending with Fabrikam legal"),
    ("A-1006", "Ostravir home-delivery service expansion", OST, "Proposal", 900_000, 0.40, "2027-04-30",
     "Share service-level proposal with pharmacy operations"),
    ("A-1007", "Caldenza Hauts-de-France tender 2026", CAL, LOST, 1_600_000, 0.0, "2026-04-30", ""),
    ("A-1007", "Ostravir pilot listing (three hospitals)", OST, WON, 1_000_000, 1.0, "2026-06-26", ""),
    ("A-1007", "Caldenza Île-de-France regional tender 2027", CAL, "Proposal", 3_800_000, 0.50, "2027-03-15",
     "Submit tender clarification questions by 15 Jan"),
    ("A-1007", "Ostravir expansion to Paris-region hospitals", OST, "Negotiation", 2_200_000, 0.60, "2027-02-26",
     "Pharmacy committee decision expected in February"),
    ("A-1007", "Master supply agreement renewal 2027–2030", CAL, "Qualification", 12_500_000, 0.20, "2027-11-30",
     "Map decision-makers for the renewal"),
    ("A-1008", "Ostravir clinic network launch", OST, WON, 2_400_000, 1.0, "2026-05-20", ""),
    ("A-1008", "Ostravir rollout to 12 additional clinics", OST, "Proposal", 1_300_000, 0.45, "2027-02-15",
     "Agree rollout plan with clinic operations lead"),
    ("A-1009", "Ostravir wholesale listing (Northern England)", OST, WON, 1_500_000, 1.0, "2026-06-12", ""),
    ("A-1009", "Distribution agreement renewal 2027–2028", CAL, "Negotiation", 6_000_000, 0.85, "2026-12-31",
     "Final terms agreed; awaiting signature"),
    ("A-1010", "Ostravir pharmacy launch", OST, WON, 1_400_000, 1.0, "2026-05-28", ""),
    ("A-1010", "Caldenza specialty dispensing extension", CAL, "Proposal", 600_000, 0.35, "2027-04-15",
     "Send volume scenarios to category manager"),
    ("A-1010", "Ostravir pharmacist training programme", OST, "Qualification", 450_000, 0.20, "2027-05-31",
     "Scope training needs with regional managers"),
    ("A-1011", "Caldenza volume tier upgrade 2025", CAL, WON, 1_500_000, 1.0, "2025-03-31", ""),
    ("A-1011", "Ostravir launch listing (Germany)", OST, WON, 4_000_000, 1.0, "2026-05-15", ""),
    ("A-1011", "Ostravir pharmacy-channel expansion (Bavaria)", OST, "Negotiation", 2_800_000, 0.70, "2027-01-31",
     "Agree promotional calendar for Q1"),
    ("A-1011", "Caldenza hospital tender support (North Rhine-Westphalia)", CAL, "Proposal", 3_200_000, 0.45,
     "2027-05-31", "Prepare tender dossier inputs"),
    ("A-1011", "Master supply agreement renewal 2028–2030", CAL, "Qualification", 19_000_000, 0.25, "2027-12-31",
     "Kick off renewal planning in Q2"),
    ("A-1012", "Ostravir hospital listing", OST, WON, 700_000, 1.0, "2026-07-31", ""),
    ("A-1012", "Caldenza Auvergne-Rhône-Alpes tender", CAL, "Proposal", 2_400_000, 0.40, "2027-03-31",
     "Resolve Lyon delivery issue before tender submission"),
    ("A-1013", "Ostravir expansion (Occitanie hospitals)", OST, "Proposal", 500_000, 0.35, "2027-03-31",
     "Present formulary dossier"),
    ("A-1013", "Hospital supply renewal 2027–2029", CAL, "Qualification", 3_200_000, 0.30, "2027-05-31",
     "Schedule renewal kick-off with procurement"),
    ("A-1014", "Hospital supply renewal 2027–2029", CAL, "Negotiation", 3_600_000, 0.50, "2027-01-31",
     "Resolve invoice pricing dispute before renewal sign-off"),
    ("A-1014", "Ostravir expansion to London hospital sites", OST, "Proposal", 600_000, 0.30, "2027-04-30",
     "Await pharmacy committee date"),
    ("A-1015", "Ostravir pharmacy launch", OST, WON, 800_000, 1.0, "2026-06-10", ""),
    ("A-1015", "Ostravir regional pharmacy expansion (Munster)", OST, "Proposal", 650_000, 0.40, "2027-03-31",
     "Confirm store list and launch dates"),
    ("A-1015", "Caldenza homecare dispensing pilot", CAL, "Qualification", 300_000, 0.15, "2027-06-30",
     "Validate pilot scope with operations"),
    ("A-1016", "Ostravir expansion (Scotland)", OST, "Proposal", 400_000, 0.35, "2027-04-30",
     "Submit formulary application"),
    ("A-1016", "Hospital supply renewal 2027–2029", CAL, "Qualification", 2_600_000, 0.30, "2027-07-31",
     "Confirm renewal timeline with procurement"),
    ("A-1017", "Ostravir listing (Styria)", OST, WON, 350_000, 1.0, "2026-06-30", ""),
    ("A-1017", "Hospital supply renewal 2027–2029", CAL, "Negotiation", 2_900_000, 0.75, "2027-03-15",
     "Agree final volume tiers with procurement"),
    ("A-1018", "Caldenza Lower Austria tender 2026", CAL, LOST, 800_000, 0.0, "2026-03-31", ""),
    ("A-1018", "Caldenza Vienna hospital tender 2027", CAL, "Qualification", 1_100_000, 0.20, "2027-06-30",
     "Await tender publication"),
    ("A-1019", "Caldenza Saxony hospital tender 2025", CAL, LOST, 1_400_000, 0.0, "2025-11-28", ""),
    ("A-1019", "Ostravir distribution (Hesse)", OST, WON, 1_100_000, 1.0, "2026-06-05", ""),
    ("A-1019", "Caldenza volume recovery plan", CAL, "Proposal", 1_200_000, 0.40, "2027-03-31",
     "Agree quarterly volume plan with purchasing"),
    ("A-1020", "Ostravir clinic network launch", OST, WON, 1_300_000, 1.0, "2026-06-26", ""),
    ("A-1020", "Ostravir rollout to Romandy clinics", OST, "Proposal", 700_000, 0.40, "2027-04-30",
     "Confirm clinic list and go-live dates"),
    ("A-1021", "Ostravir expansion to Dublin hospitals", OST, "Negotiation", 450_000, 0.60, "2027-01-29",
     "Finalise listing paperwork"),
    ("A-1021", "Hospital supply renewal 2027–2029", CAL, "Proposal", 2_700_000, 0.70, "2027-03-31",
     "Send renewal proposal by mid-January"),
    ("A-1022", "Ostravir launch listing (Switzerland)", OST, WON, 2_000_000, 1.0, "2026-05-27", ""),
    ("A-1022", "Ostravir pharmacy-channel expansion (Zurich and Bern)", OST, "Negotiation", 1_600_000, 0.65,
     "2027-02-15", "Agree launch-support budget split"),
    ("A-1022", "Distribution agreement renewal 2027–2030", CAL, "Proposal", 9_000_000, 0.55, "2027-06-30",
     "Share draft term sheet"),
    ("A-1023", "Ostravir store rollout (phase 1)", OST, WON, 450_000, 1.0, "2026-06-19", ""),
    ("A-1023", "Ostravir store rollout (phase 2)", OST, "Qualification", 300_000, 0.20, "2027-05-31",
     "Review phase 1 sell-out data with category team"),
    ("A-1024", "Ostravir clinic network launch", OST, WON, 900_000, 1.0, "2026-07-24", ""),
    ("A-1024", "Ostravir rollout to Cork clinics", OST, "Proposal", 400_000, 0.40, "2027-03-31",
     "Agree onboarding plan"),
    ("A-1025", "Caldenza Baden-Württemberg tender 2026", CAL, LOST, 900_000, 0.0, "2026-05-29", ""),
    ("A-1025", "Hospital supply renewal 2027–2029", CAL, "Proposal", 2_600_000, 0.35, "2027-02-15",
     "Recover volume shortfall; book executive meeting"),
]


def build_opportunities() -> list[dict]:
    reserved = {int(o["opportunity_id"][4:]) for o in ANCHORED_OPPORTUNITIES}
    closed = sorted((o for o in OTHER_OPPORTUNITIES if o[3] in (WON, LOST)), key=lambda o: (o[6], o[0]))
    open_ = sorted((o for o in OTHER_OPPORTUNITIES if o[3] not in (WON, LOST)), key=lambda o: (o[0], o[6]))
    rng.shuffle(open_)
    rows, number = [], 2104
    for group, first in ((closed, 2104), (open_, 2201)):
        number = max(number, first)
        for acc, name, product, stage, value, prob, close, step in group:
            while number in reserved:
                number += 1
            rows.append({"opportunity_id": f"OPP-{number}", "account_id": acc,
                         "opportunity_name": f"{SHORT_NAME[acc]} – {name}", "product_id": product, "stage": stage,
                         "annual_value_eur": value, "probability": prob, "close_date": close, "next_step": step,
                         "owner": account_owner(acc)})
            number += rng.randint(1, 2)
    rows.extend(ANCHORED_OPPORTUNITIES)
    return sorted(rows, key=lambda r: r["opportunity_id"])


def account_owner(account_id: str) -> str:
    for a in ANCHORED_ACCOUNTS:
        if a["account_id"] == account_id:
            return a["owner"]
    return OTHER_BY_ID[account_id]["owner"]


# --------------------------------------------------------------------------------------
# contracts
# --------------------------------------------------------------------------------------
def build_contracts() -> list[dict]:
    rows = list(ANCHORED_CONTRACTS)
    for a in OTHERS:
        if a["tier"] == "Strategic":
            ctype, abbr = "Master Supply Agreement", "MSA"
        elif a["segment"] == "Distributor":
            ctype, abbr = "Distribution Agreement", "DA"
        elif a["segment"] == "Hospital group":
            ctype, abbr = "Hospital Supply Agreement", "HSA"
        else:
            ctype, abbr = "Supply Agreement", "SA"
        renewal = d(a["renewal"])
        start = add_years(renewal + timedelta(days=1), -a["term"])
        annual = fy26_target(a["id"]) if start.year < 2026 else dec26_target[a["id"]] * 12
        annual = round_to(annual, 100_000)
        rebate = a.get("rebate")
        rows.append({
            "contract_id": f"{a['code']}-{abbr}-{start.year}-{rng.randint(1, 4):02d}", "account_id": a["id"],
            "contract_type": ctype, "start_date": start.isoformat(), "renewal_date": renewal.isoformat(),
            "annual_value_eur": annual,
            "price_protected_until": renewal.isoformat() if a.get("protected") else "",
            "rebate_pct": f"{rebate:.1f}" if rebate else "",
            "rebate_threshold_eur": round_to(annual * 0.85, 500_000) if rebate else "",
            "sla_otif_pct": f"{a.get('sla', 97.0):.1f}"})
    return sorted(rows, key=lambda r: r["account_id"])


# --------------------------------------------------------------------------------------
# service_cases (CS-10482 is CANON; Kristos has exactly one closed P3; Sabyn has none)
# --------------------------------------------------------------------------------------
CASES = [
    # account, opened, closed, priority, status, category, subject, owner, amount claimed (EUR)
    ("A-1001", "2025-03-11", "2025-03-14", "P3", "Closed", "Documentation",
     "Certificates of analysis for Q1 Caldenza batches", DAISY, None),
    ("A-1001", "2026-11-18", "", "P1", "Open", "Delivery",
     "Late Caldenza deliveries Sept–Oct and service credit claim", DAISY, 212_000),
    ("A-1002", "2026-05-12", "2026-05-19", "P3", "Closed", "Ordering",
     "EDI order confirmations delayed for Madrid warehouse", DAISY, None),
    ("A-1004", "2025-06-03", "2025-06-10", "P3", "Closed", "Inventory",
     "VMI stock report mismatch at one regional warehouse", KARIN, None),
    ("A-1004", "2026-04-14", "2026-04-16", "P4", "Closed", "Documentation",
     "Updated product data sheet for formulary file", DAISY, None),
    ("A-1005", "2026-07-08", "2026-07-15", "P3", "Closed", "Ordering",
     "First Ostravir orders from new hospital accounts", DAISY, None),
    ("A-1005", "2026-10-21", "", "P3", "Open", "Billing", "Purchase-order reference missing on Ostravir invoices",
     DAISY, None),
    ("A-1006", "2025-09-17", "2025-09-24", "P3", "Closed", "Returns", "Return authorization for damaged outer cartons",
     KARIN, 6_240),
    ("A-1006", "2026-10-14", "2026-10-20", "P3", "Closed", "Ordering", "Ostravir orders rejected by wholesaler portal",
     DAISY, None),
    ("A-1007", "2025-02-05", "2025-02-12", "P1", "Closed", "Delivery", "Missed delivery window for Paris tender lot",
     KARIN, None),
    ("A-1007", "2026-06-10", "2026-06-24", "P2", "Closed", "Billing", "Tender price not applied on May invoices",
     CHARLOTTE, 31_600),
    ("A-1007", "2026-11-24", "", "P3", "Open", "Documentation", "Supply-continuity statement for 2027 tender file",
     DAISY, None),
    ("A-1008", "2026-06-23", "2026-06-26", "P3", "Closed", "Ordering", "Minimum order quantity for smaller clinics",
     DAISY, None),
    ("A-1009", "2025-11-04", "2025-11-12", "P2", "Closed", "Delivery", "Short shipment on two Caldenza orders",
     KARIN, None),
    ("A-1009", "2026-08-19", "2026-08-21", "P4", "Closed", "Billing", "Duplicate invoice copy request", DAISY, None),
    ("A-1009", "2026-11-26", "", "P4", "Open", "Ordering", "New delivery point set-up (Leeds)", DAISY, None),
    ("A-1010", "2026-09-15", "", "P3", "Open", "Ordering", "Ostravir order forecast for Q1 2027", DAISY, None),
    ("A-1011", "2025-04-22", "2025-05-06", "P2", "Closed", "Delivery",
     "Temperature logger data missing for two Caldenza pallets", KARIN, None),
    ("A-1011", "2026-03-03", "2026-03-10", "P3", "Closed", "Billing", "FY25 rebate statement query", CHARLOTTE, None),
    ("A-1011", "2026-11-12", "", "P3", "Open", "Ordering", "EDI price file update for 2027", DAISY, None),
    ("A-1012", "2025-10-07", "2025-10-15", "P3", "Closed", "Documentation", "Batch certificates for tender audit",
     DAISY, None),
    ("A-1012", "2026-11-02", "", "P2", "Open", "Delivery", "Repeated late deliveries to Lyon hospital pharmacy",
     KARIN, 18_900),
    ("A-1013", "2026-02-17", "2026-02-27", "P3", "Closed", "Billing", "Credit note for returned short-dated stock",
     DAISY, 4_800),
    ("A-1014", "2025-07-21", "2025-07-25", "P4", "Closed", "Ordering", "Portal access for new procurement user",
     DAISY, None),
    ("A-1014", "2026-11-09", "", "P2", "Open", "Billing", "Q3 invoices billed at superseded tender price",
     CHARLOTTE, 46_300),
    ("A-1015", "2026-07-29", "2026-08-03", "P3", "Closed", "Delivery", "Delivery slot change for Dublin pharmacy hub",
     KARIN, None),
    ("A-1016", "2025-12-02", "2025-12-09", "P3", "Closed", "Delivery", "Customs documents missing on two shipments",
     KARIN, None),
    ("A-1016", "2026-09-30", "2026-10-09", "P2", "Closed", "Delivery",
     "Shipment held at customs (commercial invoice missing)", KARIN, None),
    ("A-1017", "2026-05-06", "2026-05-08", "P4", "Closed", "Documentation", "Supplier registration documents update",
     DAISY, None),
    ("A-1018", "2025-08-12", "2025-08-19", "P3", "Closed", "Ordering", "Order confirmation delays", DAISY, None),
    ("A-1019", "2026-07-14", "2026-07-30", "P2", "Closed", "Billing", "H1 2026 rebate accrual dispute", CHARLOTTE,
     22_500),
    ("A-1019", "2026-10-27", "", "P3", "Open", "Billing", "Credit limit review holding new orders", DAISY, None),
    ("A-1020", "2026-08-11", "2026-08-14", "P3", "Closed", "Ordering", "Order portal onboarding for six clinics",
     DAISY, None),
    ("A-1021", "2025-05-20", "2025-05-23", "P4", "Closed", "Ordering", "New ship-to address set-up", DAISY, None),
    ("A-1022", "2026-01-13", "2026-01-22", "P2", "Closed", "Delivery",
     "Customs clearance delay at Basel (two shipments)", KARIN, None),
    ("A-1022", "2026-10-06", "2026-10-08", "P4", "Closed", "Billing", "Remittance advice mismatch", DAISY, None),
    ("A-1023", "2026-08-25", "2026-08-28", "P4", "Closed", "Ordering", "Minimum order value query", DAISY, None),
    ("A-1024", "2026-09-08", "2026-09-11", "P3", "Closed", "Ordering", "Account set-up for two new clinic sites",
     DAISY, None),
    ("A-1025", "2026-03-24", "2026-04-02", "P3", "Closed", "Billing", "Price list version query", CHARLOTTE, None),
    ("A-1025", "2026-10-13", "", "P3", "Open", "Delivery", "Request for consolidated monthly delivery schedule",
     KARIN, None),
]
CS_ANCHOR_DATE, CS_ANCHOR_NUMBER, CS_FIRST_NUMBER = date(2026, 11, 18), 10482, 10105


def build_cases() -> list[dict]:
    """Case numbers rise with the opened date, so CS-10482 sits where the canon puts it."""
    per_day = (CS_ANCHOR_NUMBER - CS_FIRST_NUMBER) / (CS_ANCHOR_DATE - date(2025, 1, 1)).days
    rows, last = [], 0
    ordered = sorted(CASES, key=lambda c: (c[1], c[0]))
    for acc, opened, closed, prio, status, category, subject, owner, amount in ordered:
        anchor = acc == "A-1001" and opened == CS_ANCHOR_DATE.isoformat()
        number = CS_ANCHOR_NUMBER if anchor else CS_FIRST_NUMBER + round((d(opened) - date(2025, 1, 1)).days * per_day)
        number = max(number, last + 1)
        if anchor and number != CS_ANCHOR_NUMBER:
            raise SystemExit("case numbering overlaps the CS-10482 anchor")
        last = number
        rows.append({"case_id": f"CS-{number}", "account_id": acc, "opened_date": opened, "closed_date": closed,
                     "priority": prio, "status": status, "category": category, "subject": subject, "owner": owner,
                     "amount_claimed_eur": amount if amount is not None else ""})
    return sorted(rows, key=lambda r: r["case_id"])


# --------------------------------------------------------------------------------------
# delivery_performance (one row per account and month with revenue)
# --------------------------------------------------------------------------------------
AVG_ORDER_EUR = {"Distributor": 24_000, "Hospital group": 12_000, "Specialty pharmacy": 6_500,
                 "Clinic group": 4_500, "Co-promotion partner": 9_000}


def otif_pct(on_time: int, orders: int) -> float:
    """OTIF % rounded half-up to one decimal (integer arithmetic, no float surprises)."""
    return ((2000 * on_time + orders) // (2 * orders)) / 10


def build_delivery(segments: dict[str, str]) -> list[dict]:
    totals: dict[tuple[str, str], int] = {}
    for r in revenue:
        key = (r["month"], r["account_id"])
        totals[key] = totals.get(key, 0) + r["revenue_eur"]
    rows = []
    for (m, acc), rev in sorted(totals.items()):
        mo = d(m)
        if acc == "A-1001" and mo.year == 2026:
            orders, late = ANNTERRA_ORDERS_2026[mo.month]
        elif acc == "A-1001":
            orders = round(rev / 15_500 * rng.uniform(0.93, 1.07))
            late = min(rng.choice([0, 1, 1, 1, 2]), orders // 50)
        elif acc == "A-1002":  # CANON: OTIF steady at 98.5-99.3%
            orders, late = max(70, min(140, round(rev / 8_500 * rng.uniform(0.95, 1.05)))), 1
        else:
            orders = max(6, round(rev / AVG_ORDER_EUR[segments[acc]] * rng.uniform(0.9, 1.1)))
            p_late = 1 - OTHER_BY_ID[acc]["otif"] if acc in OTHER_BY_ID else 0.008
            late = min(sum(rng.random() < p_late for _ in range(orders)), int(orders * 0.04))
            if acc == "A-1012" and mo >= month(2026, 10):  # open P2: late deliveries to the Lyon pharmacy
                late = max(late, 2)
        on_time = orders - late
        pct = ANNTERRA_OTIF_2026[mo.month] if acc == "A-1001" and mo.year == 2026 else otif_pct(on_time, orders)
        rows.append({"month": m, "account_id": acc, "orders": orders, "on_time_in_full": on_time,
                     "otif_pct": f"{pct:.1f}"})
    return rows


# --------------------------------------------------------------------------------------
# accounts and output
# --------------------------------------------------------------------------------------
def build_accounts() -> list[dict]:
    rows = [dict(a) for a in ANCHORED_ACCOUNTS]
    for a in OTHERS:
        rows.append({"account_id": a["id"], "account_name": a["name"], "segment": a["segment"], "tier": a["tier"],
                     "country": a["country"], "region": a["region"], "owner": a["owner"],
                     "exec_sponsor": exec_sponsor(a), "last_exec_meeting_date": a["exec_meeting"],
                     "fy26_target_eur": fy26_target(a["id"])})
    return rows


COLUMNS = {
    "accounts": ["account_id", "account_name", "segment", "tier", "country", "region", "owner", "exec_sponsor",
                 "last_exec_meeting_date", "fy26_target_eur"],
    "products": ["product_id", "product_name", "therapy_area", "status", "launch_date", "pack", "list_price_eur"],
    "opportunities": ["opportunity_id", "account_id", "opportunity_name", "product_id", "stage", "annual_value_eur",
                      "probability", "close_date", "next_step", "owner"],
    "revenue_monthly": ["month", "year", "account_id", "product_id", "revenue_eur", "target_eur"],
    "contracts": ["contract_id", "account_id", "contract_type", "start_date", "renewal_date", "annual_value_eur",
                  "price_protected_until", "rebate_pct", "rebate_threshold_eur", "sla_otif_pct"],
    "service_cases": ["case_id", "account_id", "opened_date", "closed_date", "priority", "status", "category",
                      "subject", "owner", "amount_claimed_eur"],
    "delivery_performance": ["month", "account_id", "orders", "on_time_in_full", "otif_pct"],
}


def write_csv(name: str, rows: list[dict]) -> None:
    with (OUT_DIR / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS[name], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"  {name + '.csv':<26} {len(rows):>4} rows")


def main() -> None:
    build_anchored_revenue()
    for a in OTHERS:
        build_other_caldenza(a)
    build_other_ostravir()
    dec26_target["A-1001"] = eur(ANNTERRA_CAL_TARGET_2026 + ANNTERRA_OST_TARGET_2026[12])
    dec26_target["A-1002"] = eur(KRISTOS_CAL_TARGET_2026 + KRISTOS_OST_TARGET_2026[12])
    dec26_target["A-1003"] = eur(SABYN_OST_PLAN_2026[12])
    for a in ANCHORED_ACCOUNTS:
        if fy26_target(a["account_id"]) != a["fy26_target_eur"]:
            raise SystemExit(f"FY26 target mismatch for {a['account_id']}")

    accounts = build_accounts()
    opportunities = build_opportunities()
    for o in opportunities:
        o["probability"] = f"{o['probability']:.2f}"
    contracts = build_contracts()
    cases = build_cases()
    delivery = build_delivery({a["account_id"]: a["segment"] for a in accounts})
    revenue.sort(key=lambda r: (r["month"], r["account_id"], r["product_id"]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Writing {OUT_DIR}")
    write_csv("accounts", accounts)
    write_csv("products", PRODUCTS)
    write_csv("opportunities", opportunities)
    write_csv("revenue_monthly", revenue)
    write_csv("contracts", contracts)
    write_csv("service_cases", cases)
    write_csv("delivery_performance", delivery)

    ytd = [r for r in revenue if r["year"] == 2026]
    total = sum(r["revenue_eur"] for r in ytd)
    caldenza = sum(r["revenue_eur"] for r in ytd if r["product_id"] == CAL)
    print(f"FY26 Jan-Nov revenue EUR {total / 1e6:,.2f}M; Caldenza share {caldenza / total:.1%}")


if __name__ == "__main__":
    main()
