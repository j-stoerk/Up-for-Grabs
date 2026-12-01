import math

from .law import score_metric


def prediction_scores(answer, splits, target, metric):
    predictions = answer.get("predictions") if isinstance(answer, dict) else None
    required = {r["id"] for rows in splits for r in rows}
    if not isinstance(predictions, dict) or set(predictions) != required:
        raise ValueError("Supply exactly one prediction per ID in inputs.csv.")
    if any(type(x) not in (int, float) or abs(x) > 1e150 or not math.isfinite(x)
           for x in predictions.values()):
        raise ValueError("Predictions must be bounded finite numbers.")
    return [score_metric(metric, [predictions[r["id"]] for r in rows],
                         [r[target] for r in rows]) for rows in splits]
