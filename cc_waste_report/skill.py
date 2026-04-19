"""
Claude Code skill for cc-waste-report analysis.

This module provides hooks and utilities for integrating cc-waste-report
with Claude Code workflows.
"""

from pathlib import Path
from .cli import main as cli_main


def get_skill_definition():
    """Return the skill definition for Claude Code integration."""
    return {
        "name": "cc-waste-report",
        "description": "Analyze Claude Code session waste patterns (redundant reads, prompt thrash, tool hot paths)",
        "version": "0.1.0",
        "commands": [
            {
                "name": "analyze-week",
                "description": "Quick analysis of last 7 days",
                "action": lambda: cli_main(["--last-week"], standalone_mode=False),
            },
            {
                "name": "analyze-month",
                "description": "Full analysis of last 30 days",
                "action": lambda: cli_main(["--last-month"], standalone_mode=False),
            },
            {
                "name": "analyze-all",
                "description": "Full analysis of all sessions with unlimited rows",
                "action": lambda: cli_main(["--top", "0"], standalone_mode=False),
            },
            {
                "name": "demo",
                "description": "Run on sample data for demo",
                "action": lambda: cli_main(["--sample"], standalone_mode=False),
            },
            {
                "name": "save-week",
                "description": "Save last week analysis to report.md",
                "action": lambda: cli_main(
                    ["--last-week", "--out", "report.md"], standalone_mode=False
                ),
            },
        ],
    }


def on_before_commit():
    """Hook: Run analysis before committing."""
    import sys
    from .cli import main

    try:
        main(["--last-week", "--out", "/tmp/waste-report.md"], standalone_mode=False)
        print("\n✓ Waste analysis saved to /tmp/waste-report.md")
        print("  Review with: cat /tmp/waste-report.md")
    except Exception as e:
        print(f"⚠ Waste analysis failed: {e}", file=sys.stderr)


def on_after_session(session_id: str):
    """Hook: Run analysis for a specific session."""
    import sys
    from .cli import main

    try:
        main(["--sample", f"--out", f"session-{session_id}.md"], standalone_mode=False)
        print(f"\n✓ Session analysis saved to session-{session_id}.md")
    except Exception as e:
        print(f"⚠ Session analysis failed: {e}", file=sys.stderr)
