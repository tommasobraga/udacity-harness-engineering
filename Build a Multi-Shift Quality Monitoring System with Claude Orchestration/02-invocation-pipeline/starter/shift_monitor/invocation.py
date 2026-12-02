"""Three invocation shapes.

thin     — prompt only.
rich     — hot state + new defects.
resumed  — prior partial findings + new defects since the last manifest step.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .state import HotState

InvocationShape = Literal["thin", "rich", "resumed"]


@dataclass(frozen=True)
class Invocation:
    shape: InvocationShape
    prompt: str


def thin(prompt: str) -> Invocation:
    return Invocation(
        shape="thin",
        prompt=prompt,
    )

def rich(
    role: str,
    hot_state: HotState,
    new_defects: Sequence[Mapping[str, Any]],
) -> Invocation:
    defects_lines = []

    for defect in new_defects:
        defects_lines.append(
            "- "
            f"id={defect['id']}, "
            f"ts={defect['ts']}, "
            f"shift={defect['shift']}, "
            f"component={defect['component']}, "
            f"severity={defect['severity']}, "
            f"description={defect['description']}"
        )

    defects_text = "\n".join(defects_lines) if defects_lines else "- None"

    prompt = (
        f"You are the on-call {role} for Northridge Plant 3.\n\n"
        "## Current hot state\n"
        f"- recent_defect_hashes: {hot_state.recent_defect_hashes}\n"
        f"- current_shift_summary: {hot_state.current_shift_summary}\n"
        f"- active_alerts: {hot_state.active_alerts}\n"
        f"- threshold_statuses: {hot_state.threshold_statuses}\n\n"
        "## New defects since last shift\n"
        f"{defects_text}\n\n"
        "Provide:\n"
        "1. Summary\n"
        "2. Findings\n"
        "3. Recommended actions\n"
        "4. Updated hot state proposal as a JSON block"
    )

    return Invocation(
        shape="rich",
        prompt=prompt,
    )


def resumed(
    session_id: str,
    summary: str,
    latest_message: str,
    prior_steps: Sequence[Mapping[str, Any]],
    new_defects: Sequence[Mapping[str, Any]],
) -> Invocation:
    prior_lines: list[str] = []

    for step in prior_steps:
        name = step["name"]
        payload_text = str(
            step.get("payload", {})
        )[:200]

        prior_lines.append(
            f"- {name}: {payload_text}"
        )

    prior_text = (
        "\n".join(prior_lines)
        if prior_lines
        else "- (none)"
    )

    defect_lines: list[str] = []

    for defect in new_defects:
        defect_lines.append(
            "- "
            f"id={defect['id']}, "
            f"ts={defect['ts']}, "
            f"component={defect['component']}, "
            f"severity={defect['severity']}, "
            f"description={defect['description']}"
        )

    defects_text = (
        "\n".join(defect_lines)
        if defect_lines
        else "- (none)"
    )

    prompt = (
        f"Resuming session {session_id}.\n\n"
        "## Prior partial findings\n\n"
        f"{prior_text}\n\n"
        "## Prior summary\n\n"
        f"{summary}\n\n"
        "## New defects since last partial step\n\n"
        f"{defects_text}\n\n"
        "## Latest instruction\n\n"
        f"{latest_message}"
    )

    return Invocation(
        shape="resumed",
        prompt=prompt,
    )


