"""The figure dev page's ?cast= address, tested by Node (dev_cast.test.mjs). This file lets pytest, and so
`make check`, run it: the node tests of `make check` read only tests/js/."""

import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_dev_page_cast_address():
    done = subprocess.run(
        ["node", "--test", str(HERE / "dev_cast.test.mjs")], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
