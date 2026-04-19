import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator, Literal, Optional
from tqdm import tqdm

n_skipped_lines = 0


@dataclass
class Event:
    session_id: str
    project_hash: str
    ts: datetime
    kind: Literal["user", "assistant", "tool_use", "tool_result"]
    tool_name: Optional[str] = None
    tool_input: Optional[dict] = None
    text: Optional[str] = None
    raw: Optional[dict] = None


def iter_sessions(root: Path = None) -> Iterator[Path]:
    """Yield every .jsonl file under ~/.claude/projects/."""
    if root is None:
        root = Path.home() / ".claude" / "projects"

    if not root.exists():
        return

    for project_dir in root.iterdir():
        if not project_dir.is_dir():
            continue
        for session_file in project_dir.glob("*.jsonl"):
            yield session_file


def iter_events(session_path: Path, since: Optional[datetime] = None) -> Iterator[Event]:
    """Stream events from one session file, line by line."""
    global n_skipped_lines

    with open(session_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            try:
                raw = json.loads(line)
            except json.JSONDecodeError:
                n_skipped_lines += 1
                continue

            # Extract common fields
            event_type = raw.get("type", "unknown")
            timestamp_str = raw.get("timestamp")
            session_id = raw.get("sessionId", "unknown")
            project_hash = session_path.parent.name

            # Parse timestamp
            try:
                ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            except (ValueError, TypeError, AttributeError):
                n_skipped_lines += 1
                continue

            if since and ts < since:
                continue

            # Handle different event types
            if event_type == "user":
                message = raw.get("message", {})
                content = message.get("content", "")
                yield Event(
                    session_id=session_id,
                    project_hash=project_hash,
                    ts=ts,
                    kind="user",
                    text=str(content)[:500],
                    raw=raw,
                )

            elif event_type == "assistant":
                message = raw.get("message", {})
                content = message.get("content", [])

                # Extract text
                text_parts = []
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "text":
                        text_parts.append(item.get("text", ""))

                if text_parts:
                    yield Event(
                        session_id=session_id,
                        project_hash=project_hash,
                        ts=ts,
                        kind="assistant",
                        text="".join(text_parts)[:500],
                        raw=raw,
                    )

                # Extract tool_use events from content array
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        tool_name = item.get("name", "unknown")
                        tool_input = item.get("input", {})
                        yield Event(
                            session_id=session_id,
                            project_hash=project_hash,
                            ts=ts,
                            kind="tool_use",
                            tool_name=tool_name,
                            tool_input=tool_input,
                            raw=raw,
                        )

            elif event_type == "tool_result":
                # Not strictly needed for current analysis, skip
                pass


def iter_all_events(
    root: Path = None, since: Optional[datetime] = None
) -> Iterator[Event]:
    """Walk all sessions and yield events with progress bar."""
    sessions = list(iter_sessions(root))
    for session_path in tqdm(sessions, desc="Scanning sessions"):
        yield from iter_events(session_path, since)
