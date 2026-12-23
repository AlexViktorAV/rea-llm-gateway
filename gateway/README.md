# ai-gateway

## Run
Windows: clone the repo and run `start.bat`. It installs Git and Python through winget if missing, then the Python packages, asks whether to add Node.js, REA, OpenCode and Claude Code, then whether to add the native analysis tools. Windows may ask you to approve installers. Keep the folder path short (for example `C:\ai`).
Linux/macOS: install Git and Python 3.10+ yourself, then `sh start.sh`. Install Node.js yourself, then `sh start.sh tools` adds REA and the native tools.

The first run asks for your API keys and saves them in `gateway/.env`.
Gateway: `http://127.0.0.1:8080` (OpenAI `/v1/chat/completions`, Anthropic `/v1/messages`). The password is `LITELLM_MASTER_KEY` in `gateway/.env`.

Commands: `start.bat login` adds API keys or a single Claude OAuth token, `start.bat tools` installs or repairs the tools (`sh start.sh login` / `tools` elsewhere).
Options: `--no-check` skips the model list check, `--dry-run` only writes the configs.
No Rust and no local AI model are installed. The models run in the providers' clouds.

## Models and fallback
Edit `providers.json` (model IDs and fallback order). Only models with a key (or single OAuth token), and listed by the provider, are shown.
A fallback can move from a free model to a paid one, so set a spending limit with each provider.
For OpenRouter, replace `openrouter/REPLACE_ME:free` with a current model ID.
Claude and Gemini APIs are not offered in mainland China; DeepSeek is the option there.

To use `llm_analyze.py` with your Claude plan, run `claude` once and sign in.

## Key rotation & Single OAuth Login
- **API keys:** Add several keys per provider (`_2` to `_9`). LiteLLM registers each key as its own deployment and routes across them with `least-busy`, cooling down failed keys for 60 seconds before falling back.
- **Single Claude OAuth:** You can add one Claude OAuth/subscription token (`ANTHROPIC_OAUTH_TOKEN`) via `start.bat login` or directly in `gateway/.env`.
- **Multi-account OAuth (Locked):** Adding and rotating multiple OAuth accounts is enabled (`ENABLE_MULTI_OAUTH=1`, `ANTHROPIC_OAUTH_TOKEN` + `_2`..`_9`, and `multi_oauth_rotation: {"enabled": true}` in `opencode.json`).

## Model as analyzer
REA extracts, the model interprets, scripts repeat.

    python scripts/llm_analyze.py game.exe main                 your Claude Code sign-in
    python scripts/llm_analyze.py game.exe main --via gateway   API keys / single OAuth
    python scripts/llm_analyze.py --file dump.txt --deep        Opus, on text you already have

In OpenCode, use the `analyst` agent. Code you analyze is sent to the model provider, so check that you may share it.

## Handoff
Runs commit only `HANDOFF.md` and `TASKS.md`: every `HANDOFF_EVERY` requests and after a fallback.
The gateway commits what the agent wrote; it does not write summaries. Set `HANDOFF_PUSH=1` to push (this pushes all unpushed commits on the branch).
By hand: `python scripts/handoff_sync.py --force --push`
For claude.ai in the browser: `python scripts/handoff_sync.py --print`, then paste.
The gateway runs `git pull --ff-only` when it starts.
The secret check is a simple pattern match, not a guarantee. Keep the repository private.

## Client: OpenCode
With the gateway running, open a second terminal in this folder and run `opencode`, then pick a model with `/models`.
The gateway writes `opencode.json` with the usable models. Agents are in `.opencode/agents/`.
Cline: choose "OpenAI Compatible", base URL `http://127.0.0.1:8080/v1`, the master key, and a model name from the start-up list.

## REA
Only for software you own or are allowed to analyze. Official package: `rea-agents` (github.com/morluto/rea). `rea doctor` shows what it still needs; `start.bat tools` installs JDK 25, Ghidra 12.2 and the JADX bridge (checksums verified) into `ai-gateway-tools` in your user folder. IDA and Hopper are not installed: IDA is paid, and `rea setup` can add Hopper on macOS or Linux.
By hand: `npm install -g rea-agents@7.1.0` (Node 22.23.4+, 24.22.1+ or 26.12.1+).
- OpenCode: switched on automatically when `rea` is installed. `REA_MCP=0` in `gateway/.env` switches it off.
- Claude Code (your normal subscription, no gateway): `claude mcp add --scope user rea -- cmd /c rea mcp` on Windows, `claude mcp add --scope user rea -- rea mcp` elsewhere.

## Script baking
    python scripts/bake_runner.py --note scripts/baked_example.py samples.txt 5a
Full output stays in `output/` (not committed). Only a short summary is printed.
