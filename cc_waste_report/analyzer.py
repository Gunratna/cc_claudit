from collections import defaultdict
from typing import Iterator, Optional
from .parser import Event

TOKENS_PER_READ = 500
THRASH_WINDOW_SECONDS = 120
THRASH_MAX_WORDS = 30


def redundant_reads(
    events: Iterator[Event], tokens_per_read: int = TOKENS_PER_READ
) -> dict:
    """Find files read multiple times in the same session."""
    reads_by_session = defaultdict(lambda: defaultdict(int))
    last_event_time = {}

    events_list = list(events)

    for event in events_list:
        if (
            event.kind == "tool_use"
            and event.tool_name == "Read"
            and event.tool_input
        ):
            file_path = event.tool_input.get("file_path", "")
            if file_path:
                key = (event.session_id, file_path)
                reads_by_session[event.session_id][file_path] += 1
                last_event_time[key] = event.ts

    # Compile results
    files = []
    total_wasted = 0

    for session_id, reads in reads_by_session.items():
        for file_path, read_count in reads.items():
            if read_count > 1:
                est_wasted = (read_count - 1) * tokens_per_read
                total_wasted += est_wasted
                files.append(
                    {
                        "path": file_path,
                        "session_id": session_id,
                        "read_count": read_count,
                        "est_tokens_wasted": est_wasted,
                    }
                )

    # Sort by wasted tokens, top 20
    files.sort(key=lambda x: x["est_tokens_wasted"], reverse=True)
    files = files[:20]

    return {
        "files": files,
        "total_est_wasted_tokens": total_wasted,
    }


def prompt_thrash(
    events: Iterator[Event],
    window_seconds: int = THRASH_WINDOW_SECONDS,
    max_words: int = THRASH_MAX_WORDS,
) -> dict:
    """Count rapid user corrections (thrash events)."""
    thrash_by_session = defaultdict(lambda: {"count": 0, "examples": []})
    last_assistant_time = {}

    events_list = list(events)

    for event in events_list:
        if event.kind == "assistant":
            last_assistant_time[event.session_id] = event.ts
        elif event.kind == "user":
            if event.session_id in last_assistant_time:
                time_since = (event.ts - last_assistant_time[event.session_id]).total_seconds()
                if time_since <= window_seconds and event.text:
                    word_count = len(event.text.split())
                    if word_count <= max_words:
                        thrash_by_session[event.session_id]["count"] += 1
                        if len(thrash_by_session[event.session_id]["examples"]) < 1:
                            thrash_by_session[event.session_id]["examples"].append(
                                event.text[:100]
                            )

    sessions = []
    total_thrash = 0

    for session_id, data in thrash_by_session.items():
        if data["count"] > 0:
            total_thrash += data["count"]
            sessions.append(
                {
                    "session_id": session_id,
                    "thrash_count": data["count"],
                    "example_correction": data["examples"][0] if data["examples"] else "",
                }
            )

    sessions.sort(key=lambda x: x["thrash_count"], reverse=True)
    sessions = sessions[:10]

    return {
        "sessions": sessions,
        "total_thrash_events": total_thrash,
        "n_thrashy_sessions": len(thrash_by_session),
    }


def tool_hot_paths(events: Iterator[Event]) -> dict:
    """Count tool calls by name."""
    counts = defaultdict(int)
    events_list = list(events)

    for event in events_list:
        if event.kind == "tool_use" and event.tool_name:
            counts[event.tool_name] += 1

    total = sum(counts.values())
    percentages = (
        {
            name: round((count / total) * 100, 1)
            for name, count in counts.items()
        }
        if total > 0
        else {}
    )

    return {
        "counts": dict(counts),
        "total": total,
        "percentages": percentages,
    }
