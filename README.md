# cc-waste-report

**Find tokens your Claude Code sessions are wasting.**

A read-only CLI that parses `~/.claude/projects/*.jsonl` and flags three kinds of inefficiency: redundant file reads, prompt thrash, and tool-call hot paths. No LLM, no network — pure local analysis.

## Install

```bash
pip install -e .                    # install from source
# or from PyPI once published:
pip install cc-waste-report
```

## Quick start

```bash
cc-waste-report --sample            # try it on the bundled synthetic session
cc-waste-report --last-week         # scan your real sessions from the past week
cc-waste-report --out report.md     # write to file
cc-waste-report --since 2026-04-01  # analyze from a specific date
```

## Sample output

```markdown
# Claude Code Waste Report

_Generated 2026-04-20 12:34 UTC · 1 sessions · sample → sample_

## Summary

- **500** tokens likely wasted on redundant reads
- **1** prompt-thrash moments across **1** sessions
- Top tool: **Read** (33.3% of tool calls)

## Redundant Reads

| File | Session | Times Read | Est. Tokens Wasted |
|---|---|---|---|
| `/tmp/schema.sql` | sample-001 | 2 | 500 |

## Prompt Thrash (top 10 sessions)

| Session | Thrash Count | Example |
|---|---|---|
| sample-001 | 1 | read that file again |

## Tool Hot Paths

| Tool | Calls | % |
|---|---|---|
| Read | 2 | 33.3% |
| Grep | 1 | 16.7% |
| Bash | 1 | 16.7% |
| Edit | 1 | 16.7% |

## Suggestions

- You re-read `/tmp/schema.sql` 2× across sessions. Consider adding its key facts to CLAUDE.md or writing a PreToolUse hook that caches it.

_See all data: re-run with `--out full.md --top 0` to view all rows without limit._
```

## How it works

1. Walks `~/.claude/projects/` and streams every `.jsonl` session file.
2. Runs three heuristic analyzers over the event stream:
   - **Redundant reads**: Flags files read multiple times in a session
   - **Prompt thrash**: Detects rapid user corrections (short messages sent within seconds of assistant responses)
   - **Tool hot paths**: Shows which tools dominate your workflow
3. Renders a markdown report with summary, ranked tables, and actionable suggestions.

## Options

```
--sample               Run against samples/synthetic_session.jsonl
--out FILE            Write report to file (default: stdout)
--since DATE          Start from YYYY-MM-DD (default: all time)
--last-week           Analyze only the past 7 days
--last-month          Analyze only the past 30 days
--project HASH        Filter by project hash (partial match)
--tokens-per-read N   Tokens per Read call (default: 500)
--top N               Max rows per table (0 = all, default: 20)
--help                Show help text
```

## Roadmap

**v0.2 — LLM coach** (planned, Claude Opus 4.7 hackathon week):
Reads these reports week over week, maintains per-codebase memory using 4.7's improved file-system memory, and auto-generates custom Claude Code subagents, skills, and hooks calibrated to your top waste patterns. Self-verifies each generated subagent against historical sessions before installing.

## License

MIT
