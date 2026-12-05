"""Score bands, colors and the final-score formula (brief section 4).

Publishing never depends on the score. Minimum scores only gate execution.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .tokens import SCORE_STOPS


@dataclass(frozen=True)
class Band:
    key: str        # strong / good / caution / risky / very_risky
    low: int
    high: int
    color: str
    meaning_key: str


BANDS: list[Band] = [
    Band("strong", 80, 100, "#2FB344", "risk_low"),
    Band("good", 60, 79, "#82C91E", "risk_mod_low"),
    Band("caution", 40, 59, "#F59F00", "risk_medium"),
    Band("risky", 20, 39, "#F76707", "risk_high"),
    Band("very_risky", 1, 19, "#E03131", "risk_very_high"),
]

PENALTY_CAP = 15  # open item 5: penalties on, capped at -15


def clamp_score(value: float) -> int:
    return int(max(1, min(100, round(value))))


def band_for(score: int) -> Band:
    s = clamp_score(score)
    for b in BANDS:
        if b.low <= s <= b.high:
            return b
    return BANDS[-1]


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def score_color(score: float) -> str:
    """Smooth red-to-green color for a 1-100 score."""
    s = max(1.0, min(100.0, float(score)))
    for (s0, c0), (s1, c1) in zip(SCORE_STOPS, SCORE_STOPS[1:]):
        if s0 <= s <= s1:
            t = (s - s0) / (s1 - s0) if s1 != s0 else 0
            r0, g0, b0 = _hex_to_rgb(c0)
            r1, g1, b1 = _hex_to_rgb(c1)
            return "#{:02X}{:02X}{:02X}".format(
                round(r0 + (r1 - r0) * t), round(g0 + (g1 - g0) * t), round(b0 + (b1 - b0) * t)
            )
    return SCORE_STOPS[-1][1]


@dataclass
class ScoreBreakdown:
    model_score: int
    flags: dict[str, int] = field(default_factory=dict)  # name -> adjustment (negative = penalty)
    baseline: bool = False

    @property
    def penalty_total(self) -> int:
        neg = sum(v for v in self.flags.values() if v < 0)
        pos = sum(v for v in self.flags.values() if v > 0)
        return max(-PENALTY_CAP, neg) + pos

    @property
    def final(self) -> int:
        return clamp_score(self.model_score + self.penalty_total)


def final_score(probability: float | None, flags: dict[str, int] | None = None,
                baseline: int = 50) -> ScoreBreakdown:
    """Calibrated probability x 100 minus capped penalties. No model -> labelled baseline."""
    if probability is None:
        return ScoreBreakdown(clamp_score(baseline), dict(flags or {}), baseline=True)
    return ScoreBreakdown(clamp_score(probability * 100), dict(flags or {}))


def should_execute(score: int, min_score: int, enabled: bool = True,
                   limits_ok: bool = True) -> tuple[bool, str]:
    """Execution policy only. Never used to decide publishing."""
    if not enabled:
        return False, "auto-execute disabled"
    if score < min_score:
        return False, f"below min score {min_score}"
    if not limits_ok:
        return False, "risk limits reached"
    return True, "ok"
