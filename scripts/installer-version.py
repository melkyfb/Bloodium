#!/usr/bin/env python3
"""Translate tagged SemVer alpha releases to DEB, RPM and MSI versions."""
import argparse
import re


def convert(tag):
    match = re.fullmatch(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-alpha\.(0|[1-9][0-9]*))?", tag)
    if not match:
        raise ValueError("Expected vMAJOR.MINOR.PATCH[-alpha.N]")
    major, minor, patch = map(int, match.groups()[:3])
    alpha = int(match[4]) if match[4] is not None else None
    # Windows Installer uses major/minor <=255, build <=65535.
    # Reserve build slots 0..998 for alphas and 999 for stable releases.
    build = patch * 1000 + (999 if alpha is None else alpha)
    if major > 255 or minor > 255 or build > 65535 or (alpha is not None and alpha > 998):
        raise ValueError("Version is outside the supported MSI-compatible range")
    version = f"{major}.{minor}.{patch}"
    return {
        "deb": version if alpha is None else f"{version}~alpha.{alpha}",
        "rpm-version": version,
        "rpm-release": "1" if alpha is None else f"0.alpha.{alpha}",
        "msi": f"{major}.{minor}.{build}",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("format", choices=("deb", "rpm-version", "rpm-release", "msi"))
    args = parser.parse_args()
    try:
        print(convert(args.tag)[args.format])
    except ValueError as error:
        parser.error(str(error))
