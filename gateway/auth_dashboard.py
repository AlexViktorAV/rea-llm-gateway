"""Merged Auth & OAuth dashboard for Claude, DeepSeek, Gemini, and OpenRouter."""
import getpass
from pathlib import Path
import gateway as g

PROVIDERS = [
    ("1", "Claude (Anthropic)", "anthropic", "ANTHROPIC_API_KEY", True),
    ("2", "DeepSeek", "deepseek", "DEEPSEEK_API_KEY", False),
    ("3", "Gemini (Google)", "gemini", "GEMINI_API_KEY", False),
    ("4", "OpenRouter", "openrouter", "OPENROUTER_API_KEY", False),
]


def ensure_env():
    path = g.HERE / ".env"
    if not path.exists():
        example = g.HERE / ".env.example"
        path.write_text(example.read_text(encoding="utf-8") if example.exists() else "", encoding="utf-8")
    return path


def read_env_dict(path: Path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    data = {}
    for line in lines:
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip("\"'")
    return lines, data


def slot_names(base: str):
    return [base] + [f"{base}_{i}" for i in range(2, 10)]


def active_slots(data: dict, base: str):
    return [s for s in slot_names(base) if g.is_set(data.get(s, ""))]


def mask(val: str):
    if len(val) <= 10:
        return "***"
    return f"{val[:8]}...{val[-4:]}"


def show_dashboard(data: dict):
    print("\n" + "=" * 62)
    print("  Auth & Key Dashboard (API Keys + Claude OAuth)")
    print("=" * 62)
    for num, label, _, base, has_oauth in PROVIDERS:
        keys = active_slots(data, base)
        oauth = active_slots(data, "ANTHROPIC_OAUTH_TOKEN") if has_oauth else []
        status = []
        if keys:
            status.append(f"keys={len(keys)}/9")
        if has_oauth and oauth:
            mode = "multi" if len(oauth) > 1 else "single"
            status.append(f"oauth={len(oauth)}/9 ({mode})")
        badge = "READY (" + ", ".join(status) + ")" if status else "NOT CONFIGURED"
        print(f"  [{num}] {label:<22} | {badge}")
        for i, s in enumerate(keys, 1):
            print(f"        key[{i}]   {s}: {mask(data[s])}")
        if has_oauth:
            for i, s in enumerate(oauth, 1):
                print(f"        oauth[{i}] {s}: {mask(data[s])}")
            if not oauth:
                print("        oauth    ANTHROPIC_OAUTH_TOKEN: (empty)")
        else:
            print("        oauth    (not supported for this provider)")
    print("=" * 62)


def save_slot(path: Path, base: str, value: str):
    lines, data = read_env_dict(path)
    slots = slot_names(base)
    if value in (data.get(s, "") for s in slots):
        return "already saved"
    slot = next((s for s in slots if not g.is_set(data.get(s, ""))), None)
    if not slot:
        return None
    out = [l for l in lines if not l.lstrip().startswith(f"{slot}=")]
    out.append(f"{slot}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return slot


def remove_slot(path: Path, base: str, idx: int):
    slot = base if idx == 1 else f"{base}_{idx}"
    lines, _ = read_env_dict(path)
    out = [l for l in lines if not l.lstrip().startswith(f"{slot}=")]
    removed = len(out) != len(lines)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return slot, removed


def pick_provider():
    print("\n  Select provider:")
    for num, label, *_ in PROVIDERS:
        print(f"    {num}. {label}")
    choice = input("  Provider [1-4, Enter to cancel]: ").strip()
    return next((p for p in PROVIDERS if p[0] == choice), None)


def add_flow(path: Path):
    p = pick_provider()
    if not p:
        return
    _, label, prefix, base, has_oauth = p
    mode = "k"
    if has_oauth:
        ans = input(f"  {label}: [K]ey (API key) or [O]Auth token? [K/O]: ").strip().lower()
        mode = "o" if ans == "o" else "k"
    target_base = "ANTHROPIC_OAUTH_TOKEN" if mode == "o" else base
    prompt_lbl = "OAuth token" if mode == "o" else "API key"
    val = getpass.getpass(f"  Paste {label} {prompt_lbl} (hidden): ").strip()
    if not val:
        print("  Cancelled.")
        return
    if mode == "o":
        if not val.startswith(g.SUBSCRIPTION):
            print("  Error: Claude OAuth token must start with sk-ant-oat or sk-ant-sid.")
            return
    else:
        if val.startswith(g.SUBSCRIPTION):
            print("  That looks like a Claude OAuth token. Choose [O]Auth under Claude instead.")
            return
        ids = g.live_models(prefix, val)
        if ids == set():
            print("  Provider rejected this key. Not saved.")
            return
        if ids is None:
            print("  Note: could not reach provider to verify key; saving anyway.")
    res = save_slot(path, target_base, val)
    print(f"  Saved to {res}." if res else "  All 9 slots are full. Remove one first.")


def remove_flow(path: Path):
    p = pick_provider()
    if not p:
        return
    _, label, _, base, has_oauth = p
    mode = "k"
    if has_oauth:
        ans = input(f"  {label}: Remove [K]ey or [O]Auth token? [K/O]: ").strip().lower()
        mode = "o" if ans == "o" else "k"
    target_base = "ANTHROPIC_OAUTH_TOKEN" if mode == "o" else base
    raw = input("  Slot number to remove [1-9]: ").strip()
    if raw not in {str(i) for i in range(1, 10)}:
        print("  Invalid slot number.")
        return
    slot, removed = remove_slot(path, target_base, int(raw))
    print(f"  Removed {slot}." if removed else f"  {slot} was already empty.")


def main():
    path = ensure_env()
    while True:
        _, data = read_env_dict(path)
        show_dashboard(data)
        print("  A. Add API key or Claude OAuth token")
        print("  R. Remove a key or OAuth slot")
        print("  V. Refresh / re-read gateway/.env")
        print("  B. Back")
        cmd = input("\n  Choose [A/R/V/B]: ").strip().lower()
        if cmd == "a":
            add_flow(path)
        elif cmd == "r":
            remove_flow(path)
        elif cmd == "v":
            continue
        elif cmd in ("b", "q", "0", ""):
            break


if __name__ == "__main__":
    main()