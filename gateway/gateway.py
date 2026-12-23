"""Builds a LiteLLM config from providers.json + .env and starts it on 127.0.0.1."""
import json, os, secrets, shutil, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PORT = 8080

LISTS = {  # provider prefix: (model list URL, auth headers)
    "anthropic": ("https://api.anthropic.com/v1/models?limit=1000", lambda k: {"x-api-key": k, "anthropic-version": "2023-06-01"}),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000", lambda k: {"x-goog-api-key": k}),
    "deepseek": ("https://api.deepseek.com/models", lambda k: {"Authorization": f"Bearer {k}"}),
    "openrouter": ("https://openrouter.ai/api/v1/models", lambda k: {"Authorization": f"Bearer {k}"}),
}

SUBSCRIPTION = ("sk-ant-oat", "sk-ant-sid")  # Claude OAuth / plan tokens


def is_set(value):
    return bool(value) and "REPLACE_ME" not in value


def key_slots(base):
    """Env names holding a usable credential, in rotation order.
    API keys: BASE, BASE_2 ... BASE_9.
    For Anthropic, OAuth pool is always on: loads ANTHROPIC_OAUTH_TOKEN and
    ANTHROPIC_OAUTH_TOKEN_2 ... ANTHROPIC_OAUTH_TOKEN_9 whenever populated.
    """
    slots, seen = [], set()
    for name in [base] + [f"{base}_{i}" for i in range(2, 10)]:
        value = os.environ.get(name, "")
        if not is_set(value) or value in seen:
            continue
        if value.startswith(SUBSCRIPTION):
            print(f"  {name}: put Claude OAuth tokens in ANTHROPIC_OAUTH_TOKEN slots.")
            continue
        seen.add(value)
        slots.append(name)

    if base == "ANTHROPIC_API_KEY":
        oauth_names = ["ANTHROPIC_OAUTH_TOKEN"] + [f"ANTHROPIC_OAUTH_TOKEN_{i}" for i in range(2, 10)]
        active = []
        for oname in oauth_names:
            oauth_val = os.environ.get(oname, "")
            if is_set(oauth_val) and oauth_val not in seen:
                if oauth_val.startswith(SUBSCRIPTION):
                    slots.append(oname)
                    seen.add(oauth_val)
                    active.append(oname)
                else:
                    print(f"  {oname}: does not look like a Claude OAuth token, skipped.")
        if active:
            mode = "multi-account rotation" if len(active) > 1 else "single-account"
            print(f"  OAuth pool active ({mode}): {', '.join(active)}")
    return slots


def load_env():
    path = HERE / ".env"
    if not path.exists():
        sys.exit("Missing gateway/.env - copy gateway/.env.example and fill it in.")
    text = path.read_text(encoding="utf-8-sig")
    for line in text.splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ[k.strip()] = v.strip().strip("\"'")
    if not is_set(os.environ.get("LITELLM_MASTER_KEY")):
        key = "sk-local-" + secrets.token_hex(24)
        os.environ["LITELLM_MASTER_KEY"] = key
        lines = [l for l in text.splitlines() if not l.startswith("LITELLM_MASTER_KEY=")]
        path.write_text("\n".join(lines + [f"LITELLM_MASTER_KEY={key}"]) + "\n", encoding="utf-8")


def prepare_repo():
    """Pull before work (fast-forward only) and warn about anything that would stop handoff commits."""
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              timeout=60, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    try:
        if git("rev-parse", "--git-dir").returncode:
            return print("  not a git clone: handoff commits are off")
        if not git("rev-parse", "--abbrev-ref", "@{u}").returncode and git("pull", "--ff-only").returncode:
            print("  git pull failed: pull by hand before you work")
        if not git("config", "user.email").stdout.strip():
            print("  set git config --global user.name and user.email, or commits will fail")
    except (OSError, subprocess.TimeoutExpired):
        print("  git missing or not responding: skipped")


def live_models(prefix, key):
    """Set of model IDs, an empty set if the key is rejected, None if the check could not run."""
    if prefix == "anthropic" and key.startswith(SUBSCRIPTION):
        return None
    url, headers = LISTS[prefix]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers(key)), timeout=15) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        print(f"  {prefix}: model list returned HTTP {e.code}")
        return set() if e.code in (401, 403) else None
    except Exception as e:
        print(f"  {prefix}: could not check ({type(e).__name__})")
        return None
    items = body.get("data") or body.get("models") or []
    return {(m.get("id") or m.get("name", "")).removeprefix("models/") for m in items}


