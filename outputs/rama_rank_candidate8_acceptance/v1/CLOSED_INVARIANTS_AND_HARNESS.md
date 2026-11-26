# Previously closed invariants and harness reconciliation

The sealed 82-pass candidate8 result is verified against the current 91-code-file,
12-data-file and library-version binding. Exact case IDs appear in test_receipt.json.
The original six cases are late history at prediction/outcome, mixed action plus
same-symbol gap, batch invalidation, intent ACK truthfulness and initialization
window classification. All six are passing in that verified execution.

Inspected inheritance and retained cases cover: complete 20-session outcome plus
five-session censor deadline; missing January/special-session/deadline damage;
inclusive slots 179/180/181 with missed/invalid opportunities; atomic terminal retry,
post-freeze correction and the original first-126 prefix; old/new/transitive code
tampering, incomplete pins and version changes; and pending-to-censored transition.
The current fresh terminal-correction adversary also retains exactly one immutable
terminal event and suppresses current formal inference. These findings apply to
the checked cases and stable bound inputs, not every possible control interleaving.

The historical isolation conflict remains **B, incompatible audit-hook exception
semantics**. The old hook raises PermissionError before the OS can raise occupied-
exclusive-create FileExistsError, as preserved in the original failing trace.
The corrected hook still rejects every protected write; it emits the occupied-file
error itself. The unchanged AX1 assertion and distinct x/w/a/r+ protected-file
probe both pass freshly here. Original code/logs/harness are untouched and no
production defect is hidden by that correction. The new control-version failure
is an ordinary candidate8 failure and is not classified as harness or legacy.
