"""PyCharm helper: run commit message generation with one click."""

import sys

import main


if __name__ == "__main__":
    sys.argv = ["main.py", "commit", "--provider", "openai", "--safe-mode"]
    main.main()

