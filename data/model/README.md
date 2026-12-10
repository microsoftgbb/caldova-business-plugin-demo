# Caldova Commercial: data and semantic model

Fictional commercial data for the Caldova Sales demo (Fabric IQ). Everything matches `CANON.md`; the hero account is Annterra Pharma (A-1001).

| Path | What it is |
|---|---|
| `data/generate.py` | Writes the seven CSVs to `data/csv/`. Standard library only, fixed seed, so every run is identical. |
| `data/check_anchors.py` | Recomputes every CANON figure from the CSVs and evaluates the at-risk rule. Exits 1 on any failure. |
| `data/csv/*.csv` | The generated extract (UTF-8, comma-separated, header row, ISO dates, whole euros). |
| `data/model/measures.dax` | All CANON section 9 measures as a DAX query (paste into the DAX query view). |
| `data/model/tmdl/` | TMDL definition of the Direct Lake model **Caldova Commercial** over the lakehouse `CaldovaCommercial`. |
| `scripts/load_fabric.py` | Creates the workspace and lakehouse, uploads and loads the tables, optionally deploys the model and grants access. |

## Build it

```bash
# from the project root; on Windows use .venv\Scripts\python
.venv/bin/python data/generate.py          # writes data/csv/*.csv
.venv/bin/python data/check_anchors.py     # all checks must pass
.venv/bin/python scripts/load_fabric.py --dry-run --semantic-model   # review the planned calls

az login                                    # an account with rights on the capacity in FABRIC_CAPACITY
.venv/bin/python scripts/load_fabric.py --semantic-model \
    --grant "Daniella Booker,Kian Lambert,Serena Ribeiro,Cassandra Dunn" --build-permission
```

The loader is idempotent: it reuses the workspace, lakehouse and model if they exist, overwrites the CSV files and tables, updates the model definition, and skips users who already have a workspace role. Use `--skip-upload --skip-load` to redeploy only the model.

## Star schema

```
                      ┌──────────────┐
                      │   products   │  dimension, key product_id
                      └──────┬───────┘
               ┌─────────────┴─────────────┐
     ┌─────────┴─────────┐       ┌─────────┴─────────┐
     │  revenue_monthly  │       │   opportunities   │   facts
     └─────────┬─────────┘       └─────────┬─────────┘
               └─────────────┬─────────────┘
                      ┌──────┴───────┐
                      │   accounts   │  dimension, key account_id
                      └──────┬───────┘
          ┌──────────────────┼──────────────────────┐
┌─────────┴───────┐ ┌────────┴────────┐ ┌───────────┴──────────┐
│    contracts    │ │  service_cases  │ │ delivery_performance │   facts
└─────────────────┘ └─────────────────┘ └──────────────────────┘
```

| Table | Role | Grain | Rows | Key | Relationships (many-to-one, single direction) |
|---|---|---|---|---|---|
| `accounts` | Dimension | One row per account | 25 | `account_id` | – |
| `products` | Dimension | One row per product | 3 | `product_id` | – |
| `revenue_monthly` | Fact | Account, product and month | 622 | `month` + `account_id` + `product_id` | `account_id` → accounts, `product_id` → products |
| `opportunities` | Fact | One row per opportunity | 61 | `opportunity_id` | `account_id` → accounts, `product_id` → products |
| `contracts` | Fact | One row per contract (one per account) | 25 | `contract_id` | `account_id` → accounts |
| `service_cases` | Fact | One row per service case | 40 | `case_id` | `account_id` → accounts |
| `delivery_performance` | Fact | Account and month | 514 | `month` + `account_id` | `account_id` → accounts |

There's no date table: Direct Lake on SQL doesn't allow calculated tables, so the YTD logic uses `revenue_monthly[month]` and `[year]` directly.

### Columns and types

Delta types are what Load Table is expected to infer from the CSVs; the model types are in the TMDL. `load_fabric.py` reads each table's Delta log after loading and aligns the TMDL types with what was actually produced.

