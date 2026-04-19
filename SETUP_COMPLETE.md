# cc-waste-report — Setup Complete ✓

## Project Built Successfully!

Your Claude Code session waste analyzer is ready to use. This project analyzes `~/.claude/projects/*.jsonl` files to detect inefficiencies like redundant file reads, prompt thrash, and tool call patterns.

---

## Quick Start

### Run Sample Demo
```bash
python -m cc_waste_report.cli --sample
```

### Analyze Your Real Sessions
```bash
python -m cc_waste_report.cli --last-week              # Last 7 days
python -m cc_waste_report.cli --last-month             # Last 30 days
python -m cc_waste_report.cli --top 0                  # All data, unlimited rows
python -m cc_waste_report.cli --out report.md          # Save to file
```

### Run Tests
```bash
python -m pytest tests/ -v                             # 2/2 tests pass
```

---

## Claude Code Skills & Hooks

### Available Skills

Located in `.claude/settings.json`. These are custom skills that enhance your Claude Code workflow.

**1. analyze-waste** — Quick analysis commands
```
analyze-waste quick   → Last 7 days analysis (default)
analyze-waste month   → Last 30 days
analyze-waste full    → All sessions with unlimited rows
analyze-waste sample  → Demo on bundled data
```

**2. waste-report** — Generate and save reports
```
waste-report week     → Save last week to report.md
waste-report month    → Save last month to report.md
waste-report all      → Full analysis to report.md
```

### Available Hooks

Located in `.claude/settings.json`. These are automated tasks that run at key points.

**before-commit** (currently enabled)
- Runs: `python -m cc_waste_report.cli --last-week --out /tmp/waste-report.md`
- When: Before each git commit
- Purpose: Flag waste patterns before committing code

**post-session** (disabled by default)
- Runs: `python -m cc_waste_report.cli --sample`
- When: After each Claude Code session completes
- To enable: Set `"enabled": true` in `.claude/settings.json`

---

## What Gets Analyzed

### 1. Redundant Reads
Files you read multiple times in the same session.
- **Why it matters**: Each read consumes tokens. If you keep reading the same schema, cache it in CLAUDE.md or a hook.
- **Threshold**: ≥5 reads → suggestion to add to CLAUDE.md

### 2. Prompt Thrash
Rapid user corrections (short messages within 2 minutes of assistant responses).
- **Why it matters**: Suggests your initial prompts are ambiguous. Front-load context.
- **Threshold**: ≥20 thrash events → suggestion to improve prompts

### 3. Tool Hot Paths
Which tools dominate your workflow.
- **Why it matters**: If 50%+ of calls are `Read`, you might under-use `Grep`/`Glob`.
- Shows: Bash, Write, Edit, Read, Grep, Glob, and custom tools

---

## Example Report

```markdown
# Claude Code Waste Report

Generated 2026-04-19 21:00 UTC · 6 sessions · Last 7 days

## Summary
- **500** tokens likely wasted on redundant reads
- **72** prompt-thrash moments across 2 sessions
- Top tool: **Bash** (39.8% of tool calls)

## Redundant Reads
Files you repeatedly read in the same session.

## Prompt Thrash
Sessions with rapid corrections — your prompts might be unclear.

## Tool Hot Paths
Breakdown of which Claude Code tools you use most.

## Suggestions
- Concrete hints based on thresholds (e.g., "cache frequently-read files")
```

---

## Installation

The package is already installed in editable mode:
```bash
pip install -e .
```

To install globally once published to PyPI:
```bash
pip install cc-waste-report
```

---

## Files Overview

- **parser.py** — Streaming JSONL parser (handles 100s of MB safely)
- **analyzer.py** — Three heuristic analyzers (redundant reads, thrash, tool paths)
- **report.py** — Markdown renderer with canned suggestions
- **cli.py** — Click-based CLI with 8 options
- **skill.py** — Claude Code skill integration hooks
- **samples/synthetic_session.jsonl** — Hand-crafted demo with all three analyses
- **tests/test_parser.py** — 2 critical tests (malformed line handling)

---

## Commit History

```
4892d31 docs: comprehensive project summary with design decisions and roadmap
5765ee8 feat: CLI with click, including --sample mode for offline demos
671ecfa feat: streaming JSONL parser with skip-tolerant event iteration
3826540 chore: scaffold project structure
```

---

## Next Steps (v0.2 Roadmap)

Claude Opus 4.7 hackathon week:
1. Read these waste reports week-over-week
2. Maintain per-codebase memory (using Opus 4.7's file-system memory)
3. Auto-generate custom Claude Code subagents, skills, hooks tuned to your patterns
4. Self-verify each generated agent before installing

---

## Key Features

✅ **Read-only** — Never touches your ~/.claude/ directory
✅ **Offline** — No LLM calls, no network, no dependencies
✅ **Streaming** — Handles 100s of MB sessions line-by-line
✅ **Robust** — Tolerates malformed/truncated JSONL lines
✅ **Extensible** — All thresholds are tunable module constants
✅ **Integrated** — Built-in Claude Code skills and hooks

---

## Troubleshooting

### "python -m cc_waste_report.cli" command not found?
```bash
python -m cc_waste_report.cli --help        # Use this instead of cc-waste-report
```

### Want to customize thresholds?
Edit `cc_waste_report/analyzer.py` module-level constants:
```python
TOKENS_PER_READ = 500                # Adjust estimate per Read call
THRASH_WINDOW_SECONDS = 120          # Time window for rapid corrections
THRASH_MAX_WORDS = 30                # Max words to count as "thrash"
```

### Hooks not running?
Check `.claude/settings.json`:
```json
"hooks": {
  "before-commit": {
    "enabled": true,  // ← Make sure this is true
    "command": "..."
  }
}
```

---

## License

MIT — Use freely, modify, share.

---

**Enjoy your waste analysis! 🚀**

Questions? Check [README.md](README.md), [CLAUDE.md](CLAUDE.md), or [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md).