def available(providers, check):
    slots, lists, keep = {}, {}, []
    for p in providers:
        if "REPLACE_ME" in p["model"]:
            continue
        if p["key"] not in slots:
            slots[p["key"]] = key_slots(p["key"])
        prefix, model_id = p["model"].split("/", 1)
        usable = []
        for name in slots[p["key"]]:
            if check and prefix in LISTS:
                if name not in lists:
                    lists[name] = live_models(prefix, os.environ[name])
                if lists[name] is not None and model_id not in lists[name]:
                    print(f"  hidden: {p['name']} on {name} (not available to this key)")
                    continue
            usable.append(name)
        if usable:
            keep.append({**p, "keys": usable})
    return keep


def build_config(models):
    names = {m["name"] for m in models}
    fallbacks = [{m["name"]: f} for m in models if (f := [x for x in m["fallbacks"] if x in names])]
    return {
        "model_list": [{"model_name": m["name"], "litellm_params": {
            "model": m["model"], "api_key": f"os.environ/{key}", "order": order, **m.get("extra", {})}}
            for m in models for order, key in enumerate(m["keys"], 1)],
        "router_settings": {"num_retries": max(len(m["keys"]) for m in models), "allowed_fails": 0,
                            "cooldown_time": 60, "fallbacks": fallbacks},
        "litellm_settings": {"drop_params": True, "callbacks": "handoff_callback.handler"},
        "general_settings": {"master_key": "os.environ/LITELLM_MASTER_KEY"},
    }


def write_opencode(models):
    path = ROOT / "opencode.json"
    if path.exists() and "Local gateway" not in path.read_text(encoding="utf-8"):
        print("  opencode.json exists and is yours; left unchanged")
        return
    rea = ["cmd", "/c", "rea", "mcp"] if os.name == "nt" else ["rea", "mcp"]
    enabled = shutil.which("rea") is not None and os.environ.get("REA_MCP", "1") != "0"
    oauth_slots = ["ANTHROPIC_OAUTH_TOKEN"] + [f"ANTHROPIC_OAUTH_TOKEN_{i}" for i in range(2, 10)]
    active_oauth = sum(1 for s in oauth_slots if is_set(os.environ.get(s, "")))
    (HERE / "master.key").write_text(os.environ["LITELLM_MASTER_KEY"], encoding="utf-8")
    state = HERE / "tools.json"
    tools = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    path.write_text(json.dumps({
        "$schema": "https://opencode.ai/config.json",
        "provider": {"gateway": {"npm": "@ai-sdk/openai-compatible", "name": "Local gateway",
            "options": {"baseURL": f"http://127.0.0.1:{PORT}/v1", "apiKey": "{file:./gateway/master.key}"},
            "models": {m["name"]: {"name": m["name"]} for m in models}}},
        "mcp": {"rea": {"type": "local", "command": rea, "enabled": enabled, "environment": tools}},
        "experimental": {
            "oauth_pool": {
                "enabled": True,
                "active_accounts": active_oauth,
                "mode": "multi" if active_oauth > 1 else ("single" if active_oauth == 1 else "none"),
            }
        },
    }, indent=2), encoding="utf-8")


def main():
    load_env()
    if "--dry-run" not in sys.argv:
        prepare_repo()
    providers = json.loads((HERE / "providers.json").read_text(encoding="utf-8"))
    models = available(providers, "--no-check" not in sys.argv)
    if not models:
        sys.exit("No usable models. Add an API key or OAuth token with: setup_gui.bat (Option 2 or 4)")
    config = HERE / "config.generated.json"
    config.write_text(json.dumps(build_config(models), indent=2), encoding="utf-8")
    write_opencode(models)
    print("Models:", ", ".join(m["name"] for m in models))
    if "--dry-run" in sys.argv:
        return
    exe = Path(sys.executable).parent / ("litellm.exe" if os.name == "nt" else "litellm")
    env = {**os.environ, "PYTHONUTF8": "1", "DISABLE_ADMIN_UI": "True"}
    try:
        sys.exit(subprocess.call([str(exe), "--config", str(config), "--host", "127.0.0.1", "--port", str(PORT)], env=env))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
