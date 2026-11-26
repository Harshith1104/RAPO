# Non-executing registration preview

`proposed_inactive_registration_payload.json` and `external_record_preview_NOT_SUBMITTED.json` are exact copies of the previously reviewed proposals, sealed here with current copy hashes. They contain the accepted subject, parent relationship, complete pin sets, OFF configuration, evidence references and expected active-registry hash. No registration authority or actual registration date is supplied.

| Object | Preview |
| --- | --- |
| Accepted candidate code, model and scientific definitions | Retain unchanged |
| External processing history | Consider a new INACTIVE subject record only |
| Pinned active revision 4 registry | No edit |
| Scientific approval | Separate decision; absent |
| Source/passive and genuine authorization | Separate decisions; absent |
| Configuration | OFF/paused; null approval/start/review references |
| Genuine ledger and runtime | No change |

Before considering the external record, verify all subject/evidence hashes, accepted scope, parent/science equality, expected registry precondition, proposed inactive destination and approved registration mechanism. The expected active-registry SHA256 is `3e1a96de89ad5110635e9b3a17942c24d51e9eabe35f3bd3075619f18ebe76af`.

The preview command prints proposed differences without submitting anything. There is no ready-to-run registration or activation command because no authorized mutating mechanism exists. A future changed runtime closure needs its own identity, scoped tests and independent acceptance; this mission starts no new candidate sequence.
