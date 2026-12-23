"""Commit HANDOFF.md and TASKS.md, nothing else. Use --force (now), --step (every N calls), --push, --print (paste into web chat)."""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["HANDOFF.md", "TASKS.md"]
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|AQ\.[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|PRIVATE KEY-----")

def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)

def main():
    if "--print" in sys.argv:
        for f in FILES:
            text = (ROOT / f).read_text(encoding="utf-8")
            if SECRET.search(text):
                sys.exit(f"handoff: {f} looks like it contains a secret. Not printed.")
            print(f"===== {f} =====\n{text}")
        return
    os.environ["GIT_TERMINAL_PROMPT"] = "0"
    gitdir = git("rev-parse", "--absolute-git-dir")
    if gitdir.returncode:
        return print("handoff: not a git repository, nothing committed")
    if "--step" in sys.argv:
        every = int(os.environ.get("HANDOFF_EVERY") or 3)
        if every <= 0:
            return
        counter = Path(gitdir.stdout.strip()) / "handoff_step"
        n = int(counter.read_text()) + 1 if counter.exists() else 1
        counter.write_text(str(n % every))
        if n < every:
            return
    files = [f for f in FILES if (ROOT / f).exists()]
    for f in files:
        if SECRET.search((ROOT / f).read_text(encoding="utf-8", errors="replace")):
            sys.exit(f"handoff: {f} looks like it contains a secret. Nothing committed or pushed.")
    if git("status", "--porcelain", "--", *files).stdout.strip():
        git("add", "--", *files)
        r = git("commit", "-m", "handoff: sync", "--", *files)
        if r.returncode:
            sys.exit("handoff: commit failed: " + (r.stderr or r.stdout).strip())
        print("handoff: committed")
    if "--push" in sys.argv or os.environ.get("HANDOFF_PUSH") == "1":
        r = git("push")
        print("handoff: pushed" if not r.returncode else "handoff: push failed: " + r.stderr.strip())

if __name__ == "__main__":
    main()
