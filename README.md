# Shared AI workflow

**AI assistants: read [AGENTS.md](AGENTS.md) first and follow it.**

## Make the template (once)
1. Create a private repository, for example `ai-workflow-template`.
2. Upload all these files to its top level.
3. Open Settings > General and tick **Template repository**.
4. Keep project work out of the template.

## Start a new project
1. Open the template and click **Use this template > Create a new repository**.
2. Name it after the project and choose **Private**.
3. For a team, invite each person under Settings > Collaborators.
4. If Claude can access only selected repositories, add the new one to the list.
5. Start a session. The AI will ask for the goal and fill in the notes.

## Claude chat
1. Sign in to your own account.
2. Add from GitHub and select AGENTS.md, HANDOFF.md, TASKS.md and your task files.
3. Send the start prompt from PROMPTS.md.
4. Copy the updated files back into GitHub and commit.
5. In a project, press Sync now before the next session.

## Coding agent (Codex, Antigravity and others)
1. Clone the repository and open the folder in the agent.
2. Send the start prompt from PROMPTS.md.
3. Review the changes, then commit and push.

## Daily rule
Pull before you start. Update HANDOFF.md as you go. Commit and push when you stop.
