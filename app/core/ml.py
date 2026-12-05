"""Training and calibrated 1-100 scoring (brief sections 4 and 16).

- Time-ordered split only (train / val / test), no shuffling.
- Calibration on the validation slice (isotonic), so a score of 70 ~ 70% historical win rate.
- Report: AUC, precision, recall, F1, confusion matrix, feature importance,
  win rate per score band and reliability error.
XGBoost / LightGBM are used when installed; otherwise the closest scikit-learn model is used.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from .scoring import BANDS, clamp_score

MODULES = ["XGBoost", "Random Forest", "LightGBM", "Isolation Forest", "K-Means regime",
           "Logistic Reg.", "Ensemble"]


def load_table(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p)
    return pd.read_csv(p)


def guess_roles(df: pd.DataFrame) -> dict[str, str]:
    """Column -> role: time / feature / label / ignore."""
    roles = {}
    for c in df.columns:
        lc = str(c).lower()
        if lc in ("time", "date", "datetime", "timestamp"):
            roles[c] = "time"
        elif lc in ("result", "label", "win", "target", "outcome"):
            roles[c] = "label"
        elif lc in ("id", "signal_id"):
            roles[c] = "ignore"
        else:
            roles[c] = "feature"
    return roles


def _make_model(module: str, params: dict):
    from sklearn.ensemble import (GradientBoostingClassifier, IsolationForest,
                                  RandomForestClassifier, VotingClassifier)
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    n = int(params.get("n_estimators", 300))
    depth = int(params.get("max_depth", 5))
    lr = float(params.get("learning_rate", 0.05))
    sub = float(params.get("subsample", 0.8))
    if module == "XGBoost":
        try:
            from xgboost import XGBClassifier
            return XGBClassifier(n_estimators=n, max_depth=depth, learning_rate=lr, subsample=sub,
                                 eval_metric="logloss")
        except ImportError:
            return GradientBoostingClassifier(n_estimators=n, max_depth=min(depth, 5), learning_rate=lr,
                                              subsample=sub)
    if module == "LightGBM":
        try:
            from lightgbm import LGBMClassifier
            return LGBMClassifier(n_estimators=n, max_depth=depth, learning_rate=lr, subsample=sub, verbose=-1)
        except ImportError:
            return GradientBoostingClassifier(n_estimators=n, max_depth=min(depth, 5), learning_rate=lr,
                                              subsample=sub)
    if module == "Random Forest":
        return RandomForestClassifier(n_estimators=n, max_depth=depth, n_jobs=-1, random_state=7)
    if module == "Logistic Reg.":
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    if module == "Ensemble":
        return VotingClassifier([
            ("gb", GradientBoostingClassifier(n_estimators=n // 2, max_depth=3, learning_rate=lr)),
            ("rf", RandomForestClassifier(n_estimators=n // 2, max_depth=depth, random_state=7)),
            ("lr", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
        ], voting="soft")
    if module == "Isolation Forest":
        return IsolationForest(n_estimators=n, random_state=7)
    return None  # K-Means regime handled separately


@dataclass
class TrainReport:
    module: str
    rows: int
    features: list[str]
    auc: float
    precision: float
    recall: float
    f1: float
    confusion: list[list[int]]
    importance: list[tuple[str, float]]
    band_stats: list[tuple[str, int, int]]
    reliability_error: float
    base_rate: float
    bands_ok: bool
    notes: list[str] = field(default_factory=list)


class ScoreModel:
    """Fitted model + calibrator. predict_score(features) -> 1..100."""

    def __init__(self, model, calibrator, features: list[str], module: str):
        self.model, self.calibrator, self.features, self.module = model, calibrator, features, module

    def _raw(self, X: np.ndarray) -> np.ndarray:
        if hasattr(self.model, "predict_proba"):
            return self.model.predict_proba(X)[:, 1]
        # unsupervised: map anomaly score to (0,1)
        s = -self.model.score_samples(X)
        return (s - s.min()) / ((s.max() - s.min()) or 1)

    def proba(self, X: np.ndarray) -> np.ndarray:
        return np.clip(self.calibrator.predict(self._raw(X)), 0.01, 1.0)

    def predict_score(self, feats: dict) -> int:
        x = np.array([[float(feats.get(f, 0.0)) for f in self.features]])
        return clamp_score(float(self.proba(x)[0]) * 100)

    def save(self, path: str | Path) -> None:
        import joblib
        joblib.dump(self, path)


def _encode(df: pd.DataFrame, features: list[str]) -> np.ndarray:
    X = df[features].copy()
    for c in features:
        if not pd.api.types.is_numeric_dtype(X[c]) and not pd.api.types.is_bool_dtype(X[c]):
            X[c] = X[c].astype(str).str.lower().map({"buy": 1, "sell": -1, "long": 1, "short": -1}).fillna(0)
    return X.astype(float).fillna(0).to_numpy()


def _labels(s: pd.Series) -> np.ndarray:
    if pd.api.types.is_bool_dtype(s):
        return s.astype(int).to_numpy()
    return s.astype(str).str.upper().isin(["TRUE", "1", "WIN", "YES"]).astype(int).to_numpy()


def train(df: pd.DataFrame, roles: dict[str, str], module: str = "XGBoost", params: dict | None = None,
          split=(0.70, 0.15, 0.15), progress: Callable[[int, str], None] | None = None
          ) -> tuple[ScoreModel, TrainReport]:
    from sklearn.cluster import KMeans
    from sklearn.isotonic import IsotonicRegression
    from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score

    prog = progress or (lambda *_: None)
    params = params or {}
    notes: list[str] = []
    time_col = next((c for c, r in roles.items() if r == "time"), None)
    label_col = next((c for c, r in roles.items() if r == "label"), None)
    feats = [c for c, r in roles.items() if r == "feature"]
    if label_col is None or not feats:
        raise ValueError("Map one LABEL column and at least one feature")
    if time_col:
        df = df.sort_values(time_col, kind="stable")
    else:
        notes.append("No time column: rows are assumed to be in time order.")
    for f in feats:  # leakage warning
        if str(f).lower() in ("pnl", "profit", "exit", "exit_price", "result_r"):
            notes.append(f"Possible leakage: feature '{f}' may be known only after the trade.")
    X, y = _encode(df, feats), _labels(df[label_col])
    n = len(y)
    a, b = int(n * split[0]), int(n * (split[0] + split[1]))
    Xtr, ytr, Xva, yva, Xte, yte = X[:a], y[:a], X[a:b], y[a:b], X[b:], y[b:]
    prog(20, "split")

    if module == "K-Means regime":
        km = KMeans(n_clusters=int(params.get("clusters", 4)), n_init=10, random_state=7).fit(Xtr)
        rates = {k: (ytr[km.labels_ == k].mean() if (km.labels_ == k).any() else ytr.mean())
                 for k in range(km.n_clusters)}

        class _KM:
            def predict_proba(self, Z):
                p = np.array([rates[k] for k in km.predict(Z)])
                return np.c_[1 - p, p]
        model = _KM()
    else:
        model = _make_model(module, params)
        if module == "Isolation Forest":
            model.fit(Xtr)
        else:
            model.fit(Xtr, ytr)
    prog(70, "fit")

    sm = ScoreModel(model, None, feats, module)
    cal = IsotonicRegression(out_of_bounds="clip", y_min=0.01, y_max=0.99)
    cal.fit(sm._raw(Xva), yva)
    sm.calibrator = cal
    prog(85, "calibrate")

    pte = sm.proba(Xte)
    pred = (pte >= 0.5).astype(int)
    try:
        auc = float(roc_auc_score(yte, pte))
    except ValueError:
        auc = float("nan")
    cm = confusion_matrix(yte, pred, labels=[0, 1]).tolist()
    scores = np.array([clamp_score(p * 100) for p in pte])
    band_stats = []
    for bd in BANDS:
        m = (scores >= bd.low) & (scores <= bd.high)
        band_stats.append((f"{bd.low}-{bd.high}", int(round(yte[m].mean() * 100)) if m.any() else 0, int(m.sum())))
    # reliability: |mean predicted - observed| over 10 bins, weighted
    bins = np.clip((pte * 10).astype(int), 0, 9)
    rel = sum(abs(pte[bins == k].mean() - yte[bins == k].mean()) * (bins == k).sum()
              for k in range(10) if (bins == k).any()) / max(1, len(yte))
    filled = [s[1] for s in band_stats if s[2] >= 5]
    bands_ok = all(x >= y for x, y in zip(filled, filled[1:])) if len(filled) > 1 else False

    imp = []
    est = getattr(model, "feature_importances_", None)
    if est is None and hasattr(model, "named_steps"):
        coef = getattr(list(model.named_steps.values())[-1], "coef_", None)
        est = np.abs(coef[0]) if coef is not None else None
    if est is not None:
        tot = float(np.sum(est)) or 1.0
        imp = sorted(((f, float(v) / tot) for f, v in zip(feats, est)), key=lambda t: -t[1])

    rep = TrainReport(module, n, feats, auc, float(precision_score(yte, pred, zero_division=0)),
                      float(recall_score(yte, pred, zero_division=0)), float(f1_score(yte, pred, zero_division=0)),
                      cm, imp[:8], band_stats, float(rel), float(y.mean()), bands_ok, notes)
    prog(100, "done")
    return sm, rep


def make_sample_dataset(path: str | Path, rows: int = 4000, seed: int = 7) -> Path:
    """Synthetic labelled signals with a real (noisy) relationship, for demos and tests."""
    rng = np.random.default_rng(seed)
    t = pd.date_range("2024-01-01", periods=rows, freq="15min")
    rsi = rng.uniform(20, 80, rows)
    atr = rng.uniform(2, 5, rows)
    z = rng.normal(0, 1.5, rows)
    hour = t.hour.to_numpy()
    spread = rng.uniform(10, 50, rows)
    side = rng.choice(["buy", "sell"], rows)
    sgn = np.where(side == "buy", 1, -1)
    logit = -0.3 - 0.9 * sgn * z + 0.04 * (50 - rsi) * sgn - 0.05 * (spread - 30) + 0.5 * ((hour >= 7) & (hour <= 16))
    p = 1 / (1 + np.exp(-logit))
    result = rng.uniform(0, 1, rows) < p
    close = 2600 + np.cumsum(rng.normal(0, 2, rows))
    df = pd.DataFrame({"time": t, "close": close.round(1), "rsi": rsi.round(1), "atr": atr.round(2),
                       "zscore": z.round(2), "hour": hour, "spread": spread.round(0), "side": side,
                       "result": result})
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path
