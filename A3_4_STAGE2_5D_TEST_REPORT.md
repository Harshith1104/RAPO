# Stage 2.5D executed validation

- python_tests: exit 0; 286 passed, 30 warnings in 102.99s (0:01:42)
- cpp_build: exit 0; 
- cpp_tests: exit 0; 100% tests passed out of 5

Protected original files unchanged: 758. SHA inventories include every earlier phase, immutable certification amendments, original archives, models/research output and C++ source (build/cache files excluded). Code/input/output hashes are in receipts.

New adversarial tests cover safe batch conflicts, duplicate keys/date coalescing, source hash changes/missing provenance, plain CSV reuse, corrupt archives, EQ selection, partial missing session clocks, corporate-action ratio differences, rejected certification and modified dataset versions. Existing 270 regressions retained. No synthetic test fixture enters the actual panel. No historical model/strategy/P&L run. Release build and all existing CTest targets execute; no C++ behavior edits or sanitizer claims.
