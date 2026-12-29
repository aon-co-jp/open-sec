"""Automatic debugging: run the tests; when one fails, ask a model for a fix, keep it only if all tests pass.
自動DEBUG: テストが失敗したら AI に直させ、全テストが通った修正だけを新しいブランチに残す。
The model is an OpenAI-compatible server on this computer (OPEN_SEC_MODEL_URL, default Ollama).
Model-written code is run by the tests, so work in a throwaway copy, with no secrets in the environment."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROUNDS = 3


def run_tests(tree):
    env = {k: os.environ[k] for k in ("PATH", "PYTHONPATH", "SYSTEMROOT") if k in os.environ}
    env["HOME"] = str(tree)
    modules = sorted(p.stem for p in tree.glob("test_*.py"))
    try:
        r = subprocess.run([sys.executable, "-B", "-m", "unittest", "-q", *modules],
                           cwd=tree, env=env, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return False, "tests timed out"
    return r.returncode == 0, r.stderr[-4000:]


def editable(tree, name):
    """Only existing top-level program files; never tests or this script."""
    return (name == Path(name).name and name.endswith(".py") and not name.startswith("test_")
            and name != "autodebug_fix.py" and (tree / name).is_file())


def ask_model(prompt):
    url = os.environ.get("OPEN_SEC_MODEL_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    if urlparse(url).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("the model server must be on this computer")
    body = {"model": os.environ.get("OPEN_SEC_MODEL", "qwen2.5-coder:7b"),
            "messages": [{"role": "user", "content": prompt}]}
    request = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                     {"content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as response:
        return json.load(response)["choices"][0]["message"]["content"]


def build_prompt(tree, failure):
    names = [p.stem for p in tree.glob("*.py") if editable(tree, p.name) and (p.stem + ".py" in failure or p.stem in failure)]
    sources = "".join("### %s.py\n%s\n" % (n, (tree / (n + ".py")).read_text(encoding="utf-8")) for n in sorted(names))
    return ("A Python test fails. Fix the program, not the test. Reply with JSON only: "
            '[{"file":"x.py","old":"exact text to replace","new":"replacement"}]\n'
            "### failure\n%s\n%s" % (failure, sources))


def apply(tree, reply):
    edits = json.loads(reply[reply.index("["):reply.rindex("]") + 1])
    for e in edits:
        if not editable(tree, e["file"]):
            raise ValueError("file not allowed: %s" % e["file"])
        text = (tree / e["file"]).read_text(encoding="utf-8")
        if not e["old"] or text.count(e["old"]) != 1:
            raise ValueError("text to replace must appear exactly once")
        (tree / e["file"]).write_text(text.replace(e["old"], e["new"]), encoding="utf-8")


def git(tree, *args):
    return subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True, check=True).stdout


def main(repo, model=ask_model):
    """0 = tests pass, 1 = fixed on a new branch, 2 = could not fix."""
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        subprocess.run(["git", "clone", "-q", str(repo), str(tree)], check=True)
        ok, failure = run_tests(tree)
        if ok:
            print("OK: all tests pass")
            return 0
        for round_number in range(1, ROUNDS + 1):
            try:
                apply(tree, model(build_prompt(tree, failure)))
            except (OSError, ValueError, KeyError, TypeError) as error:
                print("round %d: %s" % (round_number, error))
                git(tree, "checkout", "-q", ".")
                continue
            ok, after = run_tests(tree)
            if ok:
                branch = "autofix/%d" % int(time.time())
                git(tree, "checkout", "-q", "-b", branch)
                git(tree, "-c", "user.name=open-sec autofix", "-c", "user.email=norukia.jp@gmail.com",
                    "commit", "-qam", "autofix: make failing tests pass (review before merging)")
                git(tree, "push", "-q", "origin", branch)
                print("FIXED: review branch " + branch)
                return 1
            print("round %d: tests still fail" % round_number)
            git(tree, "checkout", "-q", ".")
        print("NOT FIXED\n" + failure[-800:])
        return 2


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
