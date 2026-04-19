# cc-waste-report — Build Plan

**Goal:** Ship a pip-installable Python CLI that reads Claude Code session JSONL files from `~/.claude/projects/` and emits a markdown report surfacing three kinds of inefficiency: redundant file reads, prompt thrash, and tool-call hot paths. Open-source under MIT on GitHub.

**Time budget:** ~90 minutes.

**Hard constraints (do not violate):**
- Pure offline parser. No LLM calls. No network. No auth.
- Read-only on `~/.claude/`. Never write, move, or delete anything there.
- Python 3.11+.
- One coherent commit sequence (not one giant squashed commit). Meaningful commit messages per step.

---

## Step 0 — Inspect the real schema before writing the parser

**Do this first.** Do not assume field names. Run:

```bash
ls ~/.claude/projects/ | head
ls ~/.claude/projects/$(ls ~/.claude/projects/ | head -n1)/ | head -20
head -5 $(find ~/.claude/projects -name "*.jsonl" | head -n1) | python3 -m json.tool
```

Read the actual structure. In particular confirm:
- The `type` field values (likely `"human"`/`"user"`, `"assistant"`, `"tool_use"`, `"tool_result"` — but verify)
- Whether tool_use events are standalone lines or nested inside assistant messages
- The timestamp field name (`timestamp`, `created_at`, etc.)
- The tool input structure — for the `Read` tool, confirm the file path key (likely `file_path`)

**Adjust the parser in Step 3 to match the real schema, not the guesses in this document.** If a field name differs, follow the real one.

---

## Step 1 — Project skeleton

Create this exact layout:

```
cc-waste-report/
├── README.md
├── CLAUDE.md
├── LICENSE                 (MIT, current year)
├── pyproject.toml
├── .gitignore              (standard Python)
├── cc_waste_report/
│   ├── __init__.py         (exposes __version__ = "0.1.0")
│   ├── parser.py
│   ├── analyzer.py
│   ├── report.py
│   └── cli.py
├── samples/
│   └── synthetic_session.jsonl
└── tests/
    └── test_parser.py
```

`pyproject.toml` must expose a console script:

```toml
[project.scripts]
cc-waste-report = "cc_waste_report.cli:main"
```

Use `hatchling` as the build backend. Runtime dependencies: `click`, `rich`, `tqdm`. Dev dependency: `pytest`.

**Commit 1:** "chore: scaffold project structure"

---

## Step 2 — `parser.py`

A generator that walks `~/.claude/projects/` and yields normalized events.

```python
@dataclass
class Event:
    session_id: str
    project_hash: str
    ts: datetime                    # UTC
    kind: Literal["user", "assistant", "tool_use", "tool_result"]
    tool_name: str | None           # populated for tool_use
    tool_input: dict | None         # populated for tool_use
    text: str | None                # populated for user/assistant
    raw: dict                       # the original line
```

Public functions:

- `iter_sessions(root: Path = ~/.claude/projects) -> Iterator[Path]` — yields every `.jsonl` file under root
- `iter_events(session_path: Path, since: datetime | None = None) -> Iterator[Event]` — streams events from one session file
- `iter_all_events(root, since) -> Iterator[Event]` — composes the two, wraps the outer loop in `tqdm` for progress

Requirements:
- Stream line-by-line. Never `f.read()` the whole file — sessions can be hundreds of MB.
- Wrap each `json.loads` in try/except. A malformed or truncated last line must not crash the parser.
- Track and expose `n_skipped_lines` as a module-level counter or returned stat.
- `project_hash` is the parent directory name. Do not try to decode it — treat as opaque.
- All timestamps converted to UTC internally.

**Commit 2:** "feat: streaming JSONL parser with skip-tolerant event iteration"

---

## Step 3 — `analyzer.py`

Three pure functions. Each takes an iterable of `Event` and returns a dict. No side effects.

### `redundant_reads(events, tokens_per_read: int = 500) -> dict`

Group events by `session_id`. Within each session, find `tool_use` events with `tool_name == "Read"` whose file path repeats. Emit one row per (file, session) pair where `read_count > 1`.

Return:
```python
{
    "files": [
        {"path": str, "session_id": str, "read_count": int, "est_tokens_wasted": int},
        ...
    ],  # sorted desc by est_tokens_wasted, top 20
    "total_est_wasted_tokens": int,
}
```

