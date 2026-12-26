import json
from typing import List, Dict, Any


def _round(value: float) -> float:
    """Round to 4 decimal places, handling None."""
    return round(value, 4)


def evaluate(sample: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate a single sample and return a verdict dictionary.

    Expected keys in *sample*:
        - name (str)
        - declared_prompt_tokens (int)
        - reported_prompt_tokens (int)
        - completion_tokens (int)
        - latency_ms (number or None)  # not used for calculations
    """
    name = sample.get("name", "")
    declared = int(sample.get("declared_prompt_tokens", 0))
    reported = int(sample.get("reported_prompt_tokens", 0))
    completion = int(sample.get("completion_tokens", 0))

    injected = max(0, reported - declared)
    overhead_ratio = _round(injected / reported) if reported > 0 else 0.0
    denom = reported + completion
    effective_output_ratio = _round(completion / denom) if denom > 0 else 0.0

    # Determine verdict, recommendation and exit code
    if reported <= declared:
        verdict = "no_injection_detected"
        recommendation = "ok_for_any_tier"
        exit_code = 0
        reasons = ["Reported tokens do not exceed declared tokens."]
    elif overhead_ratio >= 0.5:
        verdict = "bulk_low_tier_only"
        recommendation = "bulk_low_tier_only"
        exit_code = 2
        reasons = ["High injected token overhead (>= 50%)."]
    elif overhead_ratio >= 0.2:
        verdict = "overhead_material"
        recommendation = "avoid_for_small_requests"
        exit_code = 1
        reasons = ["Moderate injected token overhead (>= 20%)."]
    else:
        verdict = "overhead_minor"
        recommendation = "ok_for_any_tier"
        exit_code = 0
        reasons = ["Low injected token overhead (< 20%)."]

    return {
        "name": name,
        "verdict": verdict,
        "exit_code": exit_code,
        "recommendation": recommendation,
        "injected_tokens": injected,
        "overhead_ratio": overhead_ratio,
        "effective_output_ratio": effective_output_ratio,
        "reasons": reasons,
    }


def summarize(evaluated_samples: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Summarize a list of evaluated samples.

    Returns a dictionary with:
        - total (int)
        - verdict_counts (dict mapping verdict -> count)
        - max_overhead_ratio (float)
    """
    total = len(evaluated_samples)
    verdict_counts: Dict[str, int] = {}
    max_overhead = 0.0

    for ev in evaluated_samples:
        verdict = ev.get("verdict", "")
        verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1
        overhead = ev.get("overhead_ratio", 0.0)
        if overhead > max_overhead:
            max_overhead = overhead

    return {
        "total": total,
        "verdict_counts": verdict_counts,
        "max_overhead_ratio": _round(max_overhead),
    }
