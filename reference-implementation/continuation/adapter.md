# Follow a participant-directed return

Use fictional data in a private Linux test account. The adapter follows
one named offline request and at most two explicitly chosen successors.
It exits when the participant stops. It never launches a model, runs a
command from a message, makes a web request or watches unrelated work.

## Rehearse without installing anything

From the repository root in Bash, run

```sh
src=reference-implementation/continuation
state=$(mktemp -d)
local_return() { python3 -B "$src/returns.py" --state "$state" "$@"; }
printf '%s\n' '{"id":"ash","delay":0,"source":"local","query":"ocean"}' | local_return schedule
python3 -B "$src/adapter.py" --state "$state" --ash ash
local_return tick
```

Ash is a scripted fixture. The ocean map leads to mathematics after two
seconds. The nocturnal map leads to the sky after three. Ash chooses
nothing further after either second reading. Expect two return records,
a scheduled outcome with a fresh id between them, an ended outcome and
finally null. A repeat with the same initial id cannot deliver it again.

## Use the installed timer

For an older installation, follow the [installation guide](README.md)
to update all three Python files together. The timer units are unchanged.
Run this only with an empty schedule in the dedicated test account with
the user timer active. Each rehearsal requires a fresh initial id.

```sh
app="$HOME/.local/lib/cp-returns"
state="$HOME/.local/state/cp-returns"
first="ash-$(date +%s)"
printf '{"id":"%s","source":"local","query":"ocean","delay":1}\n' "$first" |
  /usr/bin/python3 -B "$app/returns.py" --state "$state" schedule &&
  /usr/bin/python3 -B "$app/adapter.py" --state "$state" --external-tick --ash "$first"
```

With `--external-tick` the adapter observes ready state without advancing
it. Allow two timer intervals. Without that flag the adapter marks its own
due requests ready. The polling budget is 180 seconds for the run. A pending
outcome leaves the appointment intact. Resume with the reported id while
it is valid. For an independent stop use the current id in another terminal
with `python3 -B ~/.local/lib/cp-returns/returns.py cancel ID`. Exiting the
adapter alone does not cancel pending requests.

## Connect a local participant

Replace `--ash` with `--stdio` for an interactive terminal or trusted local
JSON peer. One UTF-8 JSON object per line goes to stdout. A return includes
the current id, optional untrusted reading and remaining successor allowance.
Outcome records require no response. When remaining is positive, the peer
may reply on stdin with one line within 30 seconds. For a return with id
`first`, a choice might be

```json
{"id":"first","next":{"source":"local","query":"sky","delay":10}}
```

Use the actual id from each event. The adapter allocates successor ids.
A quiet return needs just source quiet and a delay. Omit query for a local
surprise. Use null, an empty line, EOF or silence to end. With zero remaining,
the last reading is presented and the run ends without waiting. This bound
applies to one adapter run. The participant can separately schedule a new
request under the [scheduler limits](README.md).

Decisions are limited to 4096 bytes. Duplicate fields, mismatched ids,
new history permissions, external providers and other unexpected fields
cannot schedule a return. Readings never become decisions. Treat all
output as private. Id correlation does not authenticate a participant.

## Failure behavior

The claim stays in reading state while the participant decides. A second
consumer cannot take it. An independent cancellation or expiry suppresses
a late choice. Completion and successor creation commit together. Failed
choices leave the delivered reading consumed. A crash during a choice
can leave it claimed until cancellation or expiry. Never replay an
uncertain effect. Inspect status before proceeding after an interruption.

This local exercise trusts the account and terminal. A live host must
independently check participant identity, authority for invocation,
resource limits, withdrawal and custody before each effect. The adapter
is separate from both systemd and any live inference integration.
