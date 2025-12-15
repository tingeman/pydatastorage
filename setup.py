"""Legacy setup.py kept for backward-compatibility messaging."""

import sys


def main() -> None:
    raise SystemExit(
        "This project now uses pyproject.toml (PEP 517/621). "
        "Use `python -m build` to create distributions or `pip install .` to "
        "install instead of invoking setup.py."
    )


if __name__ == "__main__":
    main()
