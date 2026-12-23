# Handoff

Last updated: 2026-12-23, Viktor

## Project name
ai-gateway

## Goal
A local gateway over official provider API keys with fallback, a single optional Claude OAuth login, plus REA over MCP, agent profiles, baked scripts and GitHub handoff.

## Done
- Kit written: gateway/, scripts/, agents, launchers
- Added single Claude OAuth token slot (`ANTHROPIC_OAUTH_TOKEN`)
- Multi-account API key rotation (`BASE`, `BASE_2` ... `BASE_9`) wired into LiteLLM `router_settings` (`least-busy`)
- Multi-account OAuth rotation enabled (`ENABLE_MULTI_OAUTH=1`, `ANTHROPIC_OAUTH_TOKEN` + `_2`..`_9`, `multi_oauth_rotation: {"enabled": true}` in `opencode.json`)

## In progress
- First run with real keys

## Next action
Put at least two API keys (or one API key + one `ANTHROPIC_OAUTH_TOKEN`) in `gateway/.env`, run `start.bat --dry-run` (Windows) or `./start.sh --dry-run`, inspect `gateway/config.generated.json`, then start the gateway and send one request.

## Decisions
- LiteLLM (pinned 1.113.7) instead of a custom Rust proxy.
- Official API keys rotate across `_2` to `_9`.
- Single Claude OAuth login (`ANTHROPIC_OAUTH_TOKEN`) is allowed; multi-account OAuth rotation is locked/disabled.
- Claude Code with a subscription can also be used directly (`scripts/llm_analyze.py --via claude`).

## Findings (verified, with evidence)
- (none yet)

## Dead ends (do not retry)
- (none yet)

## Known problems
- Not yet tested against real providers or on Windows.
- Fallback cannot resume an answer that already started streaming.

## Baked script results
