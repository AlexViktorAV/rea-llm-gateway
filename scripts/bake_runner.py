"""Run a baked script locally and print a short summary. Usage: bake_runner.py [--note] script [args]
This is NOT a sandbox: read a generated script before you run it."""
import datetime, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    args = sys.argv[1:]
    note = bool(args) and args[0] == "--note"
    args = args[1:] if note else args
    if not args:
        sys.exit(__doc__)
    script = Path(args[0])
    interpreter = {".py": sys.executable, ".js": "node", ".mjs": "node"}.get(script.suffix)
    if not interpreter:
        sys.exit("Only .py, .js and .mjs scripts are supported.")
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    log = out / f"{script.stem}.log"
    with log.open("w", encoding="utf-8") as f:
        try:
            code = subprocess.run([interpreter, *args], stdout=f, stderr=subprocess.STDOUT, timeout=600).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"exit={code} lines={len(lines)} log=output/{log.name}")
    print("\n".join(line[:200] for line in lines[-10:]))
    if note:  # record only counts, never script output, so target data does not reach GitHub
        with (ROOT / "HANDOFF.md").open("a", encoding="utf-8") as f:
            f.write(f"\n- {datetime.date.today()} {script.name}: exit={code}, {len(lines)} lines in output/{log.name}")
    sys.exit(0 if code == 0 else 1)

if __name__ == "__main__":
    main()
