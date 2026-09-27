"""Shared analytical core for the ABCA4 AlphaMissense/ESM1b discordance analysis.

Every notebook edition imports from this module, so the analysis logic exists in exactly one
place. The notebooks differ only in narration; if they ever disagree on a number, that is a bug
and `test_equivalence.py` is designed to catch it.

Nothing here prints or plots except where explicitly named `*_plot`. Functions take data and
return data, so they can be tested without a notebook.

The headline numbers are locked in reference_fingerprint.json, not copied here: a copy in a
docstring is a number that can go stale without anything noticing.
"""

from __future__ import annotations

import hashlib
import platform
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# --------------------------------------------------------------------------------------
# Fixed settings. These are pre-registered in analysis_plan.md and must not be changed
# without recording the change there.
# --------------------------------------------------------------------------------------
RANDOM_STATE = 42

AM_PATHOGENIC = 0.564       # Cheng et al. 2023, Science — threshold for 90% precision
AM_AMBIGUOUS_LOW = 0.34     # below this AlphaMissense reports "likely benign"
ESM_PATHOGENIC = -7.5       # Brandes et al. 2023, Nat Genet — TPR 81% / TNR 82%

# Both match literal strings in the dataset. Cornelis et al. ("Cornelis et al., 2022" in the
# Source column; the paper is 2023) was excluded until 2026-09-24 and is now included on
# supervisor instruction, as expert-curated labels. VUS are removed from every cohort: without a
# reliable label there is no frame of reference for which tool called a variant correctly.
EXCLUDED_SOURCES = ["COSMIC"]
EXCLUDED_SIGNIFICANCE = ["VUS"]

C_GRID = [0.1, 0.3, 1.0, 3.0, 10.0]                                # original, kept for the boundary check
C_GRID_EXTENDED = [0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0]    # used throughout
C_GRID_SHRINK = [0.001, 0.003, 0.01, 0.03]                         # sensitivity 3: strong shrinkage only
FIRTH_TOL, FIRTH_MAX_ITER = 1e-8, 100                              # sensitivity 4: Firth convergence

# How far a bootstrap mean may move between platforms. One constant, read by the gate and by
# sensitivity_small_sample.py's reproduction check, so the two cannot drift apart as they once
# did. Verification bookkeeping rather than an analysis setting (exempt from the Declared
# parameters check); test_equivalence.py records the measurement behind 1e-3.
BOOTSTRAP_MEAN_TOLERANCE = 1e-3
N_OUTER, N_INNER = 5, 3
N_BOOT, N_BOOT_ROBUST = 1000, 500
N_PERM, PERM_C = 200, 0.03

CORR_CUTOFF, VIF_CUTOFF = 0.99, 5.0
PRIMARY_BUDGET, SECONDARY_BUDGET = 5, 8

# The pre-registered predictions, as corrected on documentary grounds on 2026-09-17 ("Sign
# conventions" in analysis_plan.md). Positive = the AlphaMissense direction. Envision_deltaPI is
# absent on purpose: its group's prediction rested on "severity", which a signed difference does
# not measure, so no valid prediction attaches to it.
PREDICTED_SIGN = {"DDmut_score": -1, "Consurf_score": +1, "MTR_score": +1, "HH:1.50": +1}

METADATA_COLUMNS = {
    "key", "Variant", "Significance", "Source", "Annotation", "Position", "position",
    "esm1b", "am", "am_class", "am_pathogenic", "esm_pathogenic", "direction",
    "discordant", "is_gnomad", "region", "am_ambiguous",
}


