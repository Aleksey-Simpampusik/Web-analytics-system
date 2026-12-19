import numpy as np


def _ci(means: np.ndarray, confidence: float = 0.95) -> tuple[float, float]:
    alpha = (1.0 - confidence) / 2.0
    low, high = np.percentile(means, [alpha * 100, (1.0 - alpha) * 100])
    return round(float(low), 2), round(float(high), 2)


def mean_profit_ci(
    profits: np.ndarray,
    n_resamples: int = 500,
    seed: int = 42,
    max_sample: int = 10000,
) -> dict:
    if len(profits) == 0:
        return {"mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "sample_size": 0, "resamples": n_resamples}

    rng = np.random.default_rng(seed)
    data = profits if len(profits) <= max_sample else rng.choice(profits, size=max_sample, replace=False)
    n = len(data)
    means = np.empty(n_resamples)

    for i in range(n_resamples):
        means[i] = rng.choice(data, size=n, replace=True).mean()

    low, high = _ci(means)
    return {
        "mean": round(float(data.mean()), 2),
        "ci_low": low,
        "ci_high": high,
        "sample_size": n,
        "resamples": n_resamples,
    }


def channel_diff_ci(
    online: np.ndarray,
    offline: np.ndarray,
    n_resamples: int = 500,
    seed: int = 42,
    max_sample: int = 10000,
) -> dict:
    if len(online) < 2 or len(offline) < 2:
        return {"diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "significant": False}

    rng = np.random.default_rng(seed)
    online_sample = online if len(online) <= max_sample else rng.choice(online, size=max_sample, replace=False)
    offline_sample = offline if len(offline) <= max_sample else rng.choice(offline, size=max_sample, replace=False)

    diffs = np.empty(n_resamples)
    for i in range(n_resamples):
        on_mean = rng.choice(online_sample, size=len(online_sample), replace=True).mean()
        off_mean = rng.choice(offline_sample, size=len(offline_sample), replace=True).mean()
        diffs[i] = on_mean - off_mean

    low, high = _ci(diffs)
    return {
        "diff": round(float(online_sample.mean() - offline_sample.mean()), 2),
        "ci_low": low,
        "ci_high": high,
        "significant": low > 0 or high < 0,
    }
