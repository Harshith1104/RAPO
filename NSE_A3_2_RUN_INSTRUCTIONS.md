# NSE A3.2 Arch Linux Run Instructions

## Dependencies and build

```bash
sudo pacman -S --needed gcc cmake ninja zlib openssl
cmake -S hft_engine -B hft_engine/build -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build hft_engine/build -j
ctest --test-dir hft_engine/build --output-on-failure
```

## Authorized data layout

Keep raw licensed files outside Git. The application creates the managed layout
under `hft_engine/data/`, which is ignored by `.gitignore`.

Expected names should contain `Orders` or `Trades` and a date in YYYYMMDD or
DDMMYYYY form. Plain `.txt`/`.dat` and `.gz` variants are supported. For provider
files with placeholder names, supply `--default-date` explicitly.

Optional checksum sidecars use `FILE.sha256` or `FILE.md5`, containing the digest
as the first token. Add an empty `YYYYMMDD.complete` marker only when session
completeness has been established from authorized metadata; do not use it merely
because parsing completed.

## Catalogue the official sample

```bash
./hft_engine/build/nse_dataset_catalogue \
  --input "/tmp/nse-cm-sample/CM segment" \
  --managed-root hft_engine/data \
  --export-root . \
  --default-date 20240410 \
  --provider "NSE Data & Analytics Limited" \
  --product "Official CM Order & Trade Sample" \
  --provenance "https://www.nseindia.com/static/market-data/eod-historical-data-subscription"
```

Do not provide `--license-id` unless a real agreement supplies one. Missing
metadata is written as JSON `null`.

## Multi-day input and expected sessions

```bash
./hft_engine/build-release/nse_dataset_catalogue \
  --input /secure/licensed/nse-cm \
  --managed-root hft_engine/data \
  --export-root research_catalogue \
  --provider "provider legal name" \
  --product "exact contracted product" \
  --license-id "agreement identifier" \
  --provenance "provider delivery reference" \
  --expected-date 20261019 \
  --expected-date 20261020
```

Repeat `--expected-date` only from an authorized trading-session calendar. A
missing expected date rejects the resulting catalogue entries until resolved.

## Qualified replay selection

```bash
./hft_engine/build-release/nse_dataset_catalogue \
  --input /secure/licensed/nse-cm \
  --managed-root hft_engine/data \
  --export-root research_catalogue \
  --provider "provider legal name" \
  --product "exact contracted product" \
  --replay-qualified \
  --symbol RELIANCE --series EQ \
  --date-from 20261001 --date-to 20261020
```

The pipeline silently broadens nothing: only catalogue entries explicitly
permitted for execution can replay. The current official sample yields zero
qualified replays.

## Sanitizers

```bash
cmake -S hft_engine -B hft_engine/build-asan -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_CXX_FLAGS="-fsanitize=address -fno-omit-frame-pointer" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=address"
cmake --build hft_engine/build-asan -j
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 \
  ctest --test-dir hft_engine/build-asan --output-on-failure

cmake -S hft_engine -B hft_engine/build-ubsan -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_CXX_FLAGS="-fsanitize=undefined -fno-omit-frame-pointer" \
  -DCMAKE_EXE_LINKER_FLAGS="-fsanitize=undefined"
cmake --build hft_engine/build-ubsan -j
UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
  ctest --test-dir hft_engine/build-ubsan --output-on-failure
```