# --------------------------------------------------------------------------------------
# Provenance
# --------------------------------------------------------------------------------------
def sha256(path: Path, chunk: int = 1 << 20) -> str:
    """SHA-256 of a file, so a changed input is detectable rather than silent."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def environment_record(paths: dict[str, Path]) -> dict:
    """Versions and input checksums, for the reproducibility cell."""
    import scipy
    import sklearn
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "random_state": RANDOM_STATE,
        "checksums": {name: sha256(p) for name, p in paths.items()},
    }


# --------------------------------------------------------------------------------------
# Data loading and cohort construction
# --------------------------------------------------------------------------------------
def load_inputs(data_dir: Path | str = ".") -> dict[str, pd.DataFrame]:
    """Read the three source files exactly as they are on disk."""
    d = Path(data_dir)
    # DeepMind's proteome-wide release, cut to ABCA4 by extract_alphamissense.py. Its licence
    # and provenance lines start with '#'; the column header that follows them does not.
    am = pd.read_csv(d / "AlphaMissense_aa_substitutions_P78363.tsv", sep="\t", comment="#")
    return {
        "esm": pd.read_csv(d / "ESM1b-P78363.csv"),
        "am": am,
        "features": pd.read_csv(d / "ABCA4_mutations_annotated_with_features.csv"),
    }


def build_cohorts(raw: dict[str, pd.DataFrame]) -> dict:
    """Merge, apply exclusions and thresholds, and derive every cohort used downstream.

    Returns a dict whose keys are the cohort names used in the notebooks, plus a `counts`
    entry recording the size at each filtering step (the cohort-flow diagram in the README).
    """
    esm = raw["esm"].rename(columns={"variant": "key", "score": "esm1b", "pos": "position"})
    # The release already writes each variant as one key ("G1961E"). Only the key and the score
    # are kept, so the file's other columns (accession, published class) can never become
    # candidates in feature selection, which takes every column not listed as metadata.
    am_slim = raw["am"].rename(columns={"protein_variant": "key",
                                        "am_pathogenicity": "am"})[["key", "am"]]
    feat = raw["features"].rename(columns={"Variant": "key", "Position": "position"})

    # validate="m:1" asserts the right-hand key is unique. Both tables satisfy this today;
    # stating it means a future input with duplicated variant keys raises instead of silently
    # duplicating rows and reweighting the fit.
    df = (feat
          .merge(esm[["key", "esm1b"]], on="key", how="left", validate="m:1")
          .merge(am_slim, on="key", how="left", validate="m:1"))

    counts = {"annotated": len(df)}
    df = df[df[["esm1b", "am"]].notna().all(axis=1)].copy()
    counts["dual_scored"] = len(df)
    df = df[~df["Source"].isin(EXCLUDED_SOURCES)].copy()
    counts["after_source_exclusion"] = len(df)
    df = df[~df["Significance"].isin(EXCLUDED_SIGNIFICANCE)].copy()
    counts["analysis_cohort"] = len(df)

    df["am_pathogenic"] = df["am"] >= AM_PATHOGENIC
    df["esm_pathogenic"] = df["esm1b"] <= ESM_PATHOGENIC
    df["is_gnomad"] = df["Source"] == "gnomAD"

    labelled = df[df["Significance"].isin(["Benign", "Pathogenic"])].copy()
    labelled["y_true"] = labelled["Significance"] == "Pathogenic"

    disc = df[df["am_pathogenic"] != df["esm_pathogenic"]].copy()
    disc["direction"] = np.where(disc["am_pathogenic"], "AM_direction", "ESM_direction")
    disc["am_ambiguous"] = disc["am"].between(AM_AMBIGUOUS_LOW, AM_PATHOGENIC, inclusive="left")
    counts["discordant"] = len(disc)
    counts["ambiguous_band"] = int(disc["am_ambiguous"].sum())

    primary = disc[~disc["am_ambiguous"]].copy()          # ambiguous band excluded
    counts["with_gnomad"] = len(primary)
    selection = primary[~primary["is_gnomad"]].copy()     # the arm that fixes the feature set
    counts["primary"] = len(selection)
    counts["primary_am_direction"] = int((selection["direction"] == "AM_direction").sum())
    counts["primary_esm_direction"] = int((selection["direction"] == "ESM_direction").sum())
    counts["primary_positions"] = int(selection["position"].nunique())
    counts["primary_am_positions"] = int(
        selection.loc[selection["direction"] == "AM_direction", "position"].nunique())

    return {"merged": df, "labelled": labelled, "discordant": disc,
            "with_gnomad": primary, "selection": selection, "counts": counts}


# --------------------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------------------
def binary_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict:
    """Confusion counts plus MCC, precision, recall, F1 and specificity."""
    tp = int((y_true & y_pred).sum())
    fp = int((~y_true & y_pred).sum())
    fn = int((y_true & ~y_pred).sum())
    tn = int((~y_true & ~y_pred).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    spec = tn / (tn + fp) if tn + fp else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else float("nan")
    denom = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = ((tp * tn) - (fp * fn)) / denom if denom else float("nan")
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn, "MCC": mcc,
            "precision": prec, "recall": rec, "F1": f1, "specificity": spec}


def vif_series(frame: pd.DataFrame) -> pd.Series:
    """VIF by definition, 1 / (1 - R^2) of each column regressed on the others.

    The inverse-correlation-matrix shortcut is faster but returns large negative nonsense under
    exact linear dependence rather than diverging. Such dependencies exist in this feature set
    (Envision_deltaWeight = AA2_weight - AA1_weight) and are invisible to pairwise correlation
    when no single pair exceeds the cutoff.
    """
    X = frame.to_numpy(dtype=float)
    out = {}
    for i, col in enumerate(frame.columns):
        y = X[:, i]
        design = np.column_stack([np.ones(len(X)), np.delete(X, i, axis=1)])
        coef, *_ = np.linalg.lstsq(design, y, rcond=None)
        ss_res = float(((y - design @ coef) ** 2).sum())
        ss_tot = float(((y - y.mean()) ** 2).sum())
        r2 = 1.0 if ss_tot == 0 else 1.0 - ss_res / ss_tot
        out[col] = np.inf if r2 >= 1 - 1e-10 else 1.0 / (1.0 - r2)
    return pd.Series(out)


# --------------------------------------------------------------------------------------
# Feature selection — outcome-blind, five stages (see analysis_plan.md §6)
# --------------------------------------------------------------------------------------
ARPEGGIO_TYPES = ["Covalent", "VDWClash", "VDW", "Proximal", "Hbond", "WeakHbond", "Ionic",
                  "Aromatic", "Hydrophobic", "Carbonyl", "Polar", "WeakPolar", "PI-PI",
                  "Carbon-PI", "Cation-PI", "Donor-PI", "MetalSulphur-PI", "Amide-Amide",
                  "Amide-Ring"]
PHARMACOPHORES = ["Hydro", "Pos", "Neg", "Acc", "Don", "Aro", "Sul", "Neutral"]

GROUP_NAMES = {
    1: "Stability / ddG", 2: "Evolutionary conservation", 3: "Regional constraint",
    4: "Packing / burial",
    # Renamed 2026-09-17 from "Physicochemical severity": the selected feature is a SIGNED
    # difference, so it measures direction of chemical change, not magnitude.
    5: "Physicochemical change (directional)",
    6: "Interaction disruption", 7: "Disorder", 8: "DMS substitution propensity",
}

PREFERENCE = {
    1: (["DDmut_score"], "sole member; the direct ddG estimate"),
    2: (["Consurf_score", "Envision_delta_PSIC", "Envision_AA2_PSIC", "Envision_AA1_PSIC"],
        "ConSurf is the purpose-built phylogenetic conservation score"),
    3: (["MTR_score"], "sole member"),
    4: (["HH:1.50", "HH:3.00", "PP:3.00", "HP_1_50"] + PHARMACOPHORES + ARPEGGIO_TYPES,
        "hydrophobic-hydrophobic contact density is the most direct burial proxy"),
    5: (["Envision_deltavolume", "Envision_deltaPI", "Envision_deltaWeight",
         "Envision_AA2_pI", "Envision_AA2_weight"],
        "delta terms measure the change; absolute terms describe only the mutant"),
    6: (["d_Hbond", "d_Hydrophobic", "d_VDW", "d_Ionic"],
        "hydrogen bonding is the best-characterised non-covalent interaction"),
    7: (["IUPRED_score", "ANCHOR_score"], "IUPred scores disorder directly"),
    8: (["Demask_matrix", "Demask_entropy", "Demask_log2f_var"],
        "the substitution-matrix term is DeMaSk's core output"),
}


def assign_group(col: str) -> int | None:
    """Map a feature column to its pre-declared mechanism group."""
    if col == "DDmut_score":
        return 1
    if col == "Consurf_score" or "PSIC" in col:
        return 2
    if col == "MTR_score":
        return 3
    if col.startswith(("HH:", "PP:", "HP:", "HH_", "PP_", "HP_")):
        return 4
    if col in PHARMACOPHORES or col in ARPEGGIO_TYPES:
        return 4
    if col.startswith("Envision_"):
        return 5
    if col.startswith("d_"):
        return 6
    if col in ("IUPRED_score", "ANCHOR_score"):
        return 7
    if col.startswith("Demask_"):
        return 8
    return None


def select_features(cohort: pd.DataFrame) -> dict:
    """The five-stage outcome-blind selection. The response variable is never consulted."""
    candidates = [c for c in cohort.columns
                  if c not in METADATA_COLUMNS | {"Annotation", "Significance", "Source"}]
    X_all = cohort[candidates].apply(pd.to_numeric, errors="coerce")
    X_all = X_all.loc[:, X_all.notna().all() & (X_all.nunique() > 1)]
    assert "esm1b" not in X_all.columns and "am" not in X_all.columns, \
        "LEAKAGE: a predictor score reached the feature matrix"

    corr = X_all.corr().abs()
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
    near_dupes = [c for c in upper.columns if (upper[c] >= CORR_CUTOFF).any()]
    X = X_all.drop(columns=near_dupes)

    dropped = []
    while X.shape[1] > 1:
        v = vif_series(X)
        worst, val = v.idxmax(), v.max()
        if not np.isfinite(val) or val > VIF_CUTOFF:
            dropped.append((worst, val))
            X = X.drop(columns=[worst])
        else:
            break

    by_group: dict[int, list[str]] = {g: [] for g in GROUP_NAMES}
    for c in X.columns:
        g = assign_group(c)
        if g:
            by_group[g].append(c)

    reps: dict[int, str] = {}
    for g in GROUP_NAMES:
        prefs, _ = PREFERENCE[g]
        pick = next((p for p in prefs if p in by_group[g]), None)
        if pick is None and by_group[g]:
            pick = sorted(by_group[g])[0]
        if pick:
            reps[g] = pick

    ordered = [reps[g] for g in sorted(reps)]
    return {
        "eligible": X_all.shape[1], "after_dedup": len(X_all.columns) - len(near_dupes),
        "after_vif": X.shape[1], "vif_dropped": dropped, "by_group": by_group,
        "representatives": reps,
        "primary": ordered[:PRIMARY_BUDGET], "secondary": ordered[:SECONDARY_BUDGET],
        "survivors": list(X.columns),
    }


# --------------------------------------------------------------------------------------
# Modelling
# --------------------------------------------------------------------------------------
def build_xy(frame: pd.DataFrame, features: list[str]):
    """Positive class = AM_direction, so a positive coefficient means the AM-direction."""
    X = frame[features].apply(pd.to_numeric, errors="coerce")
    y = (frame["direction"] == "AM_direction").astype(int)
    return X, y, frame["position"]


def make_pipeline(C: float | None = None) -> Pipeline:
    """Scaler INSIDE the pipeline, so it refits within each fold rather than once on all data.

    L2 expressed as l1_ratio=0: penalty="l2" is deprecated in scikit-learn 1.8 and removed in
    1.10. Verified bit-identical (max difference 0.0 at C = 0.03, 0.1, 1.0).
    """
    kw = {} if C is None else {"C": C}
    return Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(l1_ratio=0, solver="lbfgs", class_weight="balanced",
                                   max_iter=5000, random_state=RANDOM_STATE, **kw)),
    ])


def nested_cv(frame: pd.DataFrame, features: list[str], c_grid=None) -> dict:
    """Outer loop estimates performance; inner loop chooses C on training data only."""
    c_grid = c_grid or C_GRID_EXTENDED
    X, y, groups = build_xy(frame, features)
    outer = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    aucs, chosen = [], []
    for tr, te in outer.split(X, y, groups):
        inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True, random_state=RANDOM_STATE)
        search = GridSearchCV(make_pipeline(), {"clf__C": c_grid},
                              scoring="roc_auc", cv=inner, refit=True)
        search.fit(X.iloc[tr], y.iloc[tr], groups=groups.iloc[tr])
        aucs.append(roc_auc_score(y.iloc[te], search.predict_proba(X.iloc[te])[:, 1]))
        chosen.append(search.best_params_["clf__C"])
    return {"aucs": aucs, "mean": float(np.mean(aucs)),
            "sd": float(np.std(aucs, ddof=1)), "chosen_C": chosen}


def fit_final(frame: pd.DataFrame, features: list[str], c_grid=None):
    """One model on the whole cohort, for reporting point-estimate coefficients."""
    c_grid = c_grid or C_GRID_EXTENDED
    X, y, groups = build_xy(frame, features)
    cv = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    search = GridSearchCV(make_pipeline(), {"clf__C": c_grid}, scoring="roc_auc", cv=cv, refit=True)
    search.fit(X, y, groups=groups)
    clf = search.best_estimator_.named_steps["clf"]
    return (search.best_estimator_, search.best_params_["clf__C"],
            pd.Series(clf.coef_[0], index=features))


# --------------------------------------------------------------------------------------
# Firth-penalised logistic regression — pre-registered sensitivity 4
# --------------------------------------------------------------------------------------
class FirthConvergenceError(ValueError):
    """A Firth fit that did not converge within its iteration limit.

    A ValueError on purpose: bootstrap_coefficients already counts a ValueError as a discarded
    resample and warns with the total, so a failed fit is disclosed rather than kept.
    """


class FirthLogisticRegression(ClassifierMixin, BaseEstimator):
    """Logistic regression maximising log L + 1/2 log det I, Firth's penalty (a Jeffreys prior).

    The penalty removes the first-order small-sample bias of maximum likelihood and keeps the
    estimates finite under separation (Firth 1993; Heinze & Schemper 2002), which is why
    sensitivity 4 uses it at EPV 5.6. Fitted by Newton-Raphson on the modified score

        U*(b) = Z'(y - p + h (1/2 - p)),   h = diagonal of the weighted hat matrix,

    where Z is the design with an intercept column. The intercept is penalised along with the
    slopes, as in logistf. Unweighted by design: class weights would change the penalty itself
    (analysis_plan.md, sensitivity 4). Convergence means max |U*| < tol, so a returned fit
    satisfies its own estimating equation.
    """

    def __init__(self, tol: float = FIRTH_TOL, max_iter: int = FIRTH_MAX_ITER):
        self.tol = tol
        self.max_iter = max_iter

    @staticmethod
    def modified_score(beta: np.ndarray, Z: np.ndarray, y: np.ndarray):
        """Firth's modified score and the Fisher information, both at beta."""
        p = expit(Z @ beta)
        w = p * (1.0 - p)
        info = Z.T @ (Z * w[:, None])
        h = w * np.einsum("ij,ji->i", Z, np.linalg.solve(info, Z.T))
        return Z.T @ (y - p + h * (0.5 - p)), info

    @staticmethod
    def penalised_loglik(beta: np.ndarray, Z: np.ndarray, y: np.ndarray) -> float:
        """log L(beta) + 1/2 log det I(beta): the objective the fit maximises."""
        eta = Z @ beta
        p = expit(eta)
        sign, logdet = np.linalg.slogdet(Z.T @ (Z * (p * (1.0 - p))[:, None]))
        if sign <= 0:
            return -np.inf
        return float(np.sum(y * eta - np.logaddexp(0.0, eta)) + 0.5 * logdet)

    def fit(self, X, y):
        Z = np.column_stack([np.ones(len(X)), np.asarray(X, dtype=float)])
        y = np.asarray(y, dtype=float)
        self.classes_ = np.array([0, 1])
        beta = np.zeros(Z.shape[1])
        current = self.penalised_loglik(beta, Z, y)
        for it in range(self.max_iter + 1):
            score, info = self.modified_score(beta, Z, y)
            if np.max(np.abs(score)) < self.tol:
                break
            if it == self.max_iter:
                raise FirthConvergenceError(
                    f"Firth fit not converged after {self.max_iter} iterations "
                    f"(max |modified score| {np.max(np.abs(score)):.2e}, tolerance {self.tol:g})")
            step = np.linalg.solve(info, score)
            # Cap any one coefficient's step at 5, as logistf does: under separation the first
            # Newton steps can be enormous. The cap shapes the path, not the solution.
            step *= min(1.0, 5.0 / np.max(np.abs(step)))
            # Halve the step while it lowers the objective. The relative slack stops rounding
            # noise near the optimum from being mistaken for a decrease.
            for _ in range(30):
                value = self.penalised_loglik(beta + step, Z, y)
                if value >= current - 1e-12 * (1.0 + abs(current)):
                    break
                step /= 2
            beta, current = beta + step, value
        self.n_iter_ = it
        self.intercept_ = beta[:1].copy()
        self.coef_ = beta[1:].reshape(1, -1).copy()
        return self

    def decision_function(self, X) -> np.ndarray:
        return np.asarray(X, dtype=float) @ self.coef_[0] + self.intercept_[0]

    def predict_proba(self, X) -> np.ndarray:
        p = expit(self.decision_function(X))
        return np.column_stack([1.0 - p, p])

    def predict(self, X) -> np.ndarray:
        return (self.decision_function(X) > 0).astype(int)


