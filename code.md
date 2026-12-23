# ai-gateway: what is left to do

The code is packaged in `ai-gateway.zip`, but the gateway has not been run yet.

## Setup and first test (task 5)

- [ ] Put the files in a private GitHub repository and clone it to a short path such as `C:\ai`. Handoff commits only work in a Git clone.
- [ ] Set `git config --global user.name` and `user.email`.
- [ ] Add keys for at least two providers (or one provider key + one Claude OAuth token in `ANTHROPIC_OAUTH_TOKEN`): `start.bat login` (Windows) or `sh start.sh login` (Linux/macOS). On Linux/macOS, install Git and Python 3.10+ first.
- [ ] Set a spending limit with each provider. A fallback can move from a free model to a paid one.
- [ ] Start the gateway with `start.bat` or `sh start.sh`.
- [ ] Check the startup output. When the model check succeeds, models an API key can't access are listed as "hidden" (OAuth tokens skip the standard model-list check).
- [ ] Send one request to a model from each configured provider.

## Settings

- [ ] Check the model IDs in `gateway/providers.json`. If you use OpenRouter, replace `openrouter/REPLACE_ME:free`.
- [ ] In `gateway/.env`, set `HANDOFF_EVERY` and `HANDOFF_PUSH` to suit how often you want commits and pushes.
- [ ] Confirm `ENABLE_MULTI_OAUTH=0` remains set (multi-account OAuth rotation is locked/disabled).

## Tools and client (task 6, optional for the first test)

- [ ] Run `start.bat tools` or `sh start.sh tools` for the reverse engineering tools. On Linux/macOS, install Node.js first.
- [ ] Connect OpenCode or Cline.

## Task board

- [ ] Review tasks 1–4 (currently `review` in `TASKS.md`).
- [ ] Move task 5 (`gateway/.env` setup and two-provider test) to `doing`/`done` once verified, then tackle task 6.

## If something fails

Copy the error message, **remove any keys or tokens**, and paste it into the chat.
