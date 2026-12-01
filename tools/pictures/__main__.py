"""python -m tools.pictures <command> ...: see tools/pictures/README.md."""

import sys

from tools.pictures.cli import main

raise SystemExit(main(sys.argv[1:]))
