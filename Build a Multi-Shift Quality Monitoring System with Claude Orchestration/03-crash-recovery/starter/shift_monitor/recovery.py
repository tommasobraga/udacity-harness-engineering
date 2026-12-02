"""Resume-vs-fresh decision logic for crash recovery.

The 30-minute threshold is ~1/16 of an 8-hour shift cycle: a resume inside this
window is still operating on the same shift's working set; anything older is
treated as a stale partial that should be re-started from scratch with whatever
findings the manifest already captured injected as a summary.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Literal

from .manifest import ManifestState


"""The number is not arbitrary — it's about one-sixteenth of an 8-hour shift; 
resumes within this window are still on the same shift's working set. 
Document the rationale in a comment."""
STALE_RESUME_THRESHOLD_MINUTES = 30

Decision = Literal["resume", "fresh"]


def decide(state: ManifestState, now: datetime) -> Decision:
    # 1. Nothing has been executed yet.
    if not state.steps:
        return "fresh"

    # 2. The previous workflow completed normally.
    if state.complete:
        return "fresh"

    # 3. Partial execution: decide from the age of the last durable step.
    last_step = state.steps[-1]
    gap = now - last_step.ts

    if gap <= timedelta(minutes=STALE_RESUME_THRESHOLD_MINUTES):
        return "resume"

    return "fresh"