"""The checks a playthrough runs after every step (docs/integration.md section 8), over the beats both screens
received, and the one-line form of a beat for the transcript. Pure functions of beat lists."""


def same_moment(host: list[dict], guest: list[dict]) -> list[str]:
    """Both streams saw the same v with the same fight.current."""
    seen = {}
    for beat in host:
        if "state" in beat:
            seen[beat["state"]["v"]] = _current(beat["state"])
    out = []
    for beat in guest:
        state = beat.get("state")
        if state and state["v"] in seen and seen[state["v"]] != _current(state):
            out.append(f"v{state['v']}: the host saw {seen[state['v']]} current, the guest {_current(state)}")
    return out


def _current(state: dict):
    fight = state.get("fight")
    return fight["current"] if fight else None


def speakers_here(beats: list[dict]) -> list[str]:
    """No line is spoken by anyone who is not in that beat's state.figures (or the narrator)."""
    out = []
    for beat in beats:
        if beat["kind"] != "line" or beat["by"] == "narrator":
            continue
        figures = {f["id"] for f in (beat.get("state") or {}).get("figures", [])}
        if beat["by"] not in figures:
            out.append(f"[{beat['seq']}] {beat['by']} speaks but is not on the board")
    return out


def no_fight_outside(beats: list[dict]) -> list[str]:
    """Outside a fight no snapshot has a fight: a fight shows only from its first turn cue to its fight_over."""
    out = []
    on = False
    for beat in beats:
        state = beat.get("state") or {}
        if beat.get("cue") == "turn" and state.get("fight"):
            on = True
        if beat.get("what") == "fight_over":
            on = False
        if state.get("fight") and not on:
            out.append(f"[{beat['seq']}] a snapshot outside the fight has a fight")
    return out


def all_checks(host: list[dict], guest: list[dict]) -> list[str]:
    return same_moment(host, guest) + speakers_here(host) + speakers_here(guest) + no_fight_outside(host)


def one_line(beat: dict) -> str:
    """[seq] Nib: ... | [seq] roll Roman attacks Nib 14+5=19 vs AC 7 hit | [seq] cue hit nib"""
    seq = f"[{beat['seq']}]"
    kind = beat["kind"]
    if kind == "line":
        return f"{seq} {beat.get('name') or beat['by']}: {beat['text']}"
    if kind == "roll":
        joiner = "/" if beat.get("what") in ("attack", "check", "save") else "+"
        dice = joiner.join(str(d) for d in beat.get("dice", []))
        verdict = "hit" if beat.get("ok") else "miss"
        if beat.get("what") in ("check", "save"):
            verdict = "success" if beat.get("ok") else "failure"
        against = f" vs {beat['against']}" if beat.get("against") else ""
        damage = f", {beat['damage']} damage" if beat.get("damage") else ""
        return f"{seq} roll {beat['label']} {dice}{beat['bonus']:+d}={beat['total']}{against} {verdict}{damage}"
    if kind == "cue":
        who = beat.get("who")
        who = ",".join(who) if isinstance(who, list) else who
        extra = f" -> {beat['to']}" if beat.get("to") else ""
        return f"{seq} cue {beat['cue']} {who}{extra}"
    if kind == "cutscene":
        return f"{seq} cutscene {'on' if beat.get('on') else 'off'} {beat.get('id')}"
    if kind == "toast":
        return f"{seq} toast {beat.get('text')}"
    if kind == "state" and beat.get("what"):
        return f"{seq} state {beat['what']} {beat.get('who') or ''}".rstrip()
    return ""
