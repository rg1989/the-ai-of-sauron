"""The slice is played once for the whole session (tests/slice/slice_play.py); each test looks at one promise."""

import random

import pytest

from tests.slice.slice_play import HIRE, SEED, play_slice
from tests.table.tables import Echo, Screens, close, make_table


@pytest.fixture(scope="session")
def played(tmp_path_factory):
    brain = Echo(when={"hire a guide": HIRE})
    table = make_table(tmp_path_factory.mktemp("slice"), brain=brain, rng=random.Random(SEED))
    screens = Screens(table)
    try:
        yield play_slice(screens)
    finally:
        close(table)