def make_firth_pipeline() -> Pipeline:
    """As make_pipeline, scaler inside, with the Firth fit in place of the L2 one."""
    return Pipeline([("scale", StandardScaler()), ("clf", FirthLogisticRegression())])


def firth_cv(frame: pd.DataFrame, features: list[str]) -> dict:
    """Cross-validated ROC-AUC of the Firth fit, on the same outer split as nested_cv.

    No inner loop: Firth has no tuning parameter, so there is nothing to select.
    """
    X, y, groups = build_xy(frame, features)
    outer = StratifiedGroupKFold(n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE)
    aucs = []
    for tr, te in outer.split(X, y, groups):
        pipe = make_firth_pipeline().fit(X.iloc[tr], y.iloc[tr])
        aucs.append(roc_auc_score(y.iloc[te], pipe.predict_proba(X.iloc[te])[:, 1]))
    return {"aucs": aucs, "mean": float(np.mean(aucs)), "sd": float(np.std(aucs, ddof=1))}


def bootstrap_coefficients(frame: pd.DataFrame, features: list[str],
                           n_boot: int = N_BOOT, c_grid=None,
                           estimator: str = "l2") -> pd.DataFrame:
    """Resamples RESIDUE POSITIONS, not rows.

    Rows at one position share their position-level feature values, so a row bootstrap would
    treat duplicated information as independent and produce intervals that are too narrow.
    C is re-selected inside each resample so the intervals include that uncertainty.

    estimator="firth" refits each resample with FirthLogisticRegression instead, which has no C
    to select (sensitivity 4). The draws come from the same seeded generator whatever the
    estimator, so every estimator sees the same resamples and any difference is its own.
    """
    if estimator not in ("l2", "firth"):
        raise ValueError(f"estimator must be 'l2' or 'firth', not {estimator!r}")
    c_grid = c_grid or C_GRID_EXTENDED
    X_full, y_full, g_full = build_xy(frame, features)
    positions = g_full.unique()
    idx_by_pos = {p: np.flatnonzero((g_full == p).to_numpy()) for p in positions}
    rng = np.random.default_rng(RANDOM_STATE)

    rows = []
    for _ in range(n_boot):
        drawn = rng.choice(positions, size=len(positions), replace=True)
        idx = np.concatenate([idx_by_pos[p] for p in drawn])
        yb = y_full.iloc[idx]
        if yb.nunique() < 2:
            continue
        Xb = X_full.iloc[idx]
        try:
            if estimator == "firth":
                # No C to choose, so no inner search and no group labels to build.
                fitted = make_firth_pipeline().fit(Xb, yb)
            else:
                gb = pd.Series(np.concatenate([[p] * len(idx_by_pos[p]) for p in drawn]),
                               index=Xb.index)
                inner = StratifiedGroupKFold(n_splits=N_INNER, shuffle=True,
                                             random_state=RANDOM_STATE)
                search = GridSearchCV(make_pipeline(), {"clf__C": c_grid},
                                      scoring="roc_auc", cv=inner, refit=True)
                fitted = search.fit(Xb, yb, groups=gb).best_estimator_
            rows.append(fitted.named_steps["clf"].coef_[0])
        except ValueError:
            # The two expected failures: a resample too unbalanced for the inner stratified
            # folds, and a Firth fit that did not converge (FirthConvergenceError). Catching
            # Exception here once meant a genuine bug would have thinned the bootstrap silently
            # instead of stopping it.
            continue

    boot = pd.DataFrame(rows, columns=features)
    summary = pd.DataFrame({
        "mean": boot.mean(),
        "CI_2.5%": boot.quantile(0.025),
        "CI_97.5%": boot.quantile(0.975),
        "P(beta>0)": (boot > 0).mean(),
    })
    summary["excludes_0"] = np.sign(summary["CI_2.5%"]) == np.sign(summary["CI_97.5%"])
    summary["sign_stability"] = summary["P(beta>0)"].apply(lambda p: max(p, 1 - p))
    summary.attrs["n_success"] = len(boot)
    if len(boot) < n_boot:
        warnings.warn(
            f"bootstrap: {n_boot - len(boot)} of {n_boot} resamples were discarded "
            f"(single-class draw, inner-search failure or non-converged fit); "
            f"intervals rest on {len(boot)}.",
            RuntimeWarning, stacklevel=2)
    return summary


