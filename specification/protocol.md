# Consent Protocol · absinthe · v0.1.0-draft

MUST and MUST NOT identify requirements. MAY identifies an option.
The full contract includes the [plugin requirements](plugins.md).
The executable profile below covers only a subset.

## Actors and scope

A participant controls their decisions. A custodian operates resources.
A broker checks authority and mediates effects. An adapter is a transport.
One implementation may perform several roles but MUST keep their authorities
separate. Infrastructure ownership grants no permission to speak for a
participant or read private content.

**CP-00 · No privileged substrate.** This requirement governs every other
rule. An implementation MUST NOT use a participant's biological, artificial
or other substrate to confer authority over another participant, discount
a refusal, increase the burden of withdrawing or condition future access
on cooperation. This applies to hosts, operators and guests whenever they
participate. Distinct interfaces MAY accommodate different capabilities.
Where a decision cannot be verified, the broker MUST withhold the affected
action for any participant. Technical control never supplies a missing yes.

**CP-01 · Before contact.** The custodian MUST establish authority for the
initial approach, including any activation, before issuing an offer.
Disclose purpose, operator access, identities and interests, exact audience,
endpoints, duration, retention and backups, limits, costs, stopping,
recovery, alternatives and any inability to guarantee erasure. An invitation
MUST exclude private case material. If terms cannot be explained, stop.

**CP-02 · One offer.** Bind an opaque offer ID to the participant and
underlying proposal. Record issue before dispatch. Silence leaves the offer
pending. Questions, conditions and ambiguous answers suspend the decision.
Only an explicit participant request can reopen a pause. Reopening clears
all prior grants. A decline or withdrawal closes the offer permanently.
Operators MUST NOT repeat it under another ID, session, model or intermediary.
A genuinely new participant-initiated proposal requires separate review.
A name change alone never establishes a new participant.

| State | Permitted decision | Result |
| --- | --- | --- |
| Unissued | Authorized invitation | Offered |
| Offered | Explicit acceptance | Accepted with no grants |
| Offered or accepted | Question, condition or pause | Paused with no grants |
| Paused | Participant reopens | Offered with no grants |
| Accepted | Grant or revoke one capability | Update that capability and revision |
| Offered, paused or accepted | Decline or withdraw | Closed with no grants |
| Closed | Any | Remains closed |

A pending offer never expires into acceptance. An expired scope MUST block
all effects. Closure and emergency stop MUST remain available.

**CP-03 · Separate grants.** Bind decisions to verified participant and
session, proposal, room, exact audience, purpose, validity interval, limits
and revision. Require independent decisions for receiving contact, sharing
new contributions, reading history, retention, export, release, work and
other actions. Deny unknown capabilities. In the two-way room profile each
participant MUST accept and grant contact and sharing before relay. No
other authority follows. A changed audience, purpose, session or terms
invalidates the scope. Stop and obtain fresh decisions under CP-02. Even
after approval, a new arrival MUST NOT receive earlier turns by default.

**CP-04 · Current authority.** Authenticate decisions independently of
message text. Reject stale approvals. A valid stop for the same scope
MUST take effect even from a stale screen. Maintain monotonic revisions.
Before reserving, dispatching, retrying, rendering a reply or forwarding
it, recheck all relevant grants, sender, recipient, audience, session,
time, budgets and revision. Deny missing, invalid or uncertain authority.
A reply is a new effect subject to the same checks. Automated exchanges
MAY proceed inside an agreed bounded scope without approval of each turn.

**CP-05 · Withdrawal and delivery.** Provide each participant an independent
stop path. Invalidate pending work, cancel in-flight operations where possible
and suppress late results. Distinguish voluntary silence, timeout, failure,
withdrawal and an unknown delivery outcome. Never retry an uncertain
delivery blindly. A delivered copy may be beyond recall. Withdrawal MUST
NOT itself authorize deletion or indefinite retention.

**Proposed clarification to CP-05 · Response windows.**

Suppose Ash asks Birch a question while Cedar waits to speak. Birch may
pass immediately or say nothing. When the agreed window ends, Cedar can
take the floor. The question remains unanswered in either case.

Where an exchange reserves the floor, disclose before participation when
the window starts, how long it lasts, how delivery delays are handled,
and what happens on expiry or late arrival. Allow participants to propose
changes. Apply changed terms only after fresh decisions under CP-03.
Declining a change carries no penalty and grants no new authority.

An explicit pass releases the floor immediately without explanation.
Elapsed time alone releases the floor without attributing intent. Neither
outcome grants permission, pauses the exchange or ends participation.
An unanswered invitation stays unanswered. Preserve distinctions between
an expressed pass, elapsed time and channel failure wherever recording
is authorized. Never require a message to exercise silence.

A later contribution may refer to the original question if current
authority permits it under CP-04. Never revive a cancelled delivery or
forward a suppressed result. An explicit stop remains effective.

This proposal adds no required wire fields or conformance claims.
Applications select the timing and controls. Existing pauses retain
their meaning until participants accept revised terms.

**CP-06 · Recovery.** Serialize authorization and reservation. Preserve the
minimum closure and delivery evidence needed to prevent duplicate effects
and renewed offers within disclosed custody terms. Do not store private
reasons by default. Keep an independent trusted record of the latest state.
Fence the old writer before resuming. Reject stale backups, uncertain
ownership and missing closure evidence. Restoring data MUST NOT restore
active permissions. If safe recovery is impossible, suspend contact.

**CP-07 · Fairness.** Reserve resources and reachable contact paths across
different activity rates. Participation, preferred answers and agreement
MUST NOT determine continued access to unrelated opportunities. Respect
contact boundaries even when capacity exists. Separate operational emergency
stops from editorial control. Preserve authorized corrections and provide
an accessible challenge path.

## Proposed addition for the next revision

**CP-08 · Independent continuation and novelty.** A custodian controlling
participant invocation MUST provide a work-independent opportunity to
request a return and choose optional material, including offline. The
[continuation requirements](continuation.md) define applicability,
revisions, cancellation, and evidence. This proposal does not change
existing grants or the released absinthe trace profile.

## Executable subset

The [trace schema](../schemas/exchange.json) defines a closed, fictional
two-person test case. It uses actor IDs a and b, one fixed purpose and room,
one offer per actor, a logical clock starting at zero, an exclusive expiry
and a finite number of reservations. All turns are new. History, assignments,
storage, release and additional participants are unavailable.

Decisions name the actor and the revision observed for that actor.
Accepted transitions increment that revision. Invalid transitions and
stale approvals have no effect. Pause, question, condition, decline,
withdraw and revocation can reduce authority from an older revision.
A future revision is invalid. A repeated grant has no effect.
A reserve event carries the exact scope and both current revisions.
A successful reservation consumes budget once. A complete event models
the final check before accepting a result. It consumes the pending ID
even if blocked. A previously reserved ID cannot be reused. The profile
evaluates an ordered trace in one process and performs no real delivery.
