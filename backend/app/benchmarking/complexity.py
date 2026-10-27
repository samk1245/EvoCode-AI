"""Empirical complexity analysis by fitting measurements to asymptotic complexity classes."""
import math
from typing import Dict, List, Tuple


def fit_complexity(input_sizes: List[int], times_ms: List[float]) -> Dict[str, any]:
    """Fit execution times across input sizes to theoretical complexity curves.
    
    Returns best fitting model, estimated coefficient, and residuals.
    """
    if len(input_sizes) < 3 or len(times_ms) < 3:
        return {
            "best_fit": "Insufficient Data (>=3 required)",
            "r_squared": 0.0,
            "models": {},
        }

    valid_pairs = [(n, t) for n, t in zip(input_sizes, times_ms) if n > 0 and t > 0]
    if len(valid_pairs) < 3:
        return {"best_fit": "Non-positive values", "r_squared": 0.0, "models": {}}

    sizes = [p[0] for p in valid_pairs]
    times = [p[1] for p in valid_pairs]

    candidate_models = {
        "O(1)": lambda n: 1.0,
        "O(log N)": lambda n: math.log2(n),
        "O(N)": lambda n: float(n),
        "O(N log N)": lambda n: float(n) * math.log2(n),
        "O(N^2)": lambda n: float(n) ** 2,
    }

    results = {}
    best_model = None
    best_r2 = -float("inf")

    mean_time = sum(times) / len(times)
    ss_tot = sum((t - mean_time) ** 2 for t in times)
    if ss_tot == 0:
        return {"best_fit": "O(1)", "r_squared": 1.0, "models": {}}

    for name, f in candidate_models.items():
        try:
            x_vals = [f(n) for n in sizes]
            # Linear regression without intercept: y = c * x
            dot_xy = sum(x * y for x, y in zip(x_vals, times))
            dot_xx = sum(x * x for x in x_vals)
            c = dot_xy / dot_xx if dot_xx != 0 else 0.0

            preds = [c * x for x in x_vals]
            ss_res = sum((t - p) ** 2 for t, p in zip(times, preds))
            r2 = max(0.0, 1.0 - (ss_res / ss_tot))

            results[name] = {"c": c, "r_squared": round(r2, 4)}

            if r2 > best_r2:
                best_r2 = r2
                best_model = name
        except Exception:
            continue

    return {
        "best_fit": best_model or "Unknown",
        "r_squared": round(best_r2, 4),
        "models": results,
    }
