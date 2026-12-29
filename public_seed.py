"""List the public repositories in repos.txt with their default-branch commit, without any login.
repos.txt の公開リポジトリと既定ブランチのコミットを、ログインなしで一覧にする。
python3 public_seed.py repos.txt seed.json  ->  python3 scan_owned.py state seed.json
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def head(owner, name):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    out = subprocess.run(["git", "-c", "credential.helper=", "ls-remote", "--",
                          f"https://github.com/{owner}/{name}.git", "HEAD"],
                         capture_output=True, text=True, timeout=60, env=env)
    if out.returncode:
        raise RuntimeError(f"ls-remote failed: {name}")
    return out.stdout.split()[0] if out.stdout else None


def seed(names, owner="aon-co-jp", lookup=head):
    rows = []
    for name in names:
        if not NAME.match(name) or ".." in name:
            continue
        oid = lookup(owner, name)
        rows.append({"nameWithOwner": f"{owner}/{name}", "isPrivate": False,
                     "defaultBranchRef": {"target": {"oid": oid}} if oid else None})
    return rows


if __name__ == "__main__":
    rows = seed(Path(sys.argv[1]).read_text(encoding="utf-8-sig").split())
    Path(sys.argv[2]).write_text(json.dumps(rows), encoding="utf-8")
    print("repositories", len(rows))