| Table | Column | CSV example | Delta (expected) | Model type | Notes |
|---|---|---|---|---|---|
| accounts | `account_id` | A-1001 | string | string | Key |
| | `account_name`, `segment`, `tier`, `country`, `region` | Annterra Pharma, Distributor, Strategic, Netherlands, Benelux & Nordics | string | string | Tiers as in the Caldova Selling Method: Strategic, Growth, Partner |
| | `owner`, `exec_sponsor` | Daniella Booker, Cassandra Dunn | string | string | Sponsor: a VP for Strategic accounts, the agreement owner for partners, blank for Growth accounts |
| | `last_exec_meeting_date` | 2026-09-10 | date | dateTime | Last executive meeting logged in CRM (every account has one) |
| | `fy26_target_eur` | 24000000 | int | int64 | Full year, including December |
| products | `product_id`, `product_name`, `therapy_area`, `status`, `pack` | P-CAL, Caldenza, Immunology, Marketed | string | string | |
| | `launch_date` | 2026-06-01 | date | dateTime | Caldenza 2019-01-01 (CANON gives the year only); Onvexa blank |
| | `list_price_eur` | 4800 | int | int64 | Onvexa blank: not approved |
| opportunities | `opportunity_id`, `account_id`, `opportunity_name`, `product_id`, `stage`, `next_step`, `owner` | OPP-2207, Negotiation | string | string | Stages: Qualification, Proposal, Negotiation, Closed Won, Closed Lost |
| | `annual_value_eur` | 24000000 | int | int64 | EUR per year |
| | `probability` | 0.60 | double | double | Fraction, not percent |
| | `close_date` | 2027-02-28 | date | dateTime | |
| revenue_monthly | `month` | 2026-11-01 | date | dateTime | First day of the month |
| | `year` | 2026 | int | int64 | Fiscal year = calendar year |
| | `account_id`, `product_id` | A-1001, P-CAL | string | string | |
| | `revenue_eur`, `target_eur` | 1430000, 1750000 | int | int64 | Whole euros |
| contracts | `contract_id`, `account_id`, `contract_type` | ANP-MSA-2024-01 | string | string | |
| | `start_date`, `renewal_date`, `price_protected_until` | 2024-03-01, 2027-02-28, 2027-12-31 | date | dateTime | Blank = no price protection |
| | `annual_value_eur`, `rebate_threshold_eur` | 24000000, 20000000 | int | int64 | |
| | `rebate_pct`, `sla_otif_pct` | 3.0, 98.0 | double | double | Percent values (3.0 = 3%) |
| service_cases | `case_id`, `account_id`, `priority`, `status`, `category`, `subject`, `owner` | CS-10482, P1, Open | string | string | Status is Open or Closed |
| | `opened_date`, `closed_date` | 2026-11-18 | date | dateTime | `closed_date` blank while open |
| | `amount_claimed_eur` | 212000 | int | int64 | Blank when nothing is claimed |
| delivery_performance | `month`, `account_id` | 2026-09-01, A-1001 | date, string | dateTime, string | |
| | `orders`, `on_time_in_full` | 106, 91 | int | int64 | |
| | `otif_pct` | 85.8 | double | double | `on_time_in_full / orders`, rounded half-up to 0.1 |

## Measures

Defined in `measures.dax` and, identically, in the TMDL table files (`load_fabric.py` checks parity on every run, including `--dry-run`).

| Measure | Home table | Definition | Format |
|---|---|---|---|
| Revenue | revenue_monthly | `SUM(revenue_eur)` | `\€#,0` |
| Target | revenue_monthly | `SUM(target_eur)` | `\€#,0` |
| Revenue YTD | revenue_monthly | Revenue from January to the latest month in the data, in that month's year (Jan–Nov 2026) | `\€#,0` |
| Target YTD (helper) | revenue_monthly | Monthly targets for the same months as Revenue YTD | `\€#,0` |
| % of Target | revenue_monthly | Revenue YTD / Target YTD (pro-rata YTD) | `0.0%` |
| Weighted Pipeline | opportunities | `annual_value_eur × probability`, excluding Closed Won and Closed Lost | `\€#,0` |
| Days to Renewal | contracts | Days from `TODAY()` to the next renewal date | `0` |
| Open P1/P2 Cases | service_cases | Open cases with priority P1 or P2 | `0` |
| Days Since Exec Meeting | accounts | Days from the last logged executive meeting to `TODAY()` (account level) | `0` |
| At-Risk Renewal | accounts | "At risk" or "OK" (account level), see below | text |
| At-Risk Accounts (helper) | accounts | Number of accounts whose renewal is at risk | `0` |
| OTIF % (helper) | delivery_performance | `SUM(on_time_in_full) / SUM(orders)` | `0.0%` |

