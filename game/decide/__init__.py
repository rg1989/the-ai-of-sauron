"""The decider: Cloudflare's Clef decision models make the world's small choices (docs/decisions.md section 1).

decider.py   Decider.ask(model, state, questions) -> answers | None; make_decider(...) -> Decider | None
send.py      the one HTTP POST (stdlib urllib)
usage.py     the neurons spent today, kept in one file for the whole Mac (the daily cap)
choose.py    choose(answer, rng, floor) -> option id: a roll on the model's probabilities
fake.py      FakeDecider: scripted answers for tests
"""
