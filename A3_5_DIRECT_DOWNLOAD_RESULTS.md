# Direct acquisition — actual results

Downloaded **22 TejHQ Parquet originals plus one TickBytes CSV**, **178,098,206 bytes** total (178.10 decimal MB), well below2GB/source and3GB total. Seven annual NSE price partitions2017–2023, seven action partitions, seven adjusted-reference partitions and symbol history are retained unchanged. Source revision: `759c40cd31d2d78d77082581f94b260b898adbcc`. All22 Parquets match their published Hub LFS SHA256 and expected size; the CSV matches the captured Git blob identifier and its own SHA256. Complete paths, URLs and actual retrieval timestamps: `source_file_manifest.json`; checksums: `SHA256_MANIFEST.csv`.

The requested2023 file downloaded through `huggingface_hub.hf_hub_download`, not a filename inference: **13,504,094 bytes;503,785 rows;245 observed dates;2,313 symbols;445,186 EQ rows**. All15 five-stock/date comparisons for14–16June match OHLC, volume, series, symbol and ISIN. No original prices were altered to force agreement. Seven years contain3,058,587 raw rows on1,725 observed sessions. This is useful actual history, not complete session certification.

[TejHQ dataset](https://huggingface.co/datasets/tejhq/indian-markets) separately claims permission for its data, not just MIT pipeline code. Under the user's private-educational exploratory scope, public ungated access and that publisher grant support proceeding locally. Underlying exchange authority is not independently established; redistribution and commercial use are not established. This does not confer NSE certification. Originals/derived datasets are excluded by `research_data/free_sources/.gitignore`; nothing was published or committed. Only the missing Hub client and its dependencies were installed; exact versions are recorded.

All Hub transfers succeeded, so the documented public R2 fallback was unnecessary and not attempted. No paid/authenticated derived API, registration or credential request occurred.

One ordinary NSE RELIANCE CSV request for14–16June timed out after8seconds. Exact attempted URL/error are in `v1/official_csv_attempt.json`; no retry/cookie/session workaround followed. Manual route: [NSE security-wise archive](https://www.nseindia.com/report-detail/eq_security), Equity/RELIANCE/EQ, Custom14-Jun-2023–16-Jun-2023, Download CSV. Preserve original bytes and truthful source/download metadata. This failure did not block the successful Hub acquisition. Upstox was skipped: no authorized credential/retention configuration was available; no secrets were printed.

## Preserved originals

| Original file | Bytes | SHA256 |
| --- | --- | --- |
| nse/year=2023/nse_2023.parquet | 13504094 | b83d4a68ea1a8a8e5a277fccb5802c2535371c903a7dbc88bf6f0054c2f5e887 |
| nse/year=2017/nse_2017.parquet | 10249171 | 2f8f620f4087ca92085e2bf2e07761654e009b5f34c985dfdef6367bad7b0c59 |
| nse/year=2018/nse_2018.parquet | 10845690 | 5107b627a08681514aa2597a7798e756f27daf849960cb5ae4bae44c257c5f66 |
| nse/year=2019/nse_2019.parquet | 10551046 | 0f650f62021d4e95e1728b665c42940d3de58cae7f9d9c9cff85141ed96fcf29 |
| nse/year=2020/nse_2020.parquet | 11266451 | 082b50730767c7c316fccb3d849d0d2b29a1864fe0769307be7baaa3bd30397d |
| nse/year=2021/nse_2021.parquet | 11771642 | 3f5be5d8f684cd531786ebf95aa078642842572e17d83240073b45d79372b18d |
| nse/year=2022/nse_2022.parquet | 12803942 | 23c40086ca1936f86957708c092b4a3ca777735522030060f20770925b6f143e |
| actions/nse_2017.parquet | 51653 | c1e1488a354a5166589057ba7ed1dc7f229f64a30902ec969f32597511d1b6b0 |
| actions/nse_2018.parquet | 51795 | 9953b3b5319da9d99f92353012842db57c6316513d742d7dad718c84d5ab3161 |
| actions/nse_2019.parquet | 50508 | c152467c3c267273b7e405d045ac510f1ac73c3ed4197877a4d316013f7c1545 |
| actions/nse_2020.parquet | 53843 | 941dafa70805984c7461e3d1d9211251a62877071368bc1703282d7f0df0c668 |
| actions/nse_2021.parquet | 59464 | 6c7d443b92ebedeed037cd6f23007db914dcb97ab174abd8643cd75b01ac49f7 |
| actions/nse_2022.parquet | 63275 | a431230a1ec09dae175a74d620b9ce9837f31cab31249d9e5779b54ce8b89678 |
| actions/nse_2023.parquet | 65949 | e264caec99b439ec11a3a55833f00e6a10fcaa7fbc9dca5a1776b8b1860840c9 |
| prices_adjusted/nse_2017.parquet | 12243430 | 7d039bb18925ce827b09ad98b7fbc5732303399ec90c6a7fdd8e211288da8486 |
| prices_adjusted/nse_2018.parquet | 12706846 | b2cb72f84d11a930c548780e5ec42bbc079c826b42b43560cbabe963ba08c3e1 |
| prices_adjusted/nse_2019.parquet | 12731632 | f2ab1e487b30eaa05e385995e92a79e12361726ebfd8e0c057c2dd36d7ef72d7 |
| prices_adjusted/nse_2020.parquet | 13031577 | 37e924e9b20d0b0c62ab55665a311c3fddde8e95df74e14360ae593d90f4374a |
| prices_adjusted/nse_2021.parquet | 14233931 | 8628ac9a457eb334cb4601d70fe58df186be3f44d52d502bc5d65b2d032c7f4d |
| prices_adjusted/nse_2022.parquet | 15447146 | a8adb99b716faea2392f4ed2ceac021650ac1b8f659a2236090fc8572b72657e |
| prices_adjusted/nse_2023.parquet | 16225182 | 85cde409cb1016e4250e00c86b8ccd2d1af9fa42f839eee11b7223be7635e405 |
| symbol_history/nse.parquet | 73268 | 04045614d4936751cffb1f2f4d6bbf7ac8abf1dbfcf6440ccb18894b8637f6cd |
| TickBytes/NIFTY_FUT_sample.csv | 16671 | 57746ec23eb728d140dfca911cfdbe9f242897beb12fd5542803abb92545232f |


Current results: `outputs/nse_a3_5_direct/v2/`; acquired originals and initial inspection: `outputs/nse_a3_5_direct/v1/` and `research_data/free_sources/v1/`. Label: PROVISIONAL_FREE_SOURCE_EXPLORATORY_RESEARCH_NOT_CERTIFIED_PERFORMANCE. No execution, portfolio P&L, HMM activation or independent return certification.
