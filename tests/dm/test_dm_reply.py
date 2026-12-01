"""The reply parser: strict shapes of docs/contracts.md section 5."""

from game.dm.reply import ACTS, MAX_STEPS, REPLY_SCHEMA, Do, Say, parse, uses_action


def reply(*steps, uses=False):
    return {"steps": list(steps), "uses_action": uses}


def say(by="narrator", text="A crash from Well Lane.", mood="bright"):
    return {"say": {"by": by, "text": text, "mood": mood}}


def do(act, **fields):
    return {"do": {"act": act, **fields}}


def test_the_contract_example_parses_clean():
    raw = reply(
        say(text="A crash and a squeal from Well Lane.", mood="bright, quick"),
        do("walk", who="nib", to="J24"),
        say(by="nib", text="Nobody saw anything!", mood="squeaky, guilty"),
        do("check", who="nina", skill="persuasion", dc=12, why="talk Nib into giving the pie back"),
        uses=True,
    )
    steps, problems = parse(raw)
    assert problems == []
    assert steps[0] == Say("narrator", "A crash and a squeal from Well Lane.", "bright, quick")
    assert steps[1] == Do("walk", {"who": "nib", "to": "J24"})
    assert steps[3].fields["dc"] == 12
    assert uses_action(raw) is True


def test_mood_is_optional():
    steps, problems = parse(reply({"say": {"by": "narrator", "text": "Hello."}}))
    assert problems == []
    assert steps == [Say("narrator", "Hello.", "")]


def test_an_unknown_act_is_a_problem_naming_the_acts():
    steps, problems = parse(reply(do("teleport", who="nib", to="J24")))
    assert steps == []
    assert len(problems) == 1
    assert "step 1" in problems[0]
    assert "'teleport'" in problems[0]
    assert "walk" in problems[0]


def test_a_missing_field_is_a_problem():
    _, problems = parse(reply(do("give", item="pie", to="roman")))
    assert problems == ["step 1: give needs 'from'."]


def test_a_say_with_empty_text_is_a_problem():
    _, problems = parse(reply(say(text="   ")))
    assert problems == ["step 1: a say needs words in 'text'."]


def test_a_say_without_a_speaker_is_a_problem():
    _, problems = parse(reply({"say": {"text": "Hi."}}))
    assert problems == ["step 1: a say needs 'by' (narrator or a figure id)."]


def test_more_than_twelve_steps_is_a_problem():
    _, problems = parse(reply(*[say() for _ in range(MAX_STEPS + 1)]))
    assert any("at most 12 steps" in p for p in problems)


def test_a_step_must_be_say_or_do():
    _, problems = parse(reply({"act": "walk", "who": "nib", "to": "J24"}))
    assert problems == ['step 1: a step is {"say": {...}} or {"do": {...}}.']


def test_steps_must_be_a_list():
    steps, problems = parse({"steps": "hello"})
    assert steps == []
    assert problems == ["The reply needs 'steps': a list of say and do steps."]


def test_the_reply_must_be_an_object():
    steps, problems = parse(["not", "an", "object"])
    assert steps == []
    assert problems == ["The reply must be one JSON object with 'steps' and 'uses_action'."]


def test_dc_must_be_a_number():
    _, problems = parse(reply(do("check", who="nina", skill="persuasion", dc="hard", why="x")))
    assert problems == ["step 1: check 'dc' must be a whole number."]


def test_a_dc_written_as_digits_is_taken():
    steps, problems = parse(reply(do("check", who="nina", skill="persuasion", dc="12", why="x")))
    assert problems == []
    assert steps[0].fields["dc"] == 12


def test_catch_how_must_be_a_way():
    _, problems = parse(reply(do("catch", who="nib", how="squash")))
    assert problems == ["step 1: catch 'how' must be one of beat, befriend, trick."]


def test_fight_with_must_be_a_list_of_ids():
    steps, problems = parse(reply(do("fight", **{"with": ["nib", "gorp"]})))
    assert problems == []
    assert steps[0].fields["with"] == ["nib", "gorp"]
    _, problems = parse(reply(do("fight", **{"with": "nib"})))
    assert problems == ["step 1: fight 'with' must be a list of figure ids."]


def test_end_turn_needs_no_fields():
    steps, problems = parse(reply(do("end_turn")))
    assert problems == []
    assert steps == [Do("end_turn", {})]


def test_optional_fields_are_kept_and_unknown_fields_dropped():
    steps, problems = parse(reply(do("attack", by="roman", target="nib", attack="staff", flourish="big")))
    assert problems == []
    assert steps[0].fields == {"by": "roman", "target": "nib", "attack": "staff"}


def test_spawn_side_cannot_be_hero():
    _, problems = parse(reply(do("spawn", kind="kobold", name="Pip", near="nib", side="hero")))
    assert problems == ["step 1: spawn 'side' must be one of friend, foe, neutral."]


def test_steps_after_a_check_are_dropped():
    steps, problems = parse(reply(do("check", who="nina", skill="stealth", dc=10, why="sneak"), say()))
    assert problems == []
    assert len(steps) == 1


def test_uses_action_defaults_to_false():
    assert uses_action({"steps": []}) is False
    assert uses_action({"steps": [], "uses_action": "yes"}) is False


def test_the_schema_lists_every_act():
    do_schema = REPLY_SCHEMA["properties"]["steps"]["items"]["properties"]["do"]
    assert set(do_schema["properties"]["act"]["enum"]) == set(ACTS)
    for fields in ACTS.values():
        for name in fields:
            assert name in do_schema["properties"]


def test_every_contract_act_is_known():
    expected = {
        "walk",
        "spawn",
        "give",
        "drop",
        "pick_up",
        "equip",
        "stow",
        "attack",
        "move",
        "check",
        "steal",
        "fight",
        "catch",
        "flee",
        "join_party",
        "leave_party",
        "travel",
        "unlock",
        "rest",
        "quest",
        "bond",
        "interlude",
        "emote",
        "end_turn",
    }
    assert set(ACTS) == expected


def test_a_null_partner_key_is_ignored():
    steps, problems = parse(reply({"say": {"by": "narrator", "text": "Hi."}, "do": None}))
    assert problems == []
    assert steps == [Say("narrator", "Hi.", "")]


def test_field_names_are_trimmed():
    steps, problems = parse(reply({"do": {"act": "emote", "who": "nib", "emote ": "bow"}}))
    assert problems == []
    assert steps[0].fields == {"who": "nib", "emote": "bow"}


# Review finding 12


def test_a_reply_with_no_steps_is_a_problem():
    steps, problems = parse(reply())
    assert steps == []
    assert any("no steps" in p for p in problems)


def test_a_blank_required_field_is_a_problem():
    steps, problems = parse(reply(do("walk", who="   ", to="J24")))
    assert steps == []
    assert any("walk needs 'who'" in p for p in problems)


def test_a_dc_out_of_range_is_a_problem():
    for dc in (-3, 0, 4, 31, 9999):
        steps, problems = parse(reply(do("check", who="nina", skill="persuasion", dc=dc, why="talk")))
        assert steps == [], dc
        assert any("dc" in p for p in problems), dc


def test_a_dc_in_range_is_taken():
    for dc in (5, 12, 20, 25):
        steps, problems = parse(reply(do("check", who="nina", skill="persuasion", dc=dc, why="talk")))
        assert problems == [], dc
