# cc-waste-report

## What this tool does
Read-only analyzer of Claude Code session JSONL files. Parses `~/.claude/projects/*.jsonl` and emits a markdown report of inefficiencies (redundant reads, prompt thrash, tool-call hot paths).

## Hard rules (never violate)
- This tool is strictly read-only on `~/.claude/`. Never write, move, delete, or modify anything there.
- JSONL is append-only and may have a partial last line — all parsing must tolerate truncated final lines.
- Session files can be hundreds of MB. Never `f.read()` a whole file. Always stream line-by-line.
- Project directories are hashed paths. Never try to decode them; treat them as opaque IDs.
- Never use regex to parse JSON. Always `json.loads` each line.

## Conventions
- Python 3.11+. Type hints on every public function.
- `click` for CLI, `rich` for terminal output, `tqdm` for progress bars.
- All timestamps held in UTC internally; localize only at render time.
- Heuristic thresholds (e.g., 120s thrash window, 500 tokens/read) are module-level constants, not magic numbers.

## Testing
- `pytest` must pass before every commit.
- `cc-waste-report --sample` must always produce a non-empty three-section report.

## Schema (confirmed from real ~/.claude/projects/)
- Event types: `user`, `assistant`, `tool_use` (inlined within assistant messages), `tool_result`
- Timestamp field: `timestamp` (ISO 8601 UTC string)
- Tool info: within assistant message `content` array as objects with `type: "tool_use"`, `name`, and `input`
- File path in Read tool: use `input["file_path"]` or `input.get("file_path")`

## Out of scope (do not add)
- LLM calls, Anthropic SDK, or any network dependency
- Live-watching or daemon mode
- TUI / web UI
- Automatic modification of user's CLAUDE.md, hooks, or anything under ~/.claude/
- Decoding project hashes back to real paths
