# HFT Engine — Phases A1–A3.2

An independent C++20 synthetic central-limit-order-book and exchange simulator.
It does not replace or modify the repository's Python HMM portfolio engine.

Phase A2 adds a separate passive NSE Capital Market historical reconstruction
path. Historical executions are reconciled as observations and are never sent
through the synthetic matcher.

Phase A3.1 adds a separate, quality-gated hypothetical execution simulator,
point-in-time microstructure signals, and historical adapters for the fixed and
inventory-aware market makers. Its results are counterfactual research outputs,
not historical fills or profitability evidence.

Phase A3.2 adds deterministic multi-session discovery, integrity manifests,
non-destructive quarantine, resumable validation, per-instrument/session quality
catalogues, and qualified-only replay selection. Raw licensed data remain
external and Git-ignored.

## Arch Linux setup

```bash
sudo pacman -S --needed gcc cmake ninja gdb zlib openssl unzip
cmake -S hft_engine -B hft_engine/build -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build hft_engine/build -j
ctest --test-dir hft_engine/build --output-on-failure
./hft_engine/build/demo_exchange
```

NSE historical replay (repeat `--orders` and `--trades` for split streams):

```bash
unzip Sample_CMsegment.zip -d /tmp/nse-cm-sample
./hft_engine/build/nse_historical_replay \
  --orders "/tmp/nse-cm-sample/CM segment/CASH_Orders_DDMMYYYY.txt" \
  --trades "/tmp/nse-cm-sample/CM segment/CASH_Trades_DDMMYYYY.txt" \
  --date 20240410 --symbol b11NSETEST --series EQ \
  --output hft_engine/results/nse_a2/sample_20240410_b11NSETEST_EQ
```

Production NSE files use gzip and can be supplied directly. Add `--trimmed` for
the documented 68/82-byte CM trimmed format. Optional `--orders-md5` and
`--trades-md5` arguments validate hashes from NSE trigger metadata when one file
of each type is supplied. Raw licensed data should remain outside the repository.

Illustrative A3.1 comparison (three execution assumptions by two strategies):

```bash
./hft_engine/build-release/nse_a3_execution_replay \
  --orders "/tmp/nse-cm-sample/CM segment/CASH_Orders_DDMMYYYY.txt" \
  --trades "/tmp/nse-cm-sample/CM segment/CASH_Trades_DDMMYYYY.txt" \
  --date 20240410 --symbol b11NSETEST --series EQ \
  --output hft_engine/results/nse_a3_1/sample_20240410_b11NSETEST_EQ
```

The official sample is one incomplete session. The application labels its
outputs accordingly; the optimistic model is an upper-bound sensitivity only.

Dataset catalogue:

```bash
./hft_engine/build/nse_dataset_catalogue \
  --input "/tmp/nse-cm-sample/CM segment" \
  --managed-root hft_engine/data --export-root . \
  --default-date 20240410 \
  --provider "NSE Data & Analytics Limited" \
  --product "Official CM Order & Trade Sample"
```

See the repository-root `NSE_A3_2_RUN_INSTRUCTIONS.md` before ingesting any
licensed data. A successful parse does not qualify a session for execution.

Release benchmark:

```bash
cmake -S hft_engine -B hft_engine/build-release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release
cmake --build hft_engine/build-release -j
./hft_engine/build-release/orderbook_benchmark 500000
```

AddressSanitizer and UndefinedBehaviorSanitizer:

```bash
cmake -S hft_engine -B hft_engine/build-sanitize -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug -DHFT_ENABLE_SANITIZERS=ON
cmake --build hft_engine/build-sanitize -j
ctest --test-dir hft_engine/build-sanitize --output-on-failure
```

Prices, money, quantities, timestamps, and sequence numbers use integers.
`__int128` is used only as a checked-arithmetic intermediate supported by the
documented GCC/Clang toolchain; stored financial values remain signed 64-bit.

See [Architecture](docs/ARCHITECTURE.md),
[Execution realism](docs/EXECUTION_REALISM.md), and
[future interoperability](docs/INTEROPERABILITY.md).

