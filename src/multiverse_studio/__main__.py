"""Entry point: ``python -m multiverse_studio``, ``multiverse-studio`` or the .exe."""

from __future__ import annotations

import sys


def main() -> None:
    from multiverse_studio.gui.launch import run, run_window

    # options are for Streamlit (and how the window starts its server); none opens the window
    run() if sys.argv[1:] else run_window()


if __name__ == "__main__":
    main()