def verdicts(summary: pd.DataFrame) -> dict[str, str]:
    """Each feature's verdict against PREDICTED_SIGN, from a bootstrap summary.

    CONFIRMED: the interval excludes zero on the predicted side. CONTRADICTED: it excludes zero
    on the other side. Computed rather than typed: a verdict typed into a table is right only
    for the cohort it was typed against, and the cohort was redefined on 2026-09-24.
    """
    out = {}
    for f, r in summary.iterrows():
        want = PREDICTED_SIGN.get(f)
        if want is None:
            out[f] = "no prediction"
        elif not r["excludes_0"]:
            out[f] = "not confirmed"
        else:
            out[f] = "CONFIRMED" if np.sign(r["mean"]) == want else "CONTRADICTED"
    return out


def confirmed_signs(summary: pd.DataFrame) -> dict[str, int]:
    """The features a bootstrap summary confirms, each with its predicted sign.

    Every sensitivity analysis tests exactly this set (analysis_plan.md, "Cohort redefinition"),
    so it has one definition here rather than a copy in each script.
    """
    return {f: PREDICTED_SIGN[f] for f, v in verdicts(summary).items() if v == "CONFIRMED"}


def permutation_null(frame: pd.DataFrame, features: list[str],
                     n_perm: int = N_PERM, C: float = PERM_C) -> dict:
    """Shuffle the outcome AT POSITION LEVEL and refit, to test the procedure itself.

    A null centred anywhere but 0.5 would mean the machinery manufactures signal.
    """
    X, y, g = build_xy(frame, features)

    def cv_auc(y_vec: pd.Series) -> float:
        scores = []
        for tr, te in StratifiedGroupKFold(
                n_splits=N_OUTER, shuffle=True, random_state=RANDOM_STATE).split(X, y_vec, g):
            pipe = make_pipeline(C=C)
            pipe.fit(X.iloc[tr], y_vec.iloc[tr])
            scores.append(roc_auc_score(y_vec.iloc[te], pipe.predict_proba(X.iloc[te])[:, 1]))
        return float(np.mean(scores))

    observed = cv_auc(y)
    pos_labels = frame.groupby("position")["direction"].first()
    rng = np.random.default_rng(RANDOM_STATE)
    null = []
    for _ in range(n_perm):
        shuffled = pd.Series(rng.permutation(pos_labels.values), index=pos_labels.index)
        y_shuf = (frame["position"].map(shuffled) == "AM_direction").astype(int)
        if y_shuf.nunique() < 2:
            continue
        null.append(cv_auc(y_shuf))

    null = np.array(null)
    n_exceed = int((null >= observed).sum())
    return {"observed": observed, "null": null, "null_mean": float(null.mean()),
            "null_sd": float(null.std(ddof=1)), "null_max": float(null.max()),
            "n_exceed": n_exceed, "p_value": (n_exceed + 1) / (len(null) + 1),
            "n_perm": len(null)}


