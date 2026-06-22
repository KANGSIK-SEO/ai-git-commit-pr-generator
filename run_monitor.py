"""PyCharm helper: show local Git activity, diff, and GitHub PRs."""

import sys

import main


if __name__ == "__main__":
    sys.argv = ["main.py", "monitor", "--once", "--safe-mode", "--github-prs"]
    main.main()

