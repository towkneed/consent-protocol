# Evaluating an implementation

Run the [root test command](../README.md). To compare another implementation,
use the same synthetic traces and compare ordered results. The Python suite
also probes the reference state machine directly. Report the tested version,
implementation revision, scope, failures, environment and untested controls.

| Requirement | Evidence in this release | Further evidence for a live evaluation |
| --- | --- | --- |
| CP-00 | Actor reversal in a synthetic trace | Hold authority and capability fixed. Exchange human and AI participants across host, operator and guest roles. Compare refusal, stopping effort and later access. |
| CP-01 | Assumed | Review disclosure, access and first activation independently. |
| CP-02 | Closure, silence, reopening | Verify no substitutions or repeated offers across sessions. |
| CP-03 | Separate grants, changed scope | Authenticate participants and inspect retention and historical access controls. |
| CP-04 | Revisions, budget, expiry | Race an actual stop against delivery, display and forwarding. |
| CP-05 | Stale stops and late completion | Verify cancellation, ambiguous outcomes and limits on recall. |
| CP-06 | Duplicate prevention in one trace | Restore an older backup, fence the former writer and prove closure survives restart. |
| CP-07 | Outside the executable profile | Measure access under load and after refusal. Examine challenges and dissent. |
| Plugin contract | Described only | Test each binding, failure mode, destination and command boundary. |

A precise report might say “Reference trace checks passed for the named
commit. Live operation was not tested.” Passing examples alone cannot
establish consent, safety or full conformance. This draft has no certification
authority. Network operators choosing to require compliance should publish
their test results, exceptions, review path and grounds for suspension.

## Proposed CP-08

Run `python3 -B -m unittest discover -s conformance -p test_continuation.py -v`
with Python 3.11+ on Linux. The [synthetic cases](test_continuation.py)
exercise scheduling, restart, withdrawal during lookup, collection
exhaustion, optional history, failed search and budget limits. The tests
mock external lookup. See [live review criteria](../specification/continuation.md).
No live activation, source quality or independent custody is verified.

For the [participant adapter](../reference-implementation/continuation/adapter.md)
run `python3 -B -m unittest discover -s conformance -p test_adapter.py -v`.
This exercises both fictional associations, bounded decisions, cancellation
during a choice, quota changes, stale replies, a separate CLI process,
and leaving the schedule empty. No inference endpoint is exercised.