Estimate: `est_tokens_wasted = (read_count - 1) * tokens_per_read`.

### `prompt_thrash(events, window_seconds: int = 120, max_words: int = 30) -> dict`

Per session, count "thrash events": cases where a user message is sent within `window_seconds` of the previous assistant response AND the user message has ≤ `max_words` words. These likely indicate the user correcting Claude.

Return:
```python
{
    "sessions": [
        {"session_id": str, "thrash_count": int, "example_correction": str},
        ...
    ],  # top 10 sessions by thrash_count
    "total_thrash_events": int,
    "n_thrashy_sessions": int,
}
```

### `tool_hot_paths(events) -> dict`

Count every `tool_use` event by `tool_name`.

Return:
```python
{
    "counts": {tool_name: int, ...},
    "total": int,
    "percentages": {tool_name: float, ...},  # 0-100, rounded to 1 decimal
}
```

All three functions must handle the case of zero matching events gracefully (empty lists / zero counts, never crash).

**Commit 3:** "feat: three heuristic analyzers (redundant reads, prompt thrash, tool hot paths)"

---

## Step 4 — `report.py`

```python
def render_markdown(redundant: dict, thrash: dict, hot_paths: dict, meta: dict) -> str
```

`meta` contains: `{"n_sessions": int, "date_from": str, "date_to": str, "generated_at": str}`.

Output structure:

```markdown
# Claude Code Waste Report

_Generated {generated_at} · {n_sessions} sessions · {date_from} → {date_to}_

## Summary

- **{total_est_wasted_tokens:,}** tokens likely wasted on redundant reads
- **{total_thrash_events}** prompt-thrash moments across **{n_thrashy_sessions}** sessions
- Top tool: **{top_tool}** ({top_tool_pct}% of tool calls)

## Redundant Reads

| File | Session | Times Read | Est. Tokens Wasted |
|---|---|---|---|
| ... | ... | ... | ... |

## Prompt Thrash (top 10 sessions)

| Session | Thrash Count | Example |
|---|---|---|
| ... | ... | ... |

## Tool Hot Paths

| Tool | Calls | % |
|---|---|---|
| ... | ... | ... |

## Suggestions

{suggestions based on thresholds, see below}
```

**Suggestions block** — canned strings keyed to thresholds, no LLM:

- If any file has `read_count >= 5`: "You re-read `<file>` N× across sessions. Consider adding its key facts to CLAUDE.md or writing a PreToolUse hook that caches it."
- If `total_thrash_events >= 20`: "High prompt thrash suggests sessions often start with ambiguous prompts. Try front-loading more context in your opening message."
- If top tool is `Read` and `>= 50%`: "Over half your tool calls are `Read`. You may be under-using `Grep`/`Glob` for search."
- If no notable issues: "No major inefficiencies detected. Nice CLAUDE.md."

Truncate the three tables to top 20 rows each. Add a footer: `_See all data: re-run with --out full.md --top 0_`.

**Commit 4:** "feat: markdown report renderer with canned suggestions"

---

## Step 5 — `cli.py`

Use `click`. Implement:

```
cc-waste-report                          # last 7 days, print to stdout
cc-waste-report --out report.md
cc-waste-report --since 2026-04-01
cc-waste-report --last-week
cc-waste-report --last-month
cc-waste-report --project <partial-hash>
cc-waste-report --sample                 # run against samples/synthetic_session.jsonl
cc-waste-report --tokens-per-read 500
cc-waste-report --top 20                 # max rows per table (0 = all)
```

`--sample` is mandatory — it's what makes the README demo reproducible for anyone.

On exit, print a one-line summary to stderr even when writing to a file: e.g., `Wrote report to report.md (14 sessions, 42,000 est. wasted tokens)`.

**Commit 5:** "feat: CLI with click, including --sample mode for offline demos"

---

## Step 6 — `samples/synthetic_session.jsonl`

Hand-write a realistic ~40–60-line session. Must contain:

- 2 user messages, 2 assistant responses (one longer, one short)
- 4 `tool_use` events, **2 of which** `Read` the same file (`/tmp/schema.sql`) — triggers redundant-reads
- 1 short user message (< 15 words) sent within 60s of an assistant response — triggers thrash
- A mix of tool_names: Read, Edit, Bash, Grep

