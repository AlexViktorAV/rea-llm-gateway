"""Add API keys or a single Claude OAuth token to gateway/.env."""
import getpass
import gateway as g

PROVIDERS = [("Anthropic", "anthropic", "ANTHROPIC_API_KEY"), ("Google Gemini", "gemini", "GEMINI_API_KEY"),
             ("DeepSeek", "deepseek", "DEEPSEEK_API_KEY"), ("OpenRouter", "openrouter", "OPENROUTER_API_KEY")]


def save(path, base, key):
    """Put the key in the first free slot (BASE, BASE_2 ... BASE_9). Returns the slot name."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    values = dict(l.split("=", 1) for l in lines if "=" in l and not l.startswith("#"))
    slots = [base] + [f"{base}_{i}" for i in range(2, 10)]
    if key in (values.get(s, "").strip() for s in slots):
        return "already saved"
    slot = next((s for s in slots if not g.is_set(values.get(s, "").strip())), None)
    if not slot:
        return None
    lines = [l for l in lines if not l.startswith(slot + "=")] + [f"{slot}={key}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return slot


def save_oauth(path, token):
    """Save a Claude OAuth token to the first free ANTHROPIC_OAUTH_TOKEN slot."""
    return save(path, "ANTHROPIC_OAUTH_TOKEN", token)


def main():
    path = g.HERE / ".env"
    if not path.exists():
        path.write_text((g.HERE / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")

    print("Paste an API key and press Enter (nothing is shown). Empty line = next provider.")
    for title, prefix, base in PROVIDERS:
        while key := getpass.getpass(f"{title} key: ").strip():
            if key.startswith(g.SUBSCRIPTION):
                if prefix == "anthropic":
                    slot = save_oauth(path, key)
                    print(f"  Saved OAuth token ({slot or 'all 9 slots are full'}).")
                else:
                    print("  OAuth tokens are only supported in the single Anthropic slot.")
                continue
            ids = g.live_models(prefix, key)
            if ids == set():
                print("  Provider rejected it. Not saved.")
                continue
            slot = save(path, base, key)
            print(f"  {slot or 'all 9 slots are full'}" + ("" if ids else " (could not verify)"))




if __name__ == "__main__":
    main()
