"""Check raw Git identities without printing names, addresses or commit messages."""

import re
import subprocess
import sys
from pathlib import Path

NOREPLY = re.compile(r"[\w.+\[\]-]+@users\.noreply\.github\.com", re.ASCII | re.I)
EMAIL = re.compile(r"[\w.+%\[\]-]+@[\w.-]+\.[a-z]{2,}", re.I)


def audit(root):
    """Check all reachable commits, including both sides of merges."""
    try:
        records = subprocess.run(
            ["git", "--no-replace-objects", "log", "-z", "--no-show-signature",
             "--format=%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B", "HEAD"],
            cwd=root, capture_output=True, timeout=30, check=True,
        ).stdout.decode("utf-8", "replace").split("\0")
    except (OSError, subprocess.SubprocessError):
        return [("PII-GIT-READ", "Cannot inspect Git metadata")], []
    if records.pop() != "" or not records or len(records) % 6:
        return [("PII-GIT-READ", "Invalid Git metadata")], []

    issues = []
    for i in range(0, len(records), 6):
        oid, author, email, committer, contact, message = records[i:i + 6]
        label = f"Commit {oid[:12]}"
        for role, name, address in (("author", author, email), ("committer", committer, contact)):
            if EMAIL.search(name) or not NOREPLY.fullmatch(address):
                issues.append(("PII-GIT-EMAIL", f"{label} needs a GitHub noreply {role}"))
        if any(not NOREPLY.fullmatch(addr) for addr in EMAIL.findall(message)):
            issues.append(("PII-GIT-MESSAGE", f"{label} contains an email in its message"))
    return issues, []


if __name__ == "__main__":
    problems, _ = audit(Path.cwd())
    for code, description in problems:
        print(f"{code} {description}")
    sys.exit(int(bool(problems)))
