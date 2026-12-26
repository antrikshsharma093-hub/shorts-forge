"""Timeline maths: when each line starts, and which caption is on screen."""
from __future__ import annotations

from .config import Caption


def compute_timeline(durations: list[float], intro: float = 0.3,
                     gap: float = 0.4, end_hold: float = 2.0
                     ) -> tuple[list[float], float]:
    """Return (line start times, total duration) for narration durations."""
    if not durations:
        raise ValueError("at least one line is required")
    if any(d <= 0 for d in durations):
        raise ValueError("line durations must be positive")
    starts, t = [], intro
    for d in durations:
        starts.append(t)
        t += d + gap
    total = t - gap + end_hold
    return starts, total


def caption_at(captions: list[Caption], progress: float) -> Caption | None:
    """The caption active at a fraction (0..1) through a line's narration."""
    chosen = None
    for cap in sorted(captions, key=lambda c: c.at):
        if progress >= cap.at:
            chosen = cap
    return chosen


def format_number(value: float) -> str:
    """10000 -> '10,000' (counter display)."""
    return f"{int(round(value)):,}"


def ease(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3


def pop(p: float) -> float:
    """Overshoot scale for headline text entrances."""
    p = max(0.0, min(1.0, p))
    if p < 0.6:
        return 0.6 + 0.55 * ease(p / 0.6)
    return 1.15 - 0.15 * ease((p - 0.6) / 0.4)
