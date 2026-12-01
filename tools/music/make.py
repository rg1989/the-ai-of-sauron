"""`make <world> [<id>...] --yes "<words>" --cap $<dollars> [--again] [--job <name>]`: one Lyria call a track of the
sheet made from words (tools/music/lyria.py, the old game's call), filed at music/<folder>/<id>.mp3. Without ids:
every such track not made yet. A track the sheet takes `from` the archive is never sent (adopt it, free).

The money rules are the figure tool's (tools/figures/money.py): no call without the owner's words and a cap in
dollars; a line in the spend file before each call and its real after (tools/figures/ledger.py, a table headed
"### tools.music: <job> (<cap>)"); the purse stops a call that would pass the cap; a made track is never made again;
one try a track, and a second (a failed try, or --again on a made track) needs --again and words other than those of
the try before. --again on a made track sets the old file aside as <id>.mp3.old<n>, out of the library.

    run_make(deps, world, ids, yes, cap, again, job) -> exit code (1 when a track stopped; the others went on)
"""

from tools.figures import ledger
from tools.figures.money import Cap, Purse, Refused, consent, second_try
from tools.figures.prices import dollars
from tools.figures.stop import Stop
from tools.music import lyria, sheet_file
from tools.music import tries as tries_file

TOOL = "tools.music"


def run_make(deps, world: str, ids: list[str], yes, cap, again: bool, job: str) -> int:
    consent(yes, cap)
    limit = Cap.parse(cap)
    if not limit.dollars:
        raise Refused(f"A track's cap is in dollars (--cap '$0.80'), not {limit.text}. Nothing was sent.")
    sheet = sheet_file.load(deps.roots, world)
    tracks = _made_from_words(sheet_file.pick(sheet, ids), ids)
    key = deps.env.get("GEMINI_API_KEY", "")
    if not key:
        raise Refused("GEMINI_API_KEY is not set. Nothing was sent.")
    todo = [t for t in tracks if again or not sheet_file.made_file(deps.roots, t).is_file()]
    deps.say(f"This run: {len(todo)} tracks, about {dollars(len(todo) * lyria.PRICE_USD)}; the cap is {limit.text}.")
    run = {"deps": deps, "sheet": sheet, "purse": Purse(limit.amount, "dollars"), "yes": yes, "again": again}
    run.update(key=key, job=f"{job} ({limit.text})")
    code = 0
    for track in tracks:
        try:
            _make_one(run, track)
        except Stop as stop:
            deps.say(str(stop))
            code = 1
    deps.say(f"This run spent about {dollars(run['purse'].spent)} (cap {limit.text}).")
    return code


def _made_from_words(tracks, ids):
    adopted = [t.id for t in tracks if t.source]
    if ids and adopted:
        raise Refused(f"{', '.join(adopted)}: taken from the archive: adopt it (free). Nothing was sent.")
    return [t for t in tracks if not t.source]


def _make_one(run: dict, track) -> None:
    deps = run["deps"]
    world = run["sheet"].world
    tries = tries_file.load(deps.roots, world)
    record = tries.get(track.id, {})
    path = sheet_file.made_file(deps.roots, track)
    if record.get("failed") and not path.is_file():
        second_try(record, run["yes"], run["again"], f"{track.id} track")
    elif path.is_file():
        if not run["again"]:
            deps.say(f"  {track.id}: made before ({deps.roots.shown(path)})")
            return
        if record.get("yes") and record["yes"].strip() == run["yes"].strip():
            raise Refused(f"{track.id}: making it again needs the owner's new words. Nothing was sent.")
        deps.say(f"  {track.id}: the old track is set aside as {_set_aside(path).name}")
    _make(run, track, tries, record.get("tries", 0) + 1)


def _set_aside(path):
    n = 1
    while path.with_name(f"{path.name}.old{n}").exists():
        n += 1
    kept = path.with_name(f"{path.name}.old{n}")
    path.replace(kept)
    return kept


def _make(run: dict, track, tries: dict, n: int) -> None:
    deps, roots = run["deps"], run["deps"].roots
    world = run["sheet"].world
    what = f"{track.kind} `{track.id}` ({world}, {track.folder}), try {n}"
    run["purse"].take(lyria.PRICE_USD, f"{track.id}'s track ({dollars(lyria.PRICE_USD)})")
    ledger.add(
        roots.spend, ledger.Row(deps.now(), run["job"], lyria.SERVICE, what, dollars(lyria.PRICE_USD)), tool=TOOL
    )
    try:
        audio = lyria.make(deps.web, run["key"], sheet_file.text_of(run["sheet"], track))
    except (lyria.TrackFailed, OSError, ValueError) as error:
        tries[track.id] = {"tries": n, "failed": str(error)[:200], "yes": run["yes"]}
        tries_file.save(roots, world, tries)
        ledger.settle(roots.spend, what, f"FAILED ({str(error)[:120]}); counted as about {dollars(lyria.PRICE_USD)}")
        raise Stop(f"  {track.id}: no track ({error}). A second try needs --again with new words.") from None
    path = sheet_file.made_file(roots, track)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(audio)
    part.replace(path)
    tries[track.id] = {"tries": n, "yes": run["yes"]}
    tries_file.save(roots, world, tries)
    ledger.settle(roots.spend, what, f"about {dollars(lyria.PRICE_USD)} (the API gives no price)")
    deps.say(f"  {track.id}: made, {roots.shown(path)} ({len(audio) // 1024} KB)")
