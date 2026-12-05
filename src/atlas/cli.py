import argparse
from importlib.metadata import version


def main(argv: list[str] | None = None) -> None:
    """Parse Atlas command-line arguments and handle global options."""
    p = argparse.ArgumentParser(prog="atlas")
    p.add_argument(
        "--version",
        action="version",
        version=f"atlas {version('atlas')}",
    )
    p.parse_args(argv)
