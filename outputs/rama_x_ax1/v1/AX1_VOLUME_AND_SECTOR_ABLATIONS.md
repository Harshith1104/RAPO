# AX1 — Feature-block ablations

| Registered arm | Information relative to B2 | Market execution |
| --- | --- | --- |
| B2 | Original 15 features, matched refit | BLOCKED—PIT/action/identity/basis support |
| C1 | Add 3 dated-sector-relative features | BLOCKED—above plus historical sector mapping |
| C_VOLUME_ONLY | Add 2 actual-volume features | BLOCKED—above plus availability/unit continuity |
| C2 | Both blocks | BLOCKED—both dependencies |

There are **51804 structural volume windows** and 10/10 exact official sample matches. Neither establishes the required historical rolling-window availability or adjustment/identity chain. No volume predictor was fit and no volume-block ICwas generated. No sector relative predictor was fit. No proxy clusters, current sector labels or additional feature families were introduced after discovering the gap. All failed qualification entries remain in the registry as INCONCLUSIVE/BLOCKED, not silently omitted.
