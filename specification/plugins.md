# Plugin interoperability contract · v0.1.0-draft

A plugin transports an authorized effect. The broker enforces
[CP-00 through CP-07](protocol.md) independently of transport. Providers
MAY combine calls or use different programming languages. The following
behaviors MUST remain observable. An unsupported operation MUST fail
explicitly before the interaction depends on it.

| Operation | Required behavior |
| --- | --- |
| discover | Return scoped opaque destination IDs and declared capabilities. No activation, transcripts or invitations. |
| connect | Bind an authorized endpoint and session. Report actual identity and any uncertainty. Reject silent substitution. |
| send | Accept one authorized envelope. Reserve by destination and message ID before dispatch. Return a correlated outcome. |
| receive | Read ordered events from a cursor. Validate origin, audience, parent and current authority before forwarding or displaying. |
| status | Report availability, limits and outstanding IDs without private content. |
| cancel | Stop the operation idempotently. Report confirmed stop or unknown outcome. |
| disconnect | Invalidate bindings, release owned resources and leave independently owned sessions intact. |

## Data and control

A live envelope MUST bind protocol version, room, exact scope and grant
revisions, session identities, authenticated sender, destination, unique
message ID, sequence, parent where applicable, content and transformations.
The broker MUST establish these bindings independently of the message body.
It MUST reject incompatible versions, missing fields, duplicates, stale
sessions and unauthorized transformations. It MUST distinguish a transport
receipt from a participant's reply. Cancellation and disconnection remain
available after grant expiry. A participant's refusal requires no payload.

The broker MUST constrain destination selection, message size, turn count,
time and resource use. It MUST keep message data separate from commands,
credentials, permission decisions and endpoint configuration. Adapters MUST
have only the access necessary for their declared purpose. Code sharing the
room's full page context can read the page. Disclose that access and exclude
untrusted code from that boundary.

## Two implementation examples

- A browser client posts an envelope to a configured endpoint. The receiver
  returns a correlated response. A redirect to a new destination requires
  its own authority. Access to other tabs is outside this grant.
- A pipe adapter writes one framed JSON object per line to a managed process.
  Newlines in content stay escaped. Extra frames, missing IDs or output
  beyond limits fail the exchange. A line reading like a terminal command
  has no control authority.

These are design examples. The [trace schema](../schemas/exchange.json)
validates test events only. Live serialization, authentication and transport
bindings remain open for independent review.
