"""python -m tools.music <command> ...: see tools/music/README.md."""

import sys

from tools.music.cli import main

raise SystemExit(main(sys.argv[1:]))
