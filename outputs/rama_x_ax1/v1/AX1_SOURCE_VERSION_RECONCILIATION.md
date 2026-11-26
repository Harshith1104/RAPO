# AX1 — Current versus superseded quality tables

The current V2 ingress explicitly binds its V2 quality table: 69,320 rows, 1,733 sessions, 67,336 admitted flags and 320 missing source rows. These counts agree with the current return panel used by AX1.

The separately hashed V1 table has 67,338 admitted flags and 240 missing source rows under its superseded calendar. Its counts are retained as lineage diagnostics in supplemental_quality_inventory.json, not substituted for current qualification. No V1 flag was used for the structural-volume calculation or any model fitting. No market model was fitted. Current versus legacy source paths and hashes are explicit in current_quality_version_reconciliation.json.
