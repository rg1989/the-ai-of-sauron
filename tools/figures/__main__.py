"""python -m tools.figures <command> ...: see tools/figures/README.md."""

import sys

from tools.figures.cli import main

raise SystemExit(main(sys.argv[1:]))
