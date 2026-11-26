# B4.6 — official calendar reconciliation

The calendar corrections are documentary, not fitted to provider prices:

| Official CM circular | Published | Verified fact |
|---|---|---|
| [71775](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf) | 2025-12-12 | Base2026 CM holiday schedule |
| [72260](https://nsearchives.nseindia.com/content/circulars/CMTR72260.pdf) | 2026-01-12 | January15 CM holiday for municipal elections; amends71775 |
| [72349](https://nsearchives.nseindia.com/content/circulars/CMTR72349.pdf) | 2026-01-16 | February1 Sunday live CM session; normal market09:15–15:30IST |

The official PDFs were successfully inspected via the web reader. Raw-byte downloads timed out; `official/CMTR*.json` stores the fact representations and hashes, with original PDF SHA-256 explicitly null. The fact hash must not be mistaken for an original-document hash. Announcement dates are documented dates, not proof of our access at publication.

## Measured before/after

Before: all40 stocks lacked assumed January15, contained unexpected February1 and lacked October23. No stock had a fully discrepancy-free requested interval.

After: all7,920 bars align; all40 stocks have198 consecutive observed closes/197 raw close returns through October22. No provider bar occurs on January15. All40 have February1 observations. **No other provider-versus-reconciled-calendar date discrepancy exists inside the acquired interval.** The only remaining requested session missing for every stock is October23. The corrected request schedule contains199 sessions;198 were observed.

These are calendar-valid raw returns, not adjustment-qualified returns. No date was deleted to bridge a hole, no Sunday was automatically rejected, and no missing bar was synthesized. Raw observed-history continuity improved0→40; full model eligibility remained0.

The auxiliary vendor source has additional dates on January15, May1, May28, June26, September14 and October2, absent from the official/provider session sequence. It lacks February1; nine stocks also lack September7. Vendor coverage ends October16. All such offsets are recorded in `overlap_reconciliation.json`; vendor-only holiday records were not substituted for missing provider observations.

Future scheduled sessions are not elapsed observations. The original annual circular identifies November8 Muhurat trading but does not provide its timing. Future horizon expansion requires the relevant later session notice; no20-session outcome is scored or inferred from a weekday-only future calendar. Machine artifacts: `calendar.json`, `calendar_before_after.json` and the final qualification matrix.