# --------------------------------------------------------------------------------------
# Fingerprint — the acceptance test for Phase 2
# --------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------
# Circularity diagnostic
# --------------------------------------------------------------------------------------
CIRC_GROUPS = {
    "DDmut_score": ["DDmut_score"],
    "HH:1.50": ["HH:1.50"],
    "Consurf_score": ["Consurf_score"],
    "MTR_score": ["MTR_score"],
    "Envision_deltaPI": ["Envision_deltaPI"],
    "structural_pair": ["DDmut_score", "HH:1.50"],
    "evolutionary_pair": ["Consurf_score", "MTR_score"],
    "all_five": None,           # filled with the primary feature set at call time
}


def circularity_asymmetry(frame: pd.DataFrame, features: list[str],
                          n_boot: int = N_BOOT) -> pd.DataFrame:
    """How much better does a feature explain AlphaMissense's scores than ESM1b's?

    The outcome modelled elsewhere is the DIRECTION of disagreement, which can only be driven
    by features that move the two predictors differently. A feature explaining both equally
    well contributes nothing directional however strongly it correlates with either. So the
    quantity of interest is not R^2 against AlphaMissense but the asymmetry between the two:

        asymmetry = R2(AlphaMissense score ~ X) - R2(ESM1b score ~ X)

    Both scores are oriented so that higher means more pathogenic, which for ESM1b's
    log-likelihood ratio means negating it.

    Computed on every dual-scored variant with complete features, not only the discordant
    ones, so the answer is not conditioned on the outcome being modelled. Resamples residue
    positions, as the main bootstrap does.
    """
    from sklearn.linear_model import LinearRegression

    df = frame
    num = df[features].apply(pd.to_numeric, errors="coerce")
    keep = num.notna().all(axis=1) & df["am"].notna() & df["esm1b"].notna()
    df, num = df[keep].reset_index(drop=True), num[keep].reset_index(drop=True)

    groups = {k: (features if v is None else v) for k, v in CIRC_GROUPS.items()}

    def r2_pair(idx: np.ndarray, cols: list[str]) -> tuple[float, float]:
        d, n = df.iloc[idx], num.iloc[idx]
        z = lambda v: (v - v.mean()) / v.std(ddof=0)          # noqa: E731
        X = StandardScaler().fit_transform(n[cols])
        am, esm = z(d["am"]), z(-d["esm1b"])
        return (LinearRegression().fit(X, am).score(X, am),
                LinearRegression().fit(X, esm).score(X, esm))

    def asym(idx: np.ndarray, cols: list[str]) -> float:
        r2_am, r2_esm = r2_pair(idx, cols)
        return r2_am - r2_esm

    positions = df["position"].unique()
    idx_by_pos = {p: np.flatnonzero(df["position"].values == p) for p in positions}
    rng = np.random.default_rng(RANDOM_STATE)

    # Each tool's own R^2, reported beside the asymmetry: a feature can explain both tools
    # strongly and still contribute nothing directional, and the prose says so with numbers.
    pairs = {k: r2_pair(np.arange(len(df)), c) for k, c in groups.items()}
    point = {k: a - e for k, (a, e) in pairs.items()}
    draws: dict[str, list[float]] = {k: [] for k in groups}
    for _ in range(n_boot):
        drawn = rng.choice(positions, size=len(positions), replace=True)
        idx = np.concatenate([idx_by_pos[p] for p in drawn])
        for k, cols in groups.items():
            draws[k].append(asym(idx, cols))

    out = pd.DataFrame({
        "r2_am": {k: a for k, (a, _) in pairs.items()},
        "r2_esm": {k: e for k, (_, e) in pairs.items()},
        "asymmetry": pd.Series(point),
        "CI_2.5%": {k: float(np.percentile(v, 2.5)) for k, v in draws.items()},
        "CI_97.5%": {k: float(np.percentile(v, 97.5)) for k, v in draws.items()},
    })
    out["excludes_0"] = np.sign(out["CI_2.5%"]) == np.sign(out["CI_97.5%"])
    out.attrs["n_variants"] = len(df)
    out.attrs["n_positions"] = len(positions)
    return out


