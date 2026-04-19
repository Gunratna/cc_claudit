import click
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .parser import iter_all_events, iter_events
from .analyzer import redundant_reads, prompt_thrash, tool_hot_paths
from .report import render_markdown


@click.command()
@click.option(
    "--out",
    type=click.Path(),
    help="Write report to file instead of stdout",
)
@click.option(
    "--since",
    type=str,
    help="Start date in YYYY-MM-DD format",
)
@click.option(
    "--last-week",
    is_flag=True,
    help="Analyze only the last 7 days",
)
@click.option(
    "--last-month",
    is_flag=True,
    help="Analyze only the last 30 days",
)
@click.option(
    "--project",
    type=str,
    help="Filter by project hash (partial match)",
)
@click.option(
    "--sample",
    is_flag=True,
    help="Run against samples/synthetic_session.jsonl",
)
@click.option(
    "--tokens-per-read",
    type=int,
    default=500,
    help="Tokens to estimate per Read call",
)
@click.option(
    "--top",
    type=int,
    default=20,
    help="Max rows per table (0 = all)",
)
def main(out, since, last_week, last_month, project, sample, tokens_per_read, top):
    """Analyze Claude Code session waste."""
    # Determine date range
    now = datetime.now(timezone.utc)
    since_dt = None

    if last_week:
        since_dt = now - timedelta(days=7)
    elif last_month:
        since_dt = now - timedelta(days=30)
    elif since:
        try:
            since_dt = datetime.fromisoformat(since + "T00:00:00+00:00")
        except ValueError:
            click.echo(f"Invalid date format: {since}", err=True)
            sys.exit(1)

    # Get events
    if sample:
        sample_path = Path(__file__).parent.parent / "samples" / "synthetic_session.jsonl"
        if not sample_path.exists():
            click.echo(f"Sample file not found: {sample_path}", err=True)
            sys.exit(1)
        events = iter_events(sample_path, since_dt)
        date_from = "sample"
        date_to = "sample"
        n_sessions = 1
    else:
        root = Path.home() / ".claude" / "projects"
        events = iter_all_events(root, since_dt)
        date_from = (since_dt.strftime("%Y-%m-%d") if since_dt else "start")
        date_to = now.strftime("%Y-%m-%d")
        n_sessions = len(list((root.glob("*/"))))

    # Convert events to list to allow multiple passes
    events_list = list(events)
    n_sessions = len(set(e.session_id for e in events_list))

    # Run analyzers
    redundant = redundant_reads(iter(events_list), tokens_per_read)
    thrash = prompt_thrash(iter(events_list))
    hot = tool_hot_paths(iter(events_list))

    # Limit tables if --top specified
    if top > 0:
        redundant["files"] = redundant["files"][:top]
        thrash["sessions"] = thrash["sessions"][:top]

    # Generate report
    meta = {
        "n_sessions": n_sessions,
        "date_from": date_from,
        "date_to": date_to,
        "generated_at": now.strftime("%Y-%m-%d %H:%M UTC"),
    }

    report = render_markdown(redundant, thrash, hot, meta)

    # Output
    if out:
        with open(out, "w") as f:
            f.write(report)
        click.echo(
            f"Wrote report to {out} ({n_sessions} sessions, {redundant['total_est_wasted_tokens']:,} est. wasted tokens)",
            err=True,
        )
    else:
        click.echo(report)
        click.echo(
            f"\n({n_sessions} sessions, {redundant['total_est_wasted_tokens']:,} est. wasted tokens)",
            err=True,
        )


if __name__ == "__main__":
    main()
