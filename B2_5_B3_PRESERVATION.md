# B2.5 — B3 and research preservation

Read-only audit: `paper_trading/verify_b2_5_integrity.py`.
Evidence: `outputs/b2_5/v1/before.json` and `integrity.json`.

| Inventory | Result |
| --- | --- |
| Original pre-B0 protected files | 1,259/1,260 hash-identical; `.gitignore` is the sole known discrepancy |
| B3 sealed files | 74/76 identical; only authorized `QuantTerminal.tsx` and `TradingChart.tsx` redesign changes |
| Pre-redesign 104-file inventory | 99 identical; five authorized frontend changes, zero unexpected changes |
| Existing Python/frontend regression files | All unchanged |
| B3 backend, engine/migrations, provider/research adapters | All pre-redesign hashes unchanged |
| Previous B3 reports and output artifacts | All unchanged |

The other three existing frontend changes are `index.html`, `package.json` and
`package-lock.json`; new UI/CSS, QA scripts/tests and B2.5 artifacts are additions.
There is no Git repository; no reset/checkout/history operation was used.

## The known strict failure is still real

The immutable test `test_every_pre_b0_file_preserved` still fails because the
root `.gitignore` includes the user's needed `.env` exclusion. Expected old hash:
`3f67a50b515f2faaafd57ea96f30c2370a41c65a4656d4c35b6ec4b079128411`.
Current:
`60a7d47387e4bb3418cd9d1882aa2705d70e2cabf560993a6bf054ea63ebb355`.
Neither the rule, test nor historical manifests were changed to manufacture a
green gate. Full Python result remains 600 passed/1 failed, not 601 passed.

## Private configuration

No agent step opened `.env` contents, hashed it or included it in an inventory.
The existing backend legitimately loads its private settings during normal
authorized startup; this is not a new agent credential inspection. No token or
signed provider URL is exposed in frontend requests or artifacts.

Mode 0600, file size and inode match the baseline. The nanosecond timestamp's
exact integer comparison is false by 113 ns because the initial metadata passed
through JavaScript-number serialization above 2^53. The baseline is preserved;
the audit explicitly reports this precision limitation and agreement at
microsecond resolution. It does not assert a secret-content hash or independent
proof of unchanged private-file contents.

## Preserved behavior actually exercised

Genuine five-equity Upstox ticks appeared and changed in Firefox during an open
session. Desktop RELIANCE BUY5/SELL2, mobile BUY1/SELL1, integer fees, cash,
positions, balanced journal and restart persistence passed. Expired/disconnected
references blocked review. A separate synthetic account's browser trades did
not change the authorized ledger. B3's source normalization, fresh-quote/session
rules, exact-reference requote, idempotency and SQLite transactions remain
unchanged; existing adversarial tests still run.

The UI connects only to localhost; upstream credentials/connections remain
server-side. CORS allowed the intended local origin and rejected an external
origin. Research previews did not create orders. HMM remains ABSTAIN; no broker
endpoint, automatic strategy, HMM refit, MVO optimization, historical backtest,
new data acquisition or research-result rewrite was introduced. All test account
mutations used newly named isolated runtime databases, not the default ledger.
