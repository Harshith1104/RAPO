# Read-only verification and retained tests

Run from `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated_revision/v1/finish.py --verify
```

This verifies the original preservation baseline, prior and new seals, exact source/config/evidence hashes, OFF/unapproved state and absent external registration target. It creates no files or collection jobs.

Exact executed focused test commands and XML hashes are in `test_receipt.json`;32 unique tests pass. Do not overwrite sealed receipts or rerun producer scripts into occupied versions. A future separately authorized scratch rerun must use a fresh directory and new XML filename beneath the new revision's scratch root. The proposed Rank publishing invocation is not a verification command and must not be executed without its separate explicit human authorization.