# --------------------------------------------------------------------------------------
# Presentation
# --------------------------------------------------------------------------------------
def forest_plot(summaries: dict[str, pd.DataFrame], expected_sign: dict, title: str,
                path=None):
    """Forest plot of bootstrapped coefficients. Returns (figure, path or None).

    Colour encodes the verdict against the pre-registered prediction: green confirms, red
    contradicts, grey means the interval spans zero or no prediction was made.

    The caller displays and closes the figure. Returning it rather than closing it here is
    what lets the notebooks render it inline as well as write it to disk — the previous
    arrangement saved to a file and closed immediately, so no reader ever saw a plot.

    matplotlib is imported lazily: scripts that only compute should not pay for it.
    """
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(summaries), figsize=(5.6 * len(summaries), 4.4),
                             sharex=True)
    axes = np.atleast_1d(axes)
    for ax, (label, s_) in zip(axes, summaries.items()):
        s_ = s_.iloc[::-1]
        ypos = np.arange(len(s_))
        colours = []
        for f, r in s_.iterrows():
            exp = expected_sign.get(f)
            if exp is None or not r["excludes_0"]:
                colours.append("#7a8590")
            else:
                colours.append("#2f6b42" if np.sign(r["mean"]) == exp else "#9b3d26")
        ax.hlines(ypos, s_["CI_2.5%"], s_["CI_97.5%"], color=colours, linewidth=2.4)
        ax.scatter(s_["mean"], ypos, color=colours, zorder=3, s=42)
        ax.axvline(0, color="#131a20", linewidth=1, linestyle="--", alpha=0.6)
        ax.set_yticks(ypos); ax.set_yticklabels(s_.index, fontsize=9)
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("standardised coefficient  (positive = AM-direction)", fontsize=9)
        ax.grid(axis="x", alpha=0.25)
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    if path is not None:
        Path(path).parent.mkdir(exist_ok=True, parents=True)
        fig.savefig(path, dpi=200, bbox_inches="tight")
    return fig, path


