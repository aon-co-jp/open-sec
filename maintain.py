"""Periodic audit of our own repositories, with test-gated dependency fixes by aruaru-llm.
自分のリポジトリの定期監査と、aruaru-llm による試験つきの依存修正。

python3 maintain.py WORKDIR --fixer /path/to/aruaru-llm/experiments/pyserver/repo_audit.py [--fix] [REPO...]

Run it on the development PC, not on the VPS: --fix runs `cargo test`, i.e. the repositories' code.
It only clones the listed aon-co-jp repositories into WORKDIR (its own folder) and never commits or pushes.
Reports: WORKDIR/reports/<repo>.txt and .patch; a summary goes to aruaru-db (spool file when it is down).
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

from aruaru_store import Sink, default_store

REPOS = ("open-sec", "aruaru-db", "aruaru-search", "aruaru-llm", "open-diag", "open-cpu", "pl2pl")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
# path dependencies that must sit next to the repositories to build
SIBLINGS = ("RPoem", "open-cuda", "RJSON", "open-web-server", "RS-SmartTCP", "open-raid-z", "x3mem")


def run(args, cwd=None, timeout=7200):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def checkout(work: Path, name: str, execute=run) -> Path:
    """A clean copy of the default branch, inside the tool's own folder."""
    if not NAME.match(name):
        raise ValueError("bad repository name")
    path = work / "src" / name
    if (path / ".git").exists():
        steps = (["git", "fetch", "--depth=1", "origin", "HEAD"], ["git", "checkout", "-q", "-f", "FETCH_HEAD"])
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        steps = (["git", "clone", "-q", "--depth=1", f"https://github.com/aon-co-jp/{name}.git", str(path)],)
    for step in steps:
        done = execute(step, path if step[1] != "clone" else None)
        if done.returncode:
            raise RuntimeError(f"{name}: git {step[1]} failed: {done.stderr[-300:]}")
    return path


def maintain(work: Path, repos, fixer: Path, fix: bool, sink, execute=run, now=time.time) -> int:
    """Return the number of repositories that could not be checked."""
    reports = work / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    failed = 0
    for name in SIBLINGS if fix else ():
        try:
            checkout(work, name, execute)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            print(f"warning: {exc}")
    for name in repos:
        record = {"repo": name, "time": int(now())}
        try:
            path = checkout(work, name, execute)
            done = execute([sys.executable, str(fixer), *(["--fix"] if fix else []), str(path)])
            (reports / f"{name}.txt").write_text(done.stdout + done.stderr, encoding="utf-8")
            record["status"] = "checked" if done.returncode == 0 else "audit-error"
            record["output"] = done.stdout[-4000:]
            patch = execute(["git", "diff", "--", "*Cargo.lock"], path).stdout
            (reports / f"{name}.patch").write_text(patch, encoding="utf-8")
            record["patched"] = bool(patch)
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            record["status"], record["output"] = "failed", str(exc)[-1000:]
        failed += record["status"] != "checked"
        sink.put(f"{name}|{record['time']}", record)
        print(name, record["status"], "patch" if record.get("patched") else "")
    return failed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("repos", nargs="*", default=list(REPOS))
    parser.add_argument("--fixer", type=Path, required=True)
    parser.add_argument("--fix", action="store_true")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    sink = Sink(default_store(), "open_sec_maintenance", args.work / "maintenance.jsonl")
    sys.exit(1 if maintain(args.work.resolve(), args.repos, args.fixer.resolve(), args.fix, sink) else 0)


if __name__ == "__main__":
    main()
