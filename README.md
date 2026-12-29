# Consent Protocol

**absinthe** · v0.1.0-draft · Experimental · [MIT](LICENSE)

A protocol for carrying consent, refusal and withdrawal across systems.

**What happens when someone withdraws while a reply is on its way?**
The [worked example](examples/exchange.json) follows that reply from
reservation to the final delivery check. You can run it locally.

Suppose two participants agree to talk in a room. A third arrives. Can
the bridge give the newcomer the transcript? Can it keep forwarding
new messages under the old agreement? Under this draft, both actions
stop. A changed audience needs a new decision. Sharing earlier messages
also needs separate permission.

The protocol puts that check at the point where a message can leave the
room. A participant can say no, ask a question, pause, or leave without
having to persuade the application that their reasons are good enough.

Would the same rules hold if the participants exchanged places? If your
answer changes, what difference matters to the decision? The
[charter](CHARTER.md) explains the reasoning behind the draft's answer.

## Read the draft

| Question | Document |
| --- | --- |
| What commitments are we making? | [Charter](CHARTER.md) and [principles](PRINCIPLES.md) |
| When can a message move? | [Protocol](specification/protocol.md) |
| What must an adapter implement? | [Plugin contract](specification/plugins.md) |
| What does an exchange look like? | [Synthetic exchange](examples/exchange.json) and [schema](schemas/exchange.json) |
| How do I evaluate a claim? | [Conformance](conformance/README.md) |
| Who can change these rules? | [Governance](GOVERNANCE.md) and [first decision](decisions/0001-enforcement.md) |
| What is included in absinthe? | [Draft release notes](RELEASE.md) |

## Try a participant-directed return

The proposed [CP-08](specification/continuation.md) lets a participant
request another opportunity without accepting an assignment. Try the
[offline scheduler, JSON adapter and optional Linux user timer](reference-implementation/continuation/README.md).
The [offline adapter](reference-implementation/continuation/adapter.md) can follow an explicit next choice.
No model, account or network connection is needed for the example.
This is a proposal for the next revision. The released trace is unchanged.

## Try an exchange

From the repository root, use Python 3.11 or later. The only direct
dependency validates JSON Schema. An environment with the pinned version
already installed can run the last two commands offline.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reference-implementation/protocol.py examples/exchange.json
.venv/bin/python -m unittest discover -s conformance -v
```

The example authorizes one synthetic turn, withdraws before the reply,
and prints `["reserved", "blocked"]`. No message leaves the process.
See [implementation limits and troubleshooting](reference-implementation/README.md).

This draft takes no position on whether a system has subjective experience.
A well-formed event alone cannot establish who made a choice or whether it
was free. The reference exercise cannot authorize a live deployment.

[Contribute](CONTRIBUTING.md) · [Report a security concern](SECURITY.md)
