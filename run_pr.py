"""PyCharm helper: run PR draft generation with one click."""

import sys

import main


if __name__ == "__main__":
    sys.argv = ["main.py", "pr", "--provider", "openai", "--safe-mode"]
    main.main()