Match whatever schema you confirmed in Step 0. `cc-waste-report --sample` must produce a non-empty report with **all three sections populated**.

**Commit 6:** "test: synthetic sample session for reproducible demo"

---

## Step 7 — `tests/test_parser.py`

Minimum two tests:

1. `test_parser_handles_sample`: parse `samples/synthetic_session.jsonl`, assert event count > 0 and that each event kind is represented at least once.
2. `test_parser_tolerates_malformed_last_line`: create a temp copy of the sample with `\n{"broken":` appended. Parser must complete without raising, and `n_skipped_lines` should be ≥ 1.

Run `pytest` before next commit.

**Commit 7:** "test: parser tolerates malformed JSONL lines"

---

## Step 8 — `CLAUDE.md`

Put this in the repo root, verbatim:

```markdown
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

## Out of scope (do not add)
- LLM calls, Anthropic SDK, or any network dependency
- Live-watching or daemon mode
- TUI / web UI
- Automatic modification of user's CLAUDE.md, hooks, or anything under ~/.claude/
- Decoding project hashes back to real paths
```

**Commit 8:** "docs: CLAUDE.md with hard rules and conventions"

---

## Step 9 — `README.md`

Structure:

```markdown
# cc-waste-report

**Find tokens your Claude Code sessions are wasting.**

A read-only CLI that parses `~/.claude/projects/*.jsonl` and flags three kinds of inefficiency: redundant file reads, prompt thrash, and tool-call hot paths. No LLM, no network — pure local analysis.

## Install

    pip install cc-waste-report       # once published to PyPI
    # or from source:
    pip install git+https://github.com/<you>/cc-waste-report

## Quick start

    cc-waste-report --sample          # try it on the bundled synthetic session
    cc-waste-report --last-week       # scan your real sessions
    cc-waste-report --out report.md   # write to file

## Sample output

<paste actual markdown output from `cc-waste-report --sample` here, indented or in a fenced block>

## How it works

1. Walks `~/.claude/projects/` and streams every `.jsonl` session file.
2. Runs three heuristic analyzers over the event stream.
3. Renders a markdown report with summary, ranked tables, and actionable suggestions.

## Roadmap

**v0.2 — LLM coach** (planned, Claude Opus 4.7 hackathon week): reads these reports week over week, maintains per-codebase memory using 4.7's improved file-system memory, and auto-generates custom Claude Code subagents, skills, and hooks calibrated to your top waste patterns. Self-verifies each generated subagent against historical sessions before installing.

## License

MIT
```

**Commit 9:** "docs: README with install, demo, sample output, and v0.2 roadmap"

---

## Step 10 — Record a demo GIF (optional but high-impact)

If time allows, record `cc-waste-report --sample` running end-to-end (use `asciinema` → `agg`, or `vhs`, or any screen-recorder → GIF). Embed at the top of README.md. Commit.

**Commit 10:** "docs: add demo GIF to README"

---

## Acceptance criteria (done = ALL of these true)

- [ ] `pip install -e .` succeeds from a clean venv
- [ ] `cc-waste-report --help` prints usage
- [ ] `cc-waste-report --sample` exits 0 and outputs markdown with **all three** analysis sections non-empty
- [ ] `pytest` passes
- [ ] README has actual sample output embedded (not a placeholder)
- [ ] CLAUDE.md exists and contains the "Hard rules" section
- [ ] Repo is public on GitHub, MIT-licensed, has 8+ commits, and the commit history tells the build story
- [ ] README's roadmap section explicitly names Claude Opus 4.7 and file-system memory

---

## Explicit anti-scope (STOP if you catch yourself adding any of these)

- ❌ Any LLM / Anthropic SDK / network call
- ❌ Live-watching, daemon, or inotify mode
- ❌ TUI, web dashboard, or Textual app
- ❌ User config files or settings
- ❌ Output formats other than markdown
- ❌ Decoding project hashes back to filesystem paths
- ❌ Auto-editing the user's CLAUDE.md, hooks, or anything in `~/.claude/`
- ❌ Any "AI-powered" features — that's v0.2, not v0.1

All of the above are hackathon scope. v0.1 is shippable in 90 minutes precisely because it has none of them.