**At-Risk Renewal** follows CANON section 3: the next renewal is within 90 days **and** at least one of these is true: an open P1 or P2 case; YTD revenue below 80% of the pro-rata target; no executive-sponsor meeting in the last 60 days. `TODAY()` is evaluated in UTC in the Power BI service.

Expected results for any date from 30 Nov 2026 to 24 Jan 2027 (`check_anchors.py` checks 1–18 Dec 2026):

| Account | Days to renewal (4 Dec) | Triggers | Result |
|---|---|---|---|
| Annterra Pharma | 86 (28 Feb 2027) | Open P1 CS-10482; no executive meeting since 10 Sep 2026. Revenue at 85.3% isn't a trigger | **At risk** |
| Trey Research Hospitals | 58 (31 Jan 2027) | Open P2 CS-10477 (invoice pricing dispute) | At risk |
| Blue Lake Hospitals | 73 (15 Feb 2027) | YTD revenue 76% of target; no executive meeting since 20 Aug 2026 | At risk |
| Kristos Pharma | 208 (30 Jun 2027) | None (106% of target, meeting on 5 Nov 2026) | OK |
| Sabyn | 544 (31 May 2028) | None (92% of plan, meeting on 12 Nov 2026) | OK |

All other accounts are OK. Litware, Fabrikam, VanArsdel and Woodgrove also renew before April 2027 but have no triggers.

### Anchors (CANON section 4)

| Fact | Value in the data |
|---|---|
| Annterra YTD Jan–Nov 2026 | €18,600,000 (Caldenza 16.90M, Ostravir 1.70M) vs €21,800,000 = 85.3% |
| Annterra Q3 2026 | €5,190,000 vs €6,510,000 (80%); OTIF Jul 98.9, Aug 97.6, Sep 85.8 → Q3 94.1% (monthly average and order-weighted) |
| Annterra FY25 | €21,300,000, Caldenza only |
| Annterra contract | ANP-MSA-2024-01: start 1 Mar 2024, renewal 28 Feb 2027, prices fixed to 31 Dec 2027, 3% rebate at €20M, OTIF SLA 98%; annual value €21.0M (current Schedule A, so the €24.0M/yr renewal is a lift) |
| CS-10482 | Annterra, P1, Open, opened 18 Nov 2026, Daisy Phillips, €212,000 claimed |
| Pipeline | OPP-2207 (Negotiation, €24.0M/yr, 60%, 28 Feb 2027); OPP-2231 (Proposal, €3.2M/yr, 40%, 31 Mar 2027); OPP-2219 Kristos (Qualification, €2.1M/yr, 25%, 30 Apr 2027) |
| Kristos | €8.70M vs €8.20M (106%); monthly OTIF within 98.5–99.3%; one closed P3 case; KRS-DA-2025-03, renewal 30 Jun 2027 |
| Sabyn | Ostravir €1.10M vs €1.20M plan (Jun–Nov); SBN-CPA-2026-01 to 31 May 2028 |
| Portfolio | Caldenza is 78.0% of Jan–Nov 2026 revenue (€113.2M in total); Ostravir only from June 2026; no Onvexa revenue or opportunities |

### Data notes

