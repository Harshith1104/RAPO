# Targeted evaluation snapshot repair

Candidate8 adds only research/safety_snapshot/ and this additive output namespace.
It subclasses the sealed candidate7 recorder, overrides revision binding/preflight
version metadata, and wraps direct evaluate. The prior writer, atomic storage,
calendar, lifecycle, correction propagation and scientific functions are reused
without edits. Candidate7 and all RAMA-X code/data/reports/rules remain unchanged.

Each direct evaluation identifies a chain-verified event prefix/head, protocol and
processing hashes, evaluation time, calendar/configuration binding, expected input
dependency fingerprint and actual pre-calculation byte observations. It returns a
snapshot ID and a content hash over the result. The optional receipt verifier also
checks a supplied ledger prefix against its recorded head/count/hash.

After calculation, source/control/code/data observations and the ledger head are
checked again. Changed or unavailable validation suppresses top-level and per-date
current metrics and formal inference and requires explicit retry. Initial read or
calculation failure raises a typed retry exception with no claimed business success.
There is no evaluation cache. Successful reads are always explicitly historical
as of their identified snapshot, even on a quiet ledger; there is no latest-head
CURRENT promise and no claim that nothing changes after the final observation.

Frozen terminal primary content remains byte-for-byte historical data, separately
labeled. Correction or unavailable validation cannot mutate/reopen that sample or
promote its archived statistics into current inference. No new evaluation event
is appended to either scratch or genuine ledgers.
