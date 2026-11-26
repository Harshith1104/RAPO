# Native strategy portfolio terminal implemented

Live Strategies is now a native React route in `QuantTerminal.tsx`, with a real AppShell navigation entry. The new composition serves the production React build rather than an older sealed HTML page with injected DOM scripts. Old API wrappers and their historical builds remain available unchanged. The active page contains no `.paper-bridge`, `.current-hmm`, `.current-markowitz` or operational DOM overlays.

Five workspaces share S1/S2 selection and source context: Portfolio overview, Strategy allocations, Rebalance preview, HMM research and RAMA-X research. The overview combines the actual authorized cash/holding with target donut/legend, portfolio valuation empty state, decision/session metrics, readiness and provider evidence. Allocation bars, exact admitted Ridge ranks/scores, filters, common-covariance risk, largest weight changes and target-distance visuals update with selection. Rebalance uses only the existing explicit preview endpoint. HMM and RAMA-X use hash-checked historical data, with current blockers and no current forecasts.

The visual system reuses QuantLab's Manrope, AppShell, navy surfaces, teal accents, icons, badges and panels. Dense data layouts, compact metric strip, responsive grids, scrollable tables, focus rings, reduced-motion behavior and precise empty states replace primary-screen diagnostic paragraphs. Technical hashes sit behind evidence disclosure. No chart simulates a price, return, NAV or P&L series.

Two existing frontend files were deliberately amended; eight new source/test files were added. `CHANGED_FILES.json` records exact hashes, and `original_sources/` preserves the previous two source files. No underlying account/order engine or frozen research specification changed.
