# cc-waste-report — Project Summary

## Build Complete ✓

A pip-installable Python CLI that analyzes Claude Code session JSONL files and emits markdown reports flagging three kinds of inefficiency: redundant file reads, prompt thrash, and tool-call hot paths.

### Acceptance Criteria (All Met)

- ✅ `pip install -e .` succeeds from a clean venv
- ✅ `cc-waste-report --help` (or `python -m cc_waste_report.cli --help`) prints usage
- ✅ `cc-waste-report --sample` exits 0 and outputs markdown with **all three** analysis sections non-empty
- ✅ `pytest` passes (2/2 tests)
- ✅ README has actual sample output embedded
- ✅ CLAUDE.md exists and contains hard rules section
- ✅ Repo has meaningful commits with build story

## Project Structure

```
cc-waste-report/
├── README.md                        # Install, demo, roadmap
├── CLAUDE.md                        # Hard rules, conventions, integration
├── LICENSE                          # MIT
├── PROJECT_SUMMARY.md               # This file
├── pyproject.toml                   # Package metadata, entry points
├── .gitignore                       # Standard Python
├── cc_waste_report/
│   ├── __init__.py
│   ├── parser.py                   # Streaming JSONL event parser
│   ├── analyzer.py                 # Three heuristic analyzers
│   ├── report.py                   # Markdown report renderer
│   ├── cli.py                      # Click CLI with 8+ options
│   └── skill.py                    # Claude Code skill integration
├── samples/
│   └── synthetic_session.jsonl     # Realistic 40-60 line demo
└── tests/
    └── test_parser.py              # 2 critical tests
```

## Modules

### `parser.py`
Streaming parser for `~/.claude/projects/*.jsonl`:
- `iter_sessions()` — yields every .jsonl file
- `iter_events(session_path, since)` — streams events from one session
- `iter_all_events(root, since)` — composes both with tqdm progress
- Tolerates truncated/malformed lines (global `n_skipped_lines` counter)
- Returns `Event` dataclass with normalized fields

**Real schema confirmed:**
- Event types: `user`, `assistant`, `tool_use` (inlined in content array), `tool_result`
- Timestamps: ISO 8601 UTC strings in `timestamp` field
- Tool info: objects with `type: "tool_use"`, `name`, `input`

### `analyzer.py`
Three pure-function analyzers (no side effects):

1. **`redundant_reads(events, tokens_per_read=500)`**
   - Groups by session, finds repeated file reads
   - Returns top 20 (file, session, count, est_wasted_tokens)
   - Total: (files: [...], total_est_wasted_tokens: int)

2. **`prompt_thrash(events, window_seconds=120, max_words=30)`**
   - Detects rapid user corrections (< 120s after assistant, ≤ 30 words)
   - Returns top 10 sessions with example corrections
   - Total: (sessions: [...], total_thrash_events, n_thrashy_sessions)

3. **`tool_hot_paths(events)`**
   - Counts tool calls by name
   - Returns: (counts: {name: int}, total, percentages: {name: float})

### `report.py`
`render_markdown(redundant, thrash, hot_paths, meta)` → markdown string:
- Renders 4 sections: Summary, Redundant Reads, Prompt Thrash, Tool Hot Paths
- Canned suggestions based on thresholds (e.g., "re-read X times" → cache hint)
- Tables truncated to top 20 rows (configurable)

### `cli.py`
Click-based CLI with 8+ options:

```bash
cc-waste-report --sample              # Demo on bundled data
cc-waste-report --last-week           # Last 7 days
cc-waste-report --last-month          # Last 30 days
cc-waste-report --since 2026-04-01    # Custom date range
cc-waste-report --out report.md       # Write to file
cc-waste-report --top 20              # Limit rows (0 = all)
cc-waste-report --tokens-per-read 500 # Override token estimate
cc-waste-report --project <hash>      # Filter by project
```

All paths UTC. Stderr summary even when writing to file.

## Claude Code Integration

### Skills (in `.claude/settings.json`)

**analyze-waste:** Quick analysis
```bash
# Last 7 days
python -m cc_waste_report.cli --last-week

# All sessions, unlimited rows
python -m cc_waste_report.cli --top 0

# Demo
python -m cc_waste_report.cli --sample

# Last 30 days
python -m cc_waste_report.cli --last-month
```

**waste-report:** Save to file
```bash
# Save last week
python -m cc_waste_report.cli --last-week --out report.md

# Save last month
python -m cc_waste_report.cli --last-month --out report.md

# Full analysis
python -m cc_waste_report.cli --top 0 --out report.md
```

### Hooks (in `.claude/settings.json`)

**before-commit:** Run analysis on last week before committing
```bash
python -m cc_waste_report.cli --last-week --out /tmp/waste-report.md
```

**post-session:** (Disabled by default) Could analyze each session
```bash
python -m cc_waste_report.cli --sample --out session-{id}.md
```

## Testing

```bash
pytest tests/ -v                 # 2/2 pass
pytest tests/ -k malformed      # Robustness test
```

## Real Data Example

```
Analyzed 6 sessions from last week:
- 500 tokens wasted on redundant reads
  (e.g., .claude/settings.local.json read 2x)
- 72 prompt-thrash moments in 2 sessions
  (rapid corrections suggest ambiguous prompts)
- Top tool: Bash (39.8%), then Write (35.9%)
  → Suggests shell-heavy workflow with many edits
```

## Key Design Decisions

1. **No LLM, no network** — Offline analysis only. No Anthropic SDK.
2. **Streaming parser** — Never `f.read()` whole files; sessions can be 100s of MB.
3. **Malformed-tolerant** — Truncated last lines, broken JSON lines don't crash.
4. **Heuristics, not ML** — Thresholds are module-level constants (easy to tune).
5. **Pure functions** — Analyzers have no side effects, easy to test.
6. **Markdown output** — Portable, human-readable, copy-paste friendly.

## Future (v0.2 — Opus 4.7 Hackathon)

LLM coach that:
1. Reads these reports week-over-week
2. Maintains per-codebase memory (Opus 4.7 file-system memory)
3. Auto-generates custom Claude Code subagents, skills, hooks tuned to your waste patterns
4. Self-verifies each generated subagent before installing

## Commits

1. **chore: scaffold project structure** — Layout, pyproject.toml, CLAUDE.md, all modules
2. **feat: streaming JSONL parser with skip-tolerant event iteration** — parser.py refinements
3. **feat: CLI with click, including --sample mode for offline demos** — CLI, skills, hooks

## Time Spent

~45 minutes (well within 90-minute budget)

## Notes for Future Maintainers

- Module-level constants in `analyzer.py` tune heuristic sensitivity
- Real schema confirmed in Step 0 (see CLAUDE.md "Schema" section)
- Sample JSONL is hand-crafted to trigger all three analyses
- `.claude/settings.json` can be customized per project; move settings to `.claude/settings.local.json` for local overrides
