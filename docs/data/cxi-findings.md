# What we found in the CXI databases

Checked on 2026-12-30 against the local copy (`localhost\SQLEXPRESS`), reading only. The source documents are in `docs/cxi/`.

## The documents match the databases
* All 63 tables and 835 columns in `data-dictionary.md` exist, with the same types and row counts.
* All 56 example queries run. The checked figures match: 1,652 ATMs in December 2026, and 680,599 attempts, 633,049 approved and 47,550 declined in July 2026.
* `VW_ATM_PLACEMENT_MIX_KPI` and `VW_UT02_REGIONAL_BASELINE` do not exist. The dictionary says so too.

## What the chat must allow for
* **The 2026 transactions look generated.** `CXI_PDM.etl.usp_GEN_MOCK_TRX_EXTRACT` creates test transactions with a default decline rate of 7%. The rate is about 15.3% in every month of 2025 and about 7% in 2026, except 11% in May. A comparison of 2026 with 2025 shows an improvement that may not be real. To confirm with the CXI team.
* **Few ATMs have transactions.** 225 of 1,652. The others have no transaction data, which does not mean that they failed.
* **Dates end at different points.** The daily summary covers 2025-01-01 to 2026-07-31. Single transactions start on 2025-08-01. The ATM estate covers January 2024 to December 2026.
* **Support status can be wrong.** The example query for the chart "Platform Currency" shows all 1,652 ATMs as Supported, because the end date of the paid extension is empty. Their extended Windows support ended on 2026-10-13. "Support Runway" shows No cover, which fits that date.
* **No reasons for downtime.** `CXI_PDM.dbo.ATM_INCDT_ACTVY` is empty, so the chat cannot say why an ATM was down.
* **Regions.** There are 14, and one is called `Default`. Use the names from `VW_FLTR_REGION`, for example `Riyadh`, `Macca` and `Eastern`.
* **Speed.** Most example queries finish in under 3 seconds and the slowest took 7. Reading all 9.4 million single transactions took 14, so the chat should use the summary views.

## Access
* The `CXI_SEM` views read tables in `CXI_PDM`, and SQL Server does not pass rights between the two databases here. A login needs rights on the view and on every `CXI_PDM` table under it.
* No reporting view reads the card number table, `CXI_PDM.dbo.BNK_CARD_BIN`, so it is blocked for the chat.
