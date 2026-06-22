"""PyCharm helper: run requirement checklist with one click."""

import sys

import main


if __name__ == "__main__":
    sys.argv = ["main.py", "checklist", "--provider", "openai", "--safe-mode"]
    main.main()

