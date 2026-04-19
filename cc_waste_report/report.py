from datetime import datetime


def render_markdown(redundant: dict, thrash: dict, hot_paths: dict, meta: dict) -> str:
    """Render analysis results as markdown report."""
    n_sessions = meta.get("n_sessions", 0)
    date_from = meta.get("date_from", "N/A")
    date_to = meta.get("date_to", "N/A")
    generated_at = meta.get("generated_at", "")

    total_wasted_tokens = redundant.get("total_est_wasted_tokens", 0)
    total_thrash = thrash.get("total_thrash_events", 0)
    n_thrashy_sessions = thrash.get("n_thrashy_sessions", 0)

    # Get top tool
    counts = hot_paths.get("counts", {})
    percentages = hot_paths.get("percentages", {})
    top_tool = max(counts, key=counts.get) if counts else "N/A"
    top_tool_pct = percentages.get(top_tool, 0) if counts else 0

    # Build markdown
    lines = [
        "# Claude Code Waste Report",
        "",
        f"_Generated {generated_at} · {n_sessions} sessions · {date_from} → {date_to}_",
        "",
        "## Summary",
        "",
        f"- **{total_wasted_tokens:,}** tokens likely wasted on redundant reads",
        f"- **{total_thrash}** prompt-thrash moments across **{n_thrashy_sessions}** sessions",
        f"- Top tool: **{top_tool}** ({top_tool_pct}% of tool calls)",
        "",
    ]

    # Redundant reads section
    lines.append("## Redundant Reads")
    lines.append("")
    files = redundant.get("files", [])
    if files:
        lines.append("| File | Session | Times Read | Est. Tokens Wasted |")
        lines.append("|---|---|---|---|")
        for file_info in files[:20]:
            lines.append(
                f"| `{file_info['path'][:50]}` | {file_info['session_id'][:8]} | "
                f"{file_info['read_count']} | {file_info['est_tokens_wasted']:,} |"
            )
    else:
        lines.append("No redundant reads detected.")
    lines.append("")

    # Prompt thrash section
    lines.append("## Prompt Thrash (top 10 sessions)")
    lines.append("")
    sessions = thrash.get("sessions", [])
    if sessions:
        lines.append("| Session | Thrash Count | Example |")
        lines.append("|---|---|---|")
        for sess in sessions[:10]:
            example = sess.get("example_correction", "").replace("|", "\\|")
            lines.append(
                f"| {sess['session_id'][:8]} | {sess['thrash_count']} | {example[:50]} |"
            )
    else:
        lines.append("No prompt thrash detected.")
    lines.append("")

    # Tool hot paths section
    lines.append("## Tool Hot Paths")
    lines.append("")
    if counts:
        lines.append("| Tool | Calls | % |")
        lines.append("|---|---|---|")
        sorted_tools = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        for tool, count in sorted_tools[:20]:
            pct = percentages.get(tool, 0)
            lines.append(f"| {tool} | {count} | {pct}% |")
    else:
        lines.append("No tool calls recorded.")
    lines.append("")

    # Suggestions
    lines.append("## Suggestions")
    lines.append("")
    suggestions = []

    # Check thresholds
    if any(f["read_count"] >= 5 for f in files):
        file_with_many = next(f for f in files if f["read_count"] >= 5)
        suggestions.append(
            f"You re-read `{file_with_many['path']}` {file_with_many['read_count']}× across sessions. "
            "Consider adding its key facts to CLAUDE.md or writing a PreToolUse hook that caches it."
        )

    if total_thrash >= 20:
        suggestions.append(
            "High prompt thrash suggests sessions often start with ambiguous prompts. "
            "Try front-loading more context in your opening message."
        )

    if top_tool == "Read" and top_tool_pct >= 50:
        suggestions.append(
            "Over half your tool calls are `Read`. You may be under-using `Grep`/`Glob` for search."
        )

    if not suggestions:
        suggestions.append("No major inefficiencies detected. Nice CLAUDE.md.")

    for suggestion in suggestions:
        lines.append(f"- {suggestion}")

    lines.append("")
    lines.append(
        "_See all data: re-run with `--out full.md --top 0` to view all rows without limit._"
    )

    return "\n".join(lines)
