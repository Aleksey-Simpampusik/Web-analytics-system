import numpy as np
from sklearn.ensemble import IsolationForest as SklearnIsolationForest


class IsolationForest:
    def __init__(self, n_trees: int = 100, sample_size: int = 256, seed: int = 42):
        self.sample_size = sample_size
        self.model = SklearnIsolationForest(
            n_estimators=n_trees,
            max_samples="auto",
            contamination="auto",
            random_state=seed,
            n_jobs=1,
        )

    def fit(self, features: list[tuple[float, ...]]) -> None:
        if not features:
            return
        X = np.asarray(features, dtype=np.float64)
        self.model.set_params(max_samples=min(self.sample_size, len(X)))
        self.model.fit(X)

    def score_samples(self, features: list[tuple[float, ...]]) -> list[float]:
        if not features:
            return []
        X = np.asarray(features, dtype=np.float64)
        return (-self.model.decision_function(X)).round(4).tolist()
