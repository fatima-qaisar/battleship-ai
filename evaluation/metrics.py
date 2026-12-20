"""Small statistics helpers for the benchmark (standard library only)."""

import math
import statistics


def summarize(values):
    """Mean, spread and a 95% confidence interval for a list of numbers."""
    n = len(values)
    if n == 0:
        raise ValueError("Cannot summarise an empty list.")

    mean = statistics.fmean(values)
    sd = statistics.pstdev(values) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 1 else 0.0

    return {
        "n": n,
        "mean": mean,
        "median": statistics.median(values),
        "sd": sd,
        "ci95": 1.96 * se,
        "best": min(values),
        "worst": max(values),
    }


def paired_difference(a, b):
    """
    Mean of (a_i - b_i) with a 95% CI. Use when both lists come from the
    SAME boards, so board luck cancels out. If the interval excludes 0,
    the difference is unlikely to be noise.
    """
    if len(a) != len(b):
        raise ValueError("Paired samples must have equal length.")
    diffs = [x - y for x, y in zip(a, b)]
    stats = summarize(diffs)
    return stats["mean"], stats["ci95"]


def win_rate(wins, games):
    """Proportion and 95% CI (normal approximation) for a win rate."""
    p = wins / games
    half = 1.96 * math.sqrt(p * (1 - p) / games)
    return p, half


def fmt(stats, digits=1):
    """'61.7 ± 1.0' style string."""
    return f"{stats['mean']:.{digits}f} ± {stats['ci95']:.{digits}f}"
