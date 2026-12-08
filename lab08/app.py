from collections import Counter
import numpy as np
import pandas as pd
from sklearn.datasets import load_digits, load_iris, load_wine


def train_test_split_custom(
    X: np.ndarray, y: np.ndarray, test_size: float = 0.4, seed: int = 42
):
    rng = np.random.default_rng(seed)
    indices = rng.permutation(len(X))
    test_count = int(round(len(X) * test_size))
    return (
        X[indices[test_count:]],
        X[indices[:test_count]],
        y[indices[test_count:]],
        y[indices[:test_count]],
    )


def minmax_normalize(X_train: np.ndarray, X_test: np.ndarray):
    x_min = X_train.min(axis=0)
    x_max = X_train.max(axis=0)
    denom = np.where((x_max - x_min) == 0, 1.0, x_max - x_min)
    return (X_train - x_min) / denom, (X_test - x_min) / denom


class KNNClassifier:

    def __init__(self, k: int = 3, metric: str = "euclidean"):
        self.k = k
        self.metric = metric
        self.X_train = None
        self.y_train = None

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.X_train = X
        self.y_train = y
        return self

    def _predict_single(self, x: np.ndarray):
        if self.metric == "euclidean":
            distances = np.sqrt(np.sum((self.X_train - x) ** 2, axis=1))
        elif self.metric == "manhattan":
            distances = np.sum(np.abs(self.X_train - x), axis=1)
        else:
            raise ValueError(f"Nieznana metryka: {self.metric}")

        nearest_idx = np.argsort(distances, kind="stable")[: self.k]
        k_nearest_labels = self.y_train[nearest_idx]
        return Counter(k_nearest_labels).most_common(1)[0][0]

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.array([self._predict_single(x) for x in X])

    def accuracy(self, X: np.ndarray, y: np.ndarray) -> float:
        return float(np.mean(self.predict(X) == y) * 100.0)


def evaluate_dataset(
    name: str, X: np.ndarray, y: np.ndarray, k_values=(1, 3, 5, 7, 9)
):
    X_train, X_test, y_train, y_test = train_test_split_custom(
        X, y, test_size=0.4, seed=42
    )
    X_train_norm, X_test_norm = minmax_normalize(X_train, X_test)

    rows = []
    for metric in ("euclidean", "manhattan"):
        for k in k_values:
            model = KNNClassifier(k=k, metric=metric).fit(
                X_train_norm, y_train
            )
            rows.append({
                "Zbiór": name,
                "Metryka": (
                    "Euklidesowa" if metric == "euclidean" else "Manhattan"
                ),
                "k": k,
                "Uczący [%]": round(model.accuracy(X_train_norm, y_train), 2),
                "Testowy [%]": round(model.accuracy(X_test_norm, y_test), 2),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    datasets = {
        "Iris": load_iris(return_X_y=True),
        "Wine": load_wine(return_X_y=True),
        "Optical Digits (UCI)": load_digits(return_X_y=True),
    }

    for ds_name, (X_data, y_data) in datasets.items():
        print(f"\n=== {ds_name} ===")
        print(evaluate_dataset(ds_name, X_data, y_data).to_string(index=False))
