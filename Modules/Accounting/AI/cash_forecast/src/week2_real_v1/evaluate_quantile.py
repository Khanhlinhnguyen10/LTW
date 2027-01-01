from .metrics import quantile_metrics


def evaluate_predictions(actual, quantiles):
    return quantile_metrics(actual, quantiles)
