#!/usr/bin/env python3
"""Check that the signed HEAD commit publishes the reviewed LICENSE.md and NOTICE.md."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

PUBLIC_FILES = ("LICENSE.md", "NOTICE.md")
INTERNAL_FILES = ("license.json", "report.md")
STATUSES = ("pass", "warn", "hold")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def unique_fields(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), "duplicate fields in license.json")
    return fields


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


def check_record(record):
    require(isinstance(record, dict), "license.json must be a JSON object")
    require(record.get("mode") == "personal", "license.json mode must be personal")
    require(has_text(record.get("project_license")), "project license is not chosen")
    require(record.get("verdict") == "PASS", "review verdict is not PASS")
    components = record.get("components")
    require(isinstance(components, list), "component list is missing")

    for number, row in enumerate(components, start=1):
        require(isinstance(row, dict) and all(has_text(row.get(f)) for f in ("name", "version", "license", "evidence")),
                f"component entry {number} is incomplete")
        require(isinstance(row.get("redistributed"), bool), f"component entry {number} lacks redistributed")
        require(row.get("status") in STATUSES, f"component entry {number} has an unknown status")
        require(row["status"] != "hold", f"component on hold: {row['name']}")
        if row["redistributed"]:
            require(row["license"].strip().upper() not in ("NOASSERTION", "NONE", "UNKNOWN"),
                    f"license unresolved for included copy: {row['name']}")

    files = record.get("files")
    require(isinstance(files, dict), "file hashes are missing")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=Path("."))
    args = parser.parse_args()
    repo = args.repo

    try:
        record_path = repo / "license.json"
        require(record_path.is_file(), "license.json is missing")
        files = check_record(json.loads(record_path.read_bytes(), object_pairs_hook=unique_fields))

        report = repo / "report.md"
        require(report.is_file() and files.get("report.md") == hashlib.sha256(report.read_bytes()).hexdigest(),
                "report.md differs from the reviewed report")

        for name in PUBLIC_FILES:
            shown = git(repo, "show", f"HEAD:{name}")
            require(shown.returncode == 0, f"{name} is not in the HEAD commit")
            require(files.get(name) == hashlib.sha256(shown.stdout).hexdigest(),
                    f"{name} in HEAD differs from the reviewed file")

        tracked = git(repo, "ls-tree", "--name-only", "HEAD", "--", *INTERNAL_FILES)
        require(tracked.returncode == 0 and not tracked.stdout.strip(),
                "internal review files are committed; remove them from Git")
        require(git(repo, "verify-commit", "HEAD").returncode == 0,
                "HEAD commit signature is missing or not trusted")
    except (ValueError, OSError) as error:
        print(f"HOLD: {error}")
        return 1

    print(f"PASS: signed HEAD publishes the reviewed license files ({repo.resolve()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
