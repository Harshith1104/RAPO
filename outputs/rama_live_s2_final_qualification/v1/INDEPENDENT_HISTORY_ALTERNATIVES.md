# Direct official route selected; undocumented conversion abandoned

|Candidate|Evidence finding|Final use|
|---|---|---|
|Saved Upstox621-close HDFCBANK history|Stable observations;329earlier OHLCV differences consistent with bonus adjustment, but exact rounding/volume contract unqualified|Preserved comparison/provenance; earlier adjusted values are not consumed as raw|
|Direct NSE HDFCBANK/EQ export|Two identical621-session exports; independent raw anchor and all292post-bonus OHLCV matches; scoped identity/actions supported|Selected for the full HDFCBANK covariance history|
|Existing normalized local vendor|2May close766.125, quantity33,475,006; separate adjusted close733.591...; a column labeled raw/Close is not evidence of exchange-unadjusted prices|Not used as replacement or to fit a conversion|
|Existing local corporate-action parquet|In-window HDFCBANK records carry obsolete ISIN `INE040A01018`, whereas current scoped identity is `INE040A01034`|Contradiction retained; not a historical identity or action certificate|
|Archived exchange-derived2017–2023 panel|Stops29December2023, outside the required621-session current suffix|No old/new gap concatenation|
|Post-bonus-only segment|292observed closes, at most291returns before exclusions|Cannot independently satisfy600; no need to pretend it does|

The successful alternative is an independently sourced **raw** history; it does not declare incompatible provider values equivalent. Original files, hashes and rejected evidence remain preserved. No sixteenth stock or14-stock substitute was introduced. The request used one security and one necessary custom span, two normal repeat exports within a maximum-three-export bound, with no provider refetch or daily-market scraping. Source receipts and exact alternative file hashes are in `independent_history_alternatives.json`, `bounded_source_receipt.json` and `input_manifest.json`.

The [provider API documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) and limited official help pages reviewed did not provide the missing full-period cash-candle conversion contract. Chart-depth or chart-sampling guidance is not that contract. No outside provider confirmation or further speculative factor fitting is necessary for this S2 calculation because the admitted direct route bypasses conversion. Any later use of the earlier adjusted provider values would still need independently documented methodology and tolerances.
