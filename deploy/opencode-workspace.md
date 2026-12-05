# Workspace path rules (OpenCode engine)

- Your **workspace root is the Obsidian vault**. All vault paths are relative
  to it: `MEMORY.md`, `.session/handoff.md`, `daily/2026-12-05.md`,
  `goals/3-weekly.md`, `.claude/skills/…`.
- Documentation written for the old layout uses a `vault/` prefix
  (`vault/MEMORY.md`, `vault/.claude/...`). When you see that prefix here,
  drop it: the file is at the workspace root.
- The d-brain **code** lives at `/app`. When a skill says
  `uv run --project .. python -m d_brain.cron ...`, run it with
  `--project /app` instead: `uv run --project /app python -m d_brain.cron ...`.
- Do not move, rename or delete files outside the vault. `/opt/syncthing` is
  the Syncthing tree that contains this vault; treat the rest of it as
  read-only and out of scope.
