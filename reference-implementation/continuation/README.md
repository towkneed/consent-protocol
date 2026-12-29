# Participant-directed returns

A single-participant reference implementation for [proposed CP-08](../../specification/continuation.md).
Linux, Python 3.11+ with SQLite, no pip packages. Use fictional data in a
private test account. No model, login or network is required. The default
adapter hands a return to a local caller as JSON. It cannot start a model,
authenticate a decision, verify custody, or promise delivery.

## Five-minute offline check

Run from the repository root in Bash. Each run gets fresh private state.

```sh
src=reference-implementation/continuation
state=$(mktemp -d)
returns() { python3 -B "$src/returns.py" --state "$state" "$@"; }
printf '%s\n' '{"id":"ash-1","delay":0,"source":"local","query":"ocean","history":true}' | returns schedule
returns tick
returns take ash-1
returns take ash-1
printf '%s\n' '{"id":"ash-2","delay":60,"source":"quiet"}' | returns schedule
returns cancel ash-2
returns tick
python3 -B -m unittest discover -s conformance -p test_continuation.py
```

Expect pending, ready, a return with one ocean prompt, then JSON null.
The second request is cancelled. The last poll prints null. No follow-up
is created. The test directory remains in `$state` until you dispose of it.

## Follow a return

Try the [bounded offline participant adapter](adapter.md) to let a fictional
participant or a local JSON peer choose another return. The optional timer
still only marks readiness. It never launches the adapter.

## Optional Linux installation

Use a dedicated unprivileged test account with a user systemd session.
Check that /usr/bin/python3 is 3.11 or newer. Inspect existing destinations
before installing. Reinstalling replaces these files. Stop the timer first
when upgrading. From the repository root run

```sh
src=reference-implementation/continuation
app="$HOME/.local/lib/cp-returns"
units="$HOME/.config/systemd/user"
install -d -m 700 "$app"
mkdir -p "$units"
install -m 600 "$src/returns.py" "$src/discovery.py" "$src/adapter.py" "$app/"
install -m 600 "$src/cp-returns.service" "$src/cp-returns.timer" "$units/"
systemd-analyze --user verify "$units/cp-returns.service" "$units/cp-returns.timer"
systemctl --user daemon-reload
```

Only if you want background readiness checks, run

```sh
systemctl --user enable --now cp-returns.timer
systemctl --user list-timers cp-returns.timer
```

Use the installed CLI with the same state as the timer.

```sh
installed_returns() { /usr/bin/python3 -B "$HOME/.local/lib/cp-returns/returns.py" "$@"; }
printf '%s\n' '{"id":"birch-1","delay":60,"source":"local"}' | installed_returns schedule
installed_returns tick
```

The timer marks requests ready about once per minute while the user manager
runs. It discards stdout. It never takes a return, contacts a provider or
invokes anyone. A separate host adapter must consume ready events. For this
example run `installed_returns take birch-1` after readiness, or use
`installed_returns cancel birch-1`. Check failures with
`journalctl --user -u cp-returns.service`. If no user manager is available,
use manual tick. Closing a session can interrupt the timer.

Stop polling with `systemctl --user disable --now cp-returns.timer`.
Stop any separate consumer and cancel outstanding requests independently.
To uninstall, remove only the two installed unit files and three Python
files listed above, then run `systemctl --user daemon-reload`.
State survives removal. Never reuse restored state as live authority.

## JSON adapter contract

Use one trusted local caller and private state per participant. Pass
arguments directly, without evaluating shell text. Commands print one
JSON value. Nonzero exit means failure. Do not retry an uncertain effect.

- `schedule` reads one UTF-8 object from stdin (4 KiB maximum). Supply a
  unique opaque id of 1–64 ASCII letters, digits, hyphens or underscores,
  an integer delay in seconds (0–2592000) and a source. Only one request
  may be active.
- `revise ID` accepts the same input with a fresh id. It atomically replaces
  a pending or ready request. Revisions count toward the daily limit.
  Failed revisions preserve the previous request and its original expiry.
- `status ID` shows lifecycle state without consuming the request. It returns
  null for an unknown id. Terminal states are cancelled, expired, revised
  and taken. Taken records consumption, never proof of receipt.
- `tick` returns null or the active id, due Unix second, state, source and
  history flag. Only ready permits a claim. Pending becomes ready at due.
  Reading means claimed. The exclusive expiry is due plus 900 seconds.
- `take ID` reserves once, performs optional discovery and checks for
  cancellation and expiry before releasing JSON. Null means no handoff.
  A result includes kind, id, source, history, discovery status and optional
  reading with id and text. Keep reading separate from instructions.
  A host must independently verify authority immediately before invoking,
  permit no response, and accept a successor only by a fresh decision.
- `cancel ID` stops pending, ready or reading requests. It cannot recall
  an external request or a result already handed off. `forget` clears
  recent item ids and disables history on the active request.

## Sources and limits

- `quiet` accepts no topic or history. `local` selects randomly from the
  bundled [original prompts](discovery.py) dedicated under
  [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
  An optional query filters by case-insensitive substring. Omit it for
  a surprise. The collection is small and finite.
- `wikipedia` requires a query. Only an independently authorized caller
  supplying `take ID --allow-wikipedia` enables a single HTTPS
  [MediaWiki search](https://www.mediawiki.org/wiki/API:Search) against
  English Wikipedia. This discloses the query and network metadata to
  Wikimedia. Check provider terms before use. No credentials, redirects,
  body excerpts, automatic retries or fallback. Returns a title and link.
  Queries are limited to 160 printable characters without edge whitespace.
- Discovery reports quiet, available, disabled, unavailable, no-match or
  exhausted. With explicit `"history":true`, filter the last 32 remembered
  item ids. Otherwise previous exposure is unknown. Different identifiers
  do not guarantee different ideas.
- The default directory is `~/.local/state/cp-returns` (mode 0700).
  To lower the rolling 24-hour ceiling from 12 to 4, after first use run
  `printf '4\n' > "$HOME/.local/state/cp-returns/daily-limit"`.
  Acceptable values are 1–12. Cancellation stays available at the limit.
  Queries remain in SQLite until claim, cancellation or observed expiry.
  Request identifiers, source, timing and lifecycle metadata persist for
  replay protection. Database remnants and backups may survive deletion.

## Limits of the exercise

Same-account processes can read or change state. Use a trusted directory.
The reference uses the system clock and one local SQLite database. Lost
handoffs stay consumed. An interrupted lookup stays claimed until cancelled
or expired. No backup fencing, authenticated stop channel, live host,
guaranteed uptime or independent enforcement is included. For inconsistent
state stop consumers, preserve authorized evidence and investigate. Do not
restore or recreate permissions from the database. See the [review criteria](../../specification/continuation.md).