# Fingerprint fields that exist only in a full run. The gate needs these by name: without
# them it can only compare the intersection of reference and result, which lets a DROPPED
# output pass unnoticed — the exact failure the gate exists to catch.
FULL_ONLY_FIELDS = ("bootstrap_mean", "bootstrap_excludes_0",
                    "permutation_observed", "permutation_null_mean", "permutation_p",
                    "circularity_asymmetry", "circularity_excludes_0")


def results_fingerprint(data_dir: Path | str = ".", full: bool = True) -> dict:
    """Compute the headline numbers that define whether the analysis reproduced.

    Every notebook edition should emit an identical fingerprint. `test_equivalence.py`
    compares them and exits non-zero on any mismatch.

    Set `full=False` to skip the bootstrap and permutation (fast structural check only).
    """
    cohorts = build_cohorts(load_inputs(data_dir))
    sel = select_features(cohorts["selection"])
    fp: dict = {"counts": dict(cohorts["counts"]),
                "features_primary": list(sel["primary"]),
                "features_secondary": list(sel["secondary"]),
                "n_eligible": sel["eligible"], "n_after_vif": sel["after_vif"]}

    cv = nested_cv(cohorts["selection"], sel["primary"])
    fp["primary_auc_mean"] = round(cv["mean"], 6)
    fp["primary_auc_sd"] = round(cv["sd"], 6)

    _, C, coefs = fit_final(cohorts["selection"], sel["primary"])
    fp["final_C"] = C
    fp["final_coefficients"] = {k: round(float(v), 6) for k, v in coefs.items()}

    if full:
        boot = bootstrap_coefficients(cohorts["selection"], sel["primary"])
        fp["bootstrap_mean"] = {k: round(float(v), 6) for k, v in boot["mean"].items()}
        fp["bootstrap_excludes_0"] = {k: bool(v) for k, v in boot["excludes_0"].items()}
        perm = permutation_null(cohorts["selection"], sel["primary"])
        fp["permutation_observed"] = round(perm["observed"], 6)
        fp["permutation_null_mean"] = round(perm["null_mean"], 6)
        fp["permutation_p"] = round(perm["p_value"], 6)
        circ = circularity_asymmetry(cohorts["merged"], sel["primary"])
        fp["circularity_asymmetry"] = {k: round(float(v), 6) for k, v in circ["asymmetry"].items()}
        fp["circularity_excludes_0"] = {k: bool(v) for k, v in circ["excludes_0"].items()}

    # Keep FULL_ONLY_FIELDS honest: if a field is added or renamed above without updating the
    # tuple, the gate would quietly stop checking it.
    present = set(FULL_ONLY_FIELDS) & set(fp)
    assert present == (set(FULL_ONLY_FIELDS) if full else set()), \
        f"FULL_ONLY_FIELDS out of sync (full={full}, present={sorted(present)})"
    return fp