- Kristos revenue starts in July 2025 (its distribution agreement started on 1 Jul 2025). Woodgrove starts in April 2025. Tailspin, Lucerne and Fourth Street are clinic groups that buy only Ostravir, from mid-2026.
- Tiers and sponsors follow the *Caldova Selling Method*: Annterra, Wide World and Contoso are Strategic (sponsor Cassandra Dunn); Sabyn is the only Partner (sponsor = agreement owner Kian Lambert); all others are Growth, with no named sponsor. Executive meetings are logged for every account, so the at-risk rule can always be evaluated.
- Lamna Healthcare and Northwind Health are distributors, matching the Foundry IQ case studies (Lamna's VMI went live on 1 Mar 2025; Northwind listed Ostravir in June 2026).
- Monthly figures not fixed by the canon (all accounts except Annterra and Sabyn, and Kristos's monthly split) are plausible filler. Totals that the canon states are exact.
- Ostravir volumes for the other accounts are scaled so that Caldenza is about 78% of FY26 revenue, as CANON section 1 says.
- The last executive meetings for Kristos (5 Nov 2026) and Sabyn (12 Nov 2026) exist only in the data; no calendar items are implied.

## Deploy the semantic model

### (a) Fabric REST: create the model with definition parts (scripted)

`scripts/load_fabric.py --semantic-model` does this:

1. Waits for the lakehouse SQL analytics endpoint, then calls `POST /v1/workspaces/{ws}/sqlEndpoints/{id}/refreshMetadata` so the new tables are visible.
2. Reads `data/model/tmdl/`, checks that its measures match `measures.dax`, and fills in `expressions.tmdl`:
   - **Default, `--direct-lake sql`:** `Sql.Database("<SQL endpoint connection string>", "<SQL endpoint id>")`, with `schemaName: dbo` on every partition. Workspace Viewers can query it with single sign-on.
   - **`--direct-lake onelake`:** `AzureStorage.DataLake("https://onelake.dfs.fabric.microsoft.com/<workspace id>/<lakehouse id>", [HierarchicalNavigation = true])`, with `schemaName` removed (the lakehouse has no schemas).
3. Reads each table's Delta log from OneLake and aligns the TMDL column `dataType` values with the types Load Table produced (`--no-type-sync` turns this off).
4. Sends the parts below, base64-encoded with `payloadType: InlineBase64`, to `POST /v1/workspaces/{ws}/semanticModels` with `{"displayName": "Caldova Commercial", "definition": {"format": "TMDL", "parts": [...]}}`. If the model already exists it calls `POST .../semanticModels/{id}/updateDefinition` instead. Both are long-running operations, and the script polls them.
5. Requests a refresh (Direct Lake framing) and runs a DAX check through the Power BI `executeQueries` API: Annterra €18.6M vs €21.8M and "At risk"; Kristos and Sabyn "OK".

| Part path | File |
|---|---|
| `definition.pbism` | `tmdl/definition.pbism` |
| `definition/database.tmdl` | Compatibility level 1604 |
| `definition/model.tmdl` | Culture en-US, table order |
| `definition/expressions.tmdl` | `DatabaseQuery`, the Direct Lake source (placeholders filled at deploy time) |
| `definition/relationships.tmdl` | The seven relationships |
| `definition/tables/<table>.tmdl` | Columns, measures and the `directLake` entity partition for each table |

### (b) Fallback: build the model in the web UI, then paste the measures

Use this if the REST definition is rejected.

1. Run `load_fabric.py` without `--semantic-model` so the seven tables exist.
2. In the workspace **Caldova Sales Data**, open the lakehouse **CaldovaCommercial**, switch to its **SQL analytics endpoint** and select **New semantic model**. Choose **Direct Lake on SQL**, name it **Caldova Commercial**, select all seven tables and confirm. (Creating it from the lakehouse or the OneLake catalog gives Direct Lake on OneLake instead; see Permissions.)
3. Select **Open data model** and create the seven relationships from the star-schema table above: drag `account_id` from each fact table onto `accounts[account_id]`, and `product_id` from `revenue_monthly` and `opportunities` onto `products[product_id]`. Use many-to-one with single-direction filtering.
4. Open the **DAX query view**, paste all of `measures.dax`, select **Run** and check the per-account result, then select **Update model with changes** to add the measures to their tables.
5. Set the format strings from the Measures table, and optionally the column descriptions from the TMDL files.

A scripted variant of the first two steps is `load_fabric.py --semantic-model --model-source tables`. It creates a tables-only model from the OneLake table URLs (`creationPayload.oneLakeTables`), which is Direct Lake on OneLake; then continue from step 3.

## Permissions

- `--grant` adds the listed people (display names, UPNs or object IDs) as workspace **Viewers**. Viewers can read the model, and with Direct Lake on SQL and single sign-on they can also read the data through the SQL analytics endpoint.
- **Direct Lake on OneLake** needs more: Viewers don't have OneLake *ReadAll*, so either share the lakehouse with "Read all data", add them to a OneLake security role, or bind the model to a fixed-identity cloud connection.
- `--build-permission` also gives Read and Build on the model (Power BI `datasets/{id}/users`, `ReadExplore`), which DAX queries and some Copilot experiences need.
- The model has no row-level security. Anyone who can read it sees every account, including Annterra. The plugin spec accepts this: every seller sees the shared figures, so in the confidentiality beat Kian Lambert may see Annterra numbers, but no plan, contract, emails or meetings. Row-level security by account owner is an optional stretch.

## Verify at run time

These can't be tested locally and need checking on the first real run:

1. **Load Table type inference.** The CSVs use ISO dates, whole numbers and decimals so that inference gives date, int or long, and double columns. The loader logs any difference and adapts the TMDL types. If a date column loads as text, the date-based measures (Revenue YTD, Days to Renewal, Days Since Exec Meeting, At-Risk Renewal) fail. See "If dates load as text" below.
2. **Lakehouse without schemas.** The Load Table API rejects schema-enabled lakehouses (`UnsupportedOperationForSchemasEnabledLakehouse`). The script creates the lakehouse without schemas; if an existing one has schemas it falls back to the beta schema-scoped endpoint. Recreating the lakehouse is the cleaner fix.
3. **SQL endpoint sync.** New tables can take a minute or two to appear in the SQL analytics endpoint. If model creation reports missing tables, rerun with `--skip-upload --skip-load --semantic-model`.
4. **Direct Lake TMDL is best effort.** It's hand-written: compatibility level 1604, `definition.pbism` version 5.0, `entity` partitions with `mode: directLake`, measure descriptions as `///` comments. If the service rejects it, read the error, then use fallback (b).
5. **Framing.** A new Direct Lake model may need one refresh before it answers queries. The script requests it; you can also select **Refresh** on the model.
6. **Verification query.** `executeQueries` needs the tenant setting *Dataset Execute Queries REST API*. If it's off, the script only warns.
7. **Capacity.** The capacity in `FABRIC_CAPACITY` must be **Active** (resume it if paused) and you must be allowed to assign workspaces to it.
8. **Data residency.** The default OneLake endpoint is global. For Sweden Central, pass `--onelake-endpoint https://swedencentral-onelake.dfs.fabric.microsoft.com`.
9. **Dates.** The data is a snapshot at 30 Nov 2026, so YTD means Jan–Nov 2026. The at-risk results above hold for any "today" from 30 Nov 2026 to 24 Jan 2027; after that, ageing executive-meeting dates start adding accounts.

### If dates load as text

Run this in a Fabric notebook attached to `CaldovaCommercial`, then rerun `load_fabric.py --skip-upload --skip-load --semantic-model`:

```python
from pyspark.sql import functions as F

date_columns = {
    "accounts": ["last_exec_meeting_date"], "products": ["launch_date"], "opportunities": ["close_date"],
    "revenue_monthly": ["month"], "contracts": ["start_date", "renewal_date", "price_protected_until"],
    "service_cases": ["opened_date", "closed_date"], "delivery_performance": ["month"],
}
for table, columns in date_columns.items():
    df = spark.read.table(table)
    for column in columns:
        df = df.withColumn(column, F.to_date(column))
    df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table)
```

### Optional: AI instructions for the model

If Fabric IQ or Copilot answers drift, add this under **Prep data for AI** on the model:

> Data is fictional and runs to 30 Nov 2026; the fiscal year is the calendar year. For revenue against target use % of Target, which is year-to-date against the pro-rata target. Use At-Risk Renewal for renewal risk: at risk means the renewal is within 90 days and there's an open P1 or P2 case, YTD revenue is below 80% of the pro-rata target, or there's been no executive-sponsor meeting in 60 days. Probability is a fraction. Amounts are in euros.
