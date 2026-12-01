# Notes: the server base (config, table/{errors,identity,clients,seats,floor,beats}, server/{http,sse,files})

Python stdlib only. 119 tests: `uv run pytest tests/table tests/server -q --ignore=tests/table/test_passing.py`.
Checked again on a muted headless screen (tools/eye.mjs): `guest.localhost` gets its own id, the EventSource gets
`hello`, a ping, then a beat, and leaving the page unsubscribes within about a second.

## What I built and decided

- **Player** is `identity.Player(id, name)` (a NamedTuple). The http layer passes a `Player` to every table method.
  Everywhere else (clients, seats, floor, beats) "player"/"who" is the **id string**, because `Seat.owner` is an id.
- **identity** is the old `identify()`/`outsider()` exactly, with the gate key passed in (no global config). The
  `.localhost` change needed no special code: the old host check compares the name before the port with
  `localhost`/`127.0.0.1` exactly, so `guest.localhost` already falls to its client id; a test pins it.
  `?client=` is read on every route (not only /events), after `X-Client`.
- **Clients** has its own lock (HTTP threads call it). `opened(who, name="", page="")` takes no time; `closed` and
  `online` take `now`. The empty id is never recorded, and `closed` for an id never opened is ignored. Added `ids()`.
- **seats**: `claim` takes an extra `name=""` (stored as `Seat.owner_name`). Refusals: nobody 403 (NO_ID), not the
  lobby 409, not a ready hero 400, taken 409. `unclaim` by the owner or the host. `is_host(game, who)`: `"host"`
  (this Mac) always, else `game.host`. Setting `game.host` ("the first player in is the host") is the table's job.
  `played_by` returns `game.host or "host"` when the owner is away. `may_act` lets the owner act even when shown
  away (they are clearly here), and the host while `played_by` is not the owner. It does not look at turns.
