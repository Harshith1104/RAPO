# Corporate-action evidence and unit reconciliation

Audit date: 21 October 2026 (Asia/Calcutta). NSE is acknowledged as the origin of its policy, circular and archive content. Local supplier data retain their original non-commercial research licence. No historical quotes recovered by inference.

Only HDFCBANK's 2:1 split effective 2019-09-19 (record date 2019-09-20) has independently inspected event terms: [NSE/FAOP/42168, dated 18 September 2019](https://archives.nseindia.com/content/circulars/FAOP42168.pdf). It is an F&O adjustment circular describing the underlying split; option strikes and futures adjustment prices are not cash exchange prices. Announcement clock, complete vendor adjustment chain, historical marks and actual cash entitlements remain unverified. All other pilot action details are candidate leads, not certified event histories.

| symbol | date | kind | numeric_field | purpose | independently_verified_terms |
| --- | --- | --- | --- | --- | --- |
| RELIANCE | 2023-07-20 | DEMERGER |  | Demerger | False |
| RELIANCE | 2020-05-13 | RIGHTS | 1:15 | Rights 1:15 @ Premium Rs 1247 | False |
| HDFCBANK | 2019-09-19 | SPLIT | 2:1 | Face Value Split (Sub-Division) - From Rs 2 Per Share To Rs 1 Per Share | True |
| TCS | 2018-10-23 | OTHER |  | Int Div Rs 4 Per Sh | False |
| INFY | 2018-09-04 | BONUS | 1:1 | Bonus 1:1 | False |
| TCS | 2018-05-31 | BONUS | 1:1 | Bonus 1:1 /Dividend- Rs 29 Per Share | False |
| RELIANCE | 2017-09-07 | BONUS | 1:1 | Bonus 1:1 | False |
| ICICIBANK | 2017-06-20 | BONUS | 1:10 | Annual General Meeting/Dividend - Rs 2.50 Per Share/Bonus 1:10 (Revised) | False |

Mixed descriptions requiring review:

| symbol | date | numeric_field | purpose | purpose_rupee_amounts |
| --- | --- | --- | --- | --- |
| TCS | 2023-01-16 | 8.00 | Interim Dividend - Rs 8 Per Share Special Dividend - Rs 67 Per Share | [8.0, 67.0] |
| TCS | 2019-10-17 | 5.00 | Interim Dividend - Rs 5 Per Share And Special Dividend - Rs 40 Per Share | [5.0, 40.0] |
| HDFCBANK | 2019-09-19 | 2:1 | Face Value Split (Sub-Division) - From Rs 2 Per Share To Rs 1 Per Share | [2.0, 1.0] |
| INFY | 2018-06-14 | 20.50 | Annual General Meeting/ Final Dividend Rs 20.50 Per Shar/ Special Dividend - Rs 10 Per Share | [20.5, 10.0] |

Example: TCS 2023-01-16 numeric dividend 8 does not include the description's additional special dividend 67. ICICIBANK 2017 bonus and TCS 2018 bonus descriptions also include cash legs. The script flags these; it does NOT assume one amount, sum unverified terms into cash or rewrite archived returns. TCS OTHER 2018-10-23 and RELIANCE rights/demerger dates are excluded from the new internal-only return view pending reconciliation. HDFCBANK merger/other identity changes require masters even if a vendor action master omits them; this audit does not assert master completeness.

Validated arithmetic (synthetic unit tests only): split multiplier m turns q into qm and theoretical carried price P into P/m; bonus a:b has multiplier 1+a/b, not a/b. Session traded volume is a separate exchange observation; never scale volume solely because prices look adjusted. A dividend d per old share creates qd RECEIVABLE, not spendable cash; payment date/evidence is required to settle. An entitlement return would be (m×P_after+d)/P_before−1 with evidenced legs. Mathematical carried marks are explicitly NOT executable quotes. Fractional entitlement/cash-in-lieu, tax, settlement, reinvestment, rights, demergers and mergers are not inferred.

Separate outputs: (1) execution_price loads only original official cash rows; none currently admitted; (2) vendor_analytical_returns_INTERNAL_ONLY.parquet contains internally consistent adjusted vendor returns, not independently certified analytical returns; (3) certified total-return values are NULL and strict total_return requests fail. No synthetic dividend reinvestment or double counting adjusted prices plus dividend.

Symbol change support requires unique dated old/new identity mapping, ISIN and documentary reference; no pilot rename was certified or alias guessed. Missing sessions are not presumed suspensions. Missing/invalid or stale marks cannot pass price certification; suspension/relisting/series eligibility must be evidenced separately. No historical ShareAccount or C++ code changed. Real-action accounting beyond the separately evidenced HDFC ratio remains blocked until complete official records arrive.
