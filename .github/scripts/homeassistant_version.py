"""Print the version of pytest-homeassistant to test with.

Usage: homeassistant_version.py <version | stable | beta>

- a version number is printed as it is;
- ``stable`` is the newest release that is not a pre-release;
- ``beta`` is the newest release of any kind. While no pre-release is newer
  than the stable one, that is the stable one, and a notice says so.
"""

from __future__ import annotations

import json
import sys
from urllib.request import urlopen

from packaging.version import InvalidVersion, Version

INDEX = "https://pypi.org/pypi/pytest-homeassistant/json"


def published() -> list[Version]:
    """Every version with files that were not withdrawn."""
    with urlopen(INDEX, timeout=30) as response:
        releases = json.load(response)["releases"]
    versions: list[Version] = []
    for number, files in releases.items():
        if not files or all(item.get("yanked") for item in files):
            continue
        try:
            versions.append(Version(number))
        except InvalidVersion:
            continue
    return versions


def choose(wanted: str, versions: list[Version]) -> tuple[str, str | None]:
    """The version to install and, when it needs saying, a notice."""
    if wanted not in ("stable", "beta"):
        return wanted, None
    stable = max(version for version in versions if not version.is_prerelease)
    if wanted == "stable":
        return str(stable), None
    newest = max(versions)
    if newest.is_prerelease and newest > stable:
        return str(newest), None
    return str(stable), f"No beta is newer than {stable}: testing with {stable}."


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    wanted = sys.argv[1]
    versions = published() if wanted in ("stable", "beta") else []
    version, notice = choose(wanted, versions)
    if notice:
        print(f"::notice title=Home Assistant beta::{notice}", file=sys.stderr)
    print(version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
