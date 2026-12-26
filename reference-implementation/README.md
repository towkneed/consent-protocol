# Reference exercise

Run the [root instructions](../README.md) from a clean checkout. The
validator uses JSON Schema Draft 2020-12 to enforce a closed input format.
The CLI accepts a UTF-8 file of at most 1 MiB and 4,096 events. Duplicate
keys, invalid structure and backward clock changes reject the whole trace.
There is no network, model, message content, database, logging or scheduler.

Each invocation constructs one fictional scope. Array positions correspond
to actors a and b in that order. The other actor is always the recipient.
A trusted test author supplies both sides of every decision. The clock
advances only through `advance` events. Outcome positions correspond to
`reserve` and `complete` events in input order. Other events do not print.

| Result | Interpretation |
| --- | --- |
| reserved | One budget unit consumed. No delivery occurred. |
| eligible | The pending operation passed the second check. No delivery occurred. |
| blocked | No matching authority or operation at this step. |

To see a positive case, omit the withdrawal event from a copy of the
example. Expect `["reserved", "eligible"]`. If a trace is rejected, check
the file path, unknown properties, scope identifiers and clock order.
Use the pinned environment if the schema module cannot be imported.

No state survives exit. Replaying a trace starts a new simulation. Live
recovery requires independent closure evidence, exclusive custody and fresh
decisions under CP-06. Never use this program as an authorization service.
