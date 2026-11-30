"""Compatibility entry point for rebuilding the default_levels.xml fix."""

import sys

from repack import main


if __name__ == "__main__":
    raise SystemExit(main(["data/skills/default_levels.xml", *sys.argv[1:]]))
