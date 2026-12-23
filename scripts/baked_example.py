"""Example baked script: decode hex strings (one per line) with a repeating XOR key.
Usage: baked_example.py input.txt KEYHEX"""
import json, sys
from pathlib import Path

src, key = Path(sys.argv[1]), bytes.fromhex(sys.argv[2])
if not key:
    sys.exit("empty key")
good, bad = [], []
for number, line in enumerate(src.read_text().split(), 1):
    try:
        data = bytes.fromhex(line)
        good.append(bytes(b ^ key[i % len(key)] for i, b in enumerate(data)).decode("utf-8"))
    except ValueError:  # bad hex, or not UTF-8 after decoding
        bad.append(number)
out = Path(__file__).resolve().parent.parent / "output"
out.mkdir(exist_ok=True)
(out / "decoded.json").write_text(json.dumps({"strings": good, "failed_lines": bad}, indent=2), encoding="utf-8")
print(f"Decoded {len(good)} strings, {len(bad)} failed. See output/decoded.json")
