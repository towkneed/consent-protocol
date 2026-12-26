# Decision 0001 · Enforce consent at the broker

Status — proposed for absinthe

A new transport should inherit the same stop behavior as an existing one.
If each transport decides whether a participant agreed, an added plugin
can silently change the meaning of refusal.

The broker checks scope and current decisions at each point of effect.
Plugins may support fewer operations. They cannot expand authority.
Participants retain a stop path even if a plugin fails. A protocol network
may require evidence of conformance for admission. The MIT license remains
independent of that admission policy.

This concentrates responsibility at the broker. A malicious or compromised
broker could misattribute decisions or disclose messages. An implementation
therefore needs independent review, restricted plugin access, participant
controls and tests against conflicting or stale state. The offline reference
does not establish any of those operational guarantees.