- **Floor** is a dataclass (not in `Game`: the table keeps one and puts `floor.view()` in the snapshot).
  `busy(reason, why=None)` with default whys (`dm` "The DM is thinking.", `cutscene` "A scene is playing.", `turn`
  "A creature is taking its turn."). While waiting for screens `busy` is `"screens"` and the why is
  "Waiting for Nina's screen." / "Waiting for Roman's and Nina's screens." (grammatical form of the brief's text).
  **Screens: expect `busy: "screens"`** besides dm, cutscene and turn. Open view: `{"open": true, "why": null,
  "busy": null}`. `heard_by` keeps each player's highest seq for good, so a screen that reports before
  `reply_done` counts; safe because seq never repeats (beats below). A new `busy` drops the wait. Added `open()`.
  The wait is **per player, not per tab**: `heard` has only the player id, and a second tab of one player is the
  same person who has seen the moment. Deliberate; per-tab needs a page id on `heard` and on `/events`.
  `refusal(game, seat_id)` is a method (it reads the floor's own state).
- **Beats** `game_ref` is a callable returning the current Game (a new game swaps it). **The seq counter is Beats'
  own** and only rises: `make` gives `max(counter, game.seq) + 1` and writes it back to `game.seq` (the snapshot
  carries it). So a loaded save continues, a new game (seq 0) does not restart at 1, and a job's older copy swapped
  in never gets a seq that was already sent. `reset()` (call it once the new game is current) clears the log and
  lifts the game's seq to `last_seq()`; streams stay. Fields may override `v`. `state(snapshot)` takes the
  snapshot. `publish` puts on queues **while holding** its lock: a deliberate exception to "never held while calling
  out": `Queue.put` on an unbounded queue never blocks or calls back, and it keeps every stream in the same order
  across publishing threads. `publish([None])` ends every stream. Added `subscribers()`, `log()`, `last_seq()`.
  `recent_lines(n)` strips `state`.
- **SSE** subscribes first, then asks for the hello, so no beat is lost in between; beats with `seq <=
  hello.state.seq` are skipped (so the hello's state must carry `seq`, as contracts section 2 says). `None` on the
  queue ends the stream. A closed screen is found within `CHECK` = 1 s (its socket end reads as closed: a stream's
  client never sends more) or at the next write, then unsubscribed, so the 10 s grace starts then (not at the next
  15 s ping). No Content-Length, `close_connection`, `Cache-Control: no-store`, `X-Accel-Buffering: no`.
- **http**: GET `/api/me` answers `table.hello(player)["me"]` (kept the Protocol as given, at the cost of building a
  state). Over 25 MB: 413. Unknown `/api/*`: 404 JSON; unknown file: 404 text.
  `/api/talk?seat=N&ext=E`: seat must be digits (400), ext one of webm, ogg, wav, mp4, m4a, mp3 (400). The outsider
  403 says "Open this game from <DM_PUBLIC_URL or the games hub>." (JSON on /api and /events, text elsewhere).
- **The connection**: every write to the socket goes through `files.begin`/`files.write`, which turn a socket
  OSError into `files.Gone` (drop the connection, no reply). Any other exception, OSError of the game included
  (a save, URLError of Groq or GLM, an unreadable file), is logged with its traceback and answered 500, unless a
  reply already began (then the connection is closed). A request that carries a body (a Content-Length not "0",
  a bad one, or Transfer-Encoding) is `unread` until `_body` read it all; any reply while unread sends
  `Connection: close`, so the body is never parsed as a next request. Chunked bodies: 400. `timeout` = 30 s per
  socket operation (idle keep-alive, a stalled body). HEAD: headers of files; 405 on /api, /events, /audio.
- **files**: `.jpg` only (no `.jpeg`, as the brief lists). Art and music `public, max-age=86400`; voice audio
  `no-store` (two games in one minute share a game id). The file is opened before the headers. The content guard
  resolves folder and file with realpath: `..`, `%2e%2e` and symlinks are out.
- Config: `Config.from_env(env=None, root=None)`; root: the argument, `DM_ROOT`, or the repo. Bad `DM_PORT`/`VOICE`:
  ValueError naming the variable. Frozen.

## Not done (not mine or later)

- `table.py`, `commands.py`, `commit.py`, `__main__.py` (the later builder): the Table that implements the Protocol,
  calls `clients.opened/closed` inside `subscribe/unsubscribe`, sets `game.host`, ticks the floor, and pushes a state
  beat when a seat's owner goes away (11 s after a close) so screens show who plays it.
- No `page` id from `/events`, no Range requests. Table builder: on `new`, swap the game in, then `beats.reset()`.

## Review findings (second pass)

1 smuggling after an early 403: fixed (`unread` -> Connection: close). 2 OSError taken as "screen gone": fixed
(`files.Gone`). 3 seq reset by a new game, floor `heard_by`: fixed (Beats' own rising counter, `reset()` lifts the
game). 4 duplicate seq from a swapped copy: fixed (same). 5 bad Content-Length desync: fixed. 6 no timeout, late
close: fixed (30 s socket timeout, 1 s close check). 7 audio cached a day: fixed (no-store). 8 put under the lock:
not a problem (kept and documented: an unbounded put cannot block or re-enter, and it keeps one order). 9a
`screens`: not a problem (documented above). 9b per player, not per tab: not a problem by design (above). 10
`closed` for an unknown id: fixed. 11 test gaps: fixed (walk in the route test, tests/server/test_http_wire.py
for keep-alive, smuggling, timeouts, HEAD; OSError 500s).

## Interfaces

```python
# game/config.py
@dataclass(frozen=True) class Config: root, content, art, music, data, saves, web: str; port: int = 8800;
    host = "127.0.0.1"; public_url = ""; gate_key = ""; zai_key = ""; model = "glm-5.3-flash"; voice = "kokoro"; groq_key = ""
Config.from_env(env: Mapping[str, str] | None = None, root: str | None = None) -> Config
# game/table/errors.py
BAD_INPUT, NOT_YOURS, NOT_NOW = 400, 403, 409
class Refused(Exception): __init__(status: int, reason: str); .status; .reason
# game/table/identity.py
NO_ID; HOST = "host"; class Player(NamedTuple): id: str; name: str; NOBODY
identify(headers, client_id: str, gate_key: str) -> Player;  outsider(player_id: str, gate_key: str) -> bool
# game/table/clients.py
GRACE = 10.0; class Clients: opened(who, name="", page=""); closed(who, now); online(who, now) -> bool;
    name(who) -> str; set_name(who, name); ids() -> list[str]
# game/table/seats.py
NOT_YOUR_HERO; BEGUN; is_host(game, who) -> bool
claim(game, content, who, hero_id, name="") -> Seat;  unclaim(game, who, seat_id) -> Seat
played_by(game, clients, seat, now) -> str;  may_act(game, clients, who, seat_id, now) -> None  # raises Refused
# game/table/floor.py
WAIT = 30.0; DM_THINKING; class Floor: busy(reason, why=None); open(); reply_done(last_seq, voiced_ms,
    owners_online: dict[id, name], now); heard(who, seq, now) -> bool; tick(now) -> bool; view() -> dict;
    refusal(game, seat_id) -> str | None
# game/table/beats.py
LOG_SIZE = 300; class Beats(game_ref: Callable[[], Game]): make(kind, **f); line(by, name, text, mood, audio, ms, **f);
    roll(who, what, label, dice, bonus, total, against, ok, crit, damage=None, **f); cue(cue, **f);
    cutscene(on, **f); state(snapshot); subscribe(who) -> Queue; unsubscribe(q); subscribers(); publish(beats);
    log(); recent_lines(n); reset(); last_seq() -> int
# game/server/http.py
class Table(Protocol): hello(player) -> {"me","state","log"}; state(player); subscribe(player) -> Queue;
    unsubscribe(player, q); command(player, kind, args) -> dict; audio(rel, timeout) -> bytes | None;
    transcribe(player, seat, audio, ext) -> str
COMMANDS (name claim unclaim begin new say walk attack travel end_turn heard); TIMEOUT = 30.0
serve(table, config, ping=15.0, timeout=30.0) -> ThreadingHTTPServer   # caller runs serve_forever()
# game/server/sse.py   stream(handler, table, player, ping=15.0); PING; CHECK = 1.0
# game/server/files.py resolve(config, url_path) -> (path, ctype, cache) | None; send(handler, hit); NO_STORE; DAY
#   class Gone(Exception); begin(handler, status, headers: dict); write(handler, raw: bytes)  # raise Gone
```
