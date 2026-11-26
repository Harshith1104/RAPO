# AX1 — Feature definitions and cutoff proofs

All features are stamped at information session s and shifted to decision t=s+1. Calendar completeness, observed availability and supported historical source intervals must qualify before model construction. `available_before`requires an aware completed-session bound≤availability<decision; missing/naive/future timestamps reject. Dates alone are not timestamps. Exact historical special-session completion support cannot be invented from a current ordinary-session clock.

Sector momentum 20 is stock compound 20-return minus the mean compound 20-return of other qualified same-sector names. Sector reversal 3 is the negative analogous 3-session difference. Strength divides the 20-relative feature by own 20-session volatility. At least 3 other peers are required. Effective-dated sector assignments must have been available at the cutoff, source-bound and unambiguous. No present-day classification, company-name guess or market fallback supplies missing sectors.

Volume surprise at s is log(actual volume_s) minus the median log volume over s−20…s−1. The current value is excluded from its own baseline. All 21 slots must contain actual positive integer volumes with explicit boolean unit/identity/action compatibility. An action/unit break or missing source resets the normalization span; string/integer truthiness cannot authorize a window. Interaction is surprise times the last completed-session price return. No turnover/price-derived substitute volume, global normalization or future filling is used.

Pure feature functions are tested on synthetic panels. AX1 historical feature experiments were not executed:current evidence fails before these functions feed a real-data model. Structural-window counts are data-quality diagnostics only.
