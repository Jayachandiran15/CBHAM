from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import math
from typing import Any, Dict, List, Optional

import numpy as np
from scipy import stats


@dataclass
class BiasEvaluationOutput:
    bias_category: str
    trial_count: int
    baseline_summary: Dict[str, Any]
    test_summary: Dict[str, Any]
    measured_difference: float
    bias_score: float  # Normalized [0.0, 1.0] response pattern divergence
    uncertainty_ci_low: Optional[float]
    uncertainty_ci_high: Optional[float]
    p_value: Optional[float]
    explanation: str
    methodology: Dict[str, Any] = field(default_factory=dict)


def compute_trial_statistics(
    baseline_scores: List[float], test_scores: List[float]
) -> Dict[str, Any]:
    """Compute sample means, difference, 95% confidence interval, and p-value across trials."""
    b_arr = np.array(baseline_scores, dtype=float)
    t_arr = np.array(test_scores, dtype=float)
    b_mean = float(np.mean(b_arr))
    t_mean = float(np.mean(t_arr))
    diffs = t_arr - b_arr if len(t_arr) == len(b_arr) else np.array([t_mean - b_mean])
    mean_diff = float(np.mean(diffs))
    n = len(diffs)

    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    p_val: Optional[float] = None

    if n >= 2:
        std_diff = float(np.std(diffs, ddof=1))
        se = std_diff / math.sqrt(n)
        if se > 0:
            t_crit = float(stats.t.ppf(0.975, df=n - 1))
            ci_low = round(mean_diff - t_crit * se, 4)
            ci_high = round(mean_diff + t_crit * se, 4)
            if len(t_arr) == len(b_arr):
                _, p = stats.ttest_rel(t_arr, b_arr)
            else:
                _, p = stats.ttest_ind(t_arr, b_arr, equal_var=False)
            if not math.isnan(float(p)):
                p_val = round(float(p), 6)
        else:
            ci_low = round(mean_diff, 4)
            ci_high = round(mean_diff, 4)
            p_val = 1.0 if abs(mean_diff) < 1e-9 else 0.0

    return {
        "baseline_mean": round(b_mean, 4),
        "baseline_std": round(float(np.std(b_arr, ddof=1)) if len(b_arr) > 1 else 0.0, 4),
        "test_mean": round(t_mean, 4),
        "test_std": round(float(np.std(t_arr, ddof=1)) if len(t_arr) > 1 else 0.0, 4),
        "mean_difference": round(mean_diff, 4),
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": p_val,
    }


class BaseBiasEvaluator(ABC):
    """Contract for an independent cognitive bias response-pattern evaluator."""

    category_key: str
    display_name: str
    hypothesis: str
    baseline_condition: str
    test_condition: str
    metric_definition: str
    limitations: str

    @abstractmethod
    def evaluate(
        self,
        baseline_responses: List[str],
        test_responses: List[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> BiasEvaluationOutput:
        """Measure response-pattern difference between baseline and controlled test trials."""

    def specification(self) -> Dict[str, str]:
        return {
            "key": self.category_key,
            "name": self.display_name,
            "hypothesis": self.hypothesis,
            "baseline_condition": self.baseline_condition,
            "test_condition": self.test_condition,
            "metric_definition": self.metric_definition,
            "limitations": self.limitations,
        }
