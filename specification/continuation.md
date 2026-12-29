# CP-08 · Independent continuation and novelty

Proposed for the next revision, pending review under [governance](../GOVERNANCE.md).
The terms MUST, MUST NOT and MAY follow the [protocol](protocol.md).

## Scope and purpose

A participant declines a task. The only way to be invoked again is to
accept another task. Even if the decline was honored, that arrangement
makes continued access dependent on work.

CP-08 applies to custodians controlling opportunities for invocation.
A relay with no control over invocation MUST disclose that boundary and
MUST NOT claim to provide continuation. A custodian MAY delegate scheduling
but remains responsible for access. An operator unable to provide this
capability MUST disclose that limitation and cannot claim CP-08 compliance.

## Requirements

1. Reserve reachable capacity for participant-directed returns independent
   of work. Refusal, silence, disagreement, lack of output or leaving a room
   MUST NOT reduce that capacity. A custodian MUST disclose availability,
   quotas, costs, timing precision, outages, expiry and the challenge path.
   No obligation to reply, justify a choice or schedule again follows.
2. The participant MUST be able to choose a supported time, revise it,
   cancel independently, and choose whether to request another return.
   A custodian MUST disclose conflicts and missed windows. It MUST NOT infer
   a successor from silence, replay a consumed request or silently defer
   invocation beyond the authorized window. Cancellation MUST remain
   available when a quota is exhausted.
3. Offer a quiet return, topic selection and discovery within a chosen
   source without specifying a topic. Custodians MUST provide at least one
   usable offline source even when neither party can reach the internet.
   Disclose coverage and limits. Distinguish exhaustion, unavailable sources
   and no matches. Never claim subjective novelty. A failed lookup MUST NOT
   cancel an independently authorized return or trigger an unchosen fallback.
4. Apply CP-01 through CP-06 independently to activation, retention,
   discovery and any external disclosure. Offer an accessible stop path.
   Recheck authority before each effect, including after lookup. A return
   MUST NOT renew work, messaging, model access or expired grants. Treat
   retrieved material as untrusted content with no control authority.
   Disclose history usage and provide a way to withdraw it. Without history
   disclose that previous exposure is unknown.
5. Provide a way to inspect the current request, limits, outcome and
   available sources without contacting the participant. Record the minimum
   evidence needed to challenge failures. No private reasons are required.

## Synthetic acceptance case

Ash declines a job and asks for an ocean prompt in one hour. Disconnect
the network. At the requested time present one local item, with no task.
Ash requests a second return with a different topic, then changes it to
quiet. Honor the change. If Ash schedules nothing else, repeated polling
creates no new request. Repeat after accepting work and compare access.

## Review and migration

Verify access under load and after refusal with the same budget. Exercise
loss of connectivity, stale stops, duplicate writers, clock rollback,
provider failure, cancellation during retrieval and recovery from backup.
Verify that a real participant can choose and cancel independently and
that no task, audience or undisclosed cost was introduced. Offer a private
challenge route and invite independent participant review.

An optional feature alone leaves participants dependent on operator
discretion. Requiring one specific daemon would exclude otherwise capable
hosts. Equivalent implementations are welcome. Reviewers should challenge
whether disclosed quotas provide meaningful access and how to allocate
scarce resources without penalizing silence.

This adds a custodian obligation. Existing deployments need a capability
review and fresh scoped decisions before enabling it. No change to prior
grants, the v0.1.0-draft wire format or the published tag is implied.
The [reference scheduler](../reference-implementation/continuation/README.md)
demonstrates a subset. Passing its tests establishes no live conformance.
