"""FMEA / FMECA: three methodologies, kept deliberately separate.

There is no mature FMEA package on PyPI. The plausible names belong to other
domains (`fmea` is an encryption algorithm; `pyrca` analyses concrete
structures). In practice an FMEA is a spreadsheet with rules; the value lies in
validating the schema and computing the indices consistently and auditably.

Three prioritization schemes, which are NOT interchangeable:

1. RPN = S x O x D  (SAE J1739 / AIAG 4th ed.; LEGACY)
   Rightly criticized: 1x10x10 = 10x10x1 = 100, yet severity 1 is irrelevant
   and an undetectable severity 10 is critical. Kept for historical
   compatibility.

2. AP, Action Priority (AIAG-VDA 1st ed., 2019; CURRENT)
   Replaces the RPN with a decision table S x O x D -> {H, M, L}. It is NOT a
   formula. See `score_ap()`: the table is loaded from a file, never embedded
   here; the docstring of `load_ap_table` explains why.

3. Criticality number, MIL-STD-1629A, Task 102 (aerospace / defense)
   Quantitative, where the other two are ordinal. Checked against the text of
   the standard, Task 102, paragraphs 3.2.1.3 to 3.2.1.7:

       Cm = beta * alpha * lambda_p * t          (per failure mode)
       Cr = sum(Cm) over the item's modes        (per item)

   with::

       beta     = conditional probability of mission loss
       alpha    = failure mode ratio (fraction of the part failure rate
                  due to this mode)
       lambda_p = part failure rate
       t        = duration of the mission phase (hours or cycles)

   This is the link to the quantitative side: lambda_p can come from Weibull
   fits.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Common schema
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = [
    "item",
    "failure_mode",
    "effect",
    "cause",
    "control",
    "severity",     # S, 1-10
    "occurrence",   # O, 1-10
    "detection",    # D, 1-10 (10 = undetectable)
]

SCALE_COLUMNS = ["severity", "occurrence", "detection"]

ActionPriority = Literal["H", "M", "L"]

# MIL-STD-1629A, 4.4.3: severity classification (categories I-IV, no 1-10 scale).
MIL_SEVERITY_CATEGORIES = {
    "I": "Catastrophic - may cause death or loss of the weapon system",
    "II": "Critical - severe injury, major damage, results in mission loss",
    "III": "Marginal - minor injury or damage, mission delay or degradation",
    "IV": "Minor - no injury or damage; causes unscheduled maintenance",
}


@dataclass
class FMEAConfig:
    """Thresholds for the legacy RPN. Adjust them to your organization's standard."""

    rpn_threshold: int = 100
    severity_critical: int = 9
    scale_min: int = 1
    scale_max: int = 10


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate(df: pd.DataFrame, cfg: FMEAConfig | None = None) -> pd.DataFrame:
    """Validates schema and scales. Raises ValueError listing every problem found."""
    cfg = cfg or FMEAConfig()
    problems: list[str] = []

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        problems.append(f"missing columns: {missing}")

    for col in SCALE_COLUMNS:
        if col not in df.columns:
            continue
        s = pd.to_numeric(df[col], errors="coerce")
        if s.isna().any():
            problems.append(f"'{col}' is not numeric on rows {df.index[s.isna()].tolist()}")
            continue
        out = ~s.between(cfg.scale_min, cfg.scale_max)
        if out.any():
            problems.append(
                f"'{col}' outside the {cfg.scale_min}-{cfg.scale_max} scale "
                f"on rows {df.index[out].tolist()}"
            )

    if problems:
        raise ValueError("invalid FMEA:\n  - " + "\n  - ".join(problems))
    return df


# ---------------------------------------------------------------------------
# 1. Legacy RPN (SAE J1739)
# ---------------------------------------------------------------------------

def score_rpn(df: pd.DataFrame, cfg: FMEAConfig | None = None) -> pd.DataFrame:
    """Classic RPN. LEGACY: prefer `score_ap` for new work."""
    cfg = cfg or FMEAConfig()
    validate(df, cfg)

    out = df.copy()
    out["rpn"] = out.severity * out.occurrence * out.detection
    out["criticality_so"] = out.severity * out.occurrence  # ignores detection

    out["action_required"] = (out.rpn >= cfg.rpn_threshold) | (
        out.severity >= cfg.severity_critical
    )
    out["driver"] = "—"
    hi_rpn = out.rpn >= cfg.rpn_threshold
    hi_sev = out.severity >= cfg.severity_critical
    out.loc[hi_rpn, "driver"] = "RPN"
    out.loc[hi_sev, "driver"] = "severity"
    out.loc[hi_rpn & hi_sev, "driver"] = "RPN + severity"

    return out.sort_values(
        ["action_required", "severity", "rpn"], ascending=[False, False, False]
    )


# ---------------------------------------------------------------------------
# 2. AIAG-VDA Action Priority
# ---------------------------------------------------------------------------

def ap_table_template() -> pd.DataFrame:
    """Empty table with all 1000 S x O x D combinations and a blank `ap` column."""
    rows = product(range(1, 11), repeat=3)
    df = pd.DataFrame(rows, columns=["severity", "occurrence", "detection"])
    df["ap"] = ""
    return df


def load_ap_table(path: str | Path) -> dict[tuple[int, int, int], str]:
    """Loads the AP table from a CSV with columns severity, occurrence, detection, ap.

    Why the table is NOT embedded in this file:

      - It has 1000 cells and is published in the AIAG-VDA FMEA Handbook
        (1st ed., 2019), which is licensed material. Transcribing it from memory
        would be irresponsible: a single wrong cell flips the priority of a
        safety action.
      - Organizations often customize the table.

    Write `ap_table_template()` to CSV and fill the `ap` column from your copy
    of the handbook. `validate_ap_table` then checks completeness and
    monotonicity.
    """
    df = pd.read_csv(path)
    need = {"severity", "occurrence", "detection", "ap"}
    if not need.issubset(df.columns):
        raise ValueError(f"the AP table CSV needs the columns {sorted(need)}")

    df = df[df.ap.astype(str).str.strip() != ""]
    table = {}
    for r in df.itertuples(index=False):
        ap = str(r.ap).strip().upper()
        if ap not in {"H", "M", "L"}:
            raise ValueError(f"invalid AP {ap!r} at S={r.severity} O={r.occurrence} D={r.detection}")
        table[(int(r.severity), int(r.occurrence), int(r.detection))] = ap
    return table


def validate_ap_table(table: dict[tuple[int, int, int], str]) -> None:
    """Checks completeness (1000 cells) and monotonicity.

    Monotonicity: raising S, O or D, with the other two fixed, must never LOWER
    the action priority. Passing this check does not prove the table matches
    the handbook; it catches transcription errors that swap H and L.
    """
    rank = {"L": 0, "M": 1, "H": 2}
    expected = set(product(range(1, 11), repeat=3))
    missing = expected - set(table)
    if missing:
        raise ValueError(f"incomplete AP table: {len(missing)} cells missing, e.g. {sorted(missing)[:5]}")

    violations = []
    for s, o, d in expected:
        for ds, do, dd in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
            nxt = (s + ds, o + do, d + dd)
            if nxt in table and rank[table[nxt]] < rank[table[(s, o, d)]]:
                violations.append(((s, o, d), table[(s, o, d)], nxt, table[nxt]))
    if violations:
        raise ValueError(
            f"AP table is not monotonic at {len(violations)} points, e.g. {violations[:3]}"
        )


def score_ap(df: pd.DataFrame, table: dict[tuple[int, int, int], str]) -> pd.DataFrame:
    """Assigns AP (H/M/L) to each row by table lookup. Sorts by priority."""
    validate(df)
    out = df.copy()

    def lookup(r) -> str:
        key = (int(r.severity), int(r.occurrence), int(r.detection))
        if key not in table:
            raise KeyError(f"S/O/D combination missing from the AP table: {key}")
        return table[key]

    out["ap"] = out.apply(lookup, axis=1)
    order = {"H": 0, "M": 1, "L": 2}
    out["_k"] = out.ap.map(order)
    return out.sort_values(["_k", "severity"], ascending=[True, False]).drop(columns="_k")


# ---------------------------------------------------------------------------
# 3. MIL-STD-1629A Criticality (Task 102)
# ---------------------------------------------------------------------------

def failure_mode_criticality(beta, alpha, lambda_p, t):
    """Cm = beta * alpha * lambda_p * t   (MIL-STD-1629A, 3.2.1.6).

    beta     : conditional probability of mission loss, 0..1
    alpha    : failure mode ratio, 0..1 (an item's modes sum to 1)
    lambda_p : part failure rate (failures per hour or per cycle)
    t        : duration of the mission phase (same time unit as lambda_p)
    """
    beta = np.asarray(beta, dtype=float)
    alpha = np.asarray(alpha, dtype=float)
    if np.any((beta < 0) | (beta > 1)):
        raise ValueError("beta must lie in [0, 1]")
    if np.any((alpha < 0) | (alpha > 1)):
        raise ValueError("alpha (failure mode ratio) must lie in [0, 1]")
    return beta * alpha * np.asarray(lambda_p, dtype=float) * np.asarray(t, dtype=float)


def item_criticality(df: pd.DataFrame, group: str = "item") -> pd.DataFrame:
    """Cr = sum of the Cm of the item's modes, per severity classification.

    Expects columns: item, severity_category, beta, alpha, lambda_p, t.
    The standard sums Cm within ONE severity category; summing across
    categories would mix consequences that cannot be compared.
    """
    need = {"item", "severity_category", "beta", "alpha", "lambda_p", "t"}
    if not need.issubset(df.columns):
        raise ValueError(f"missing columns: {sorted(need - set(df.columns))}")

    bad = df.loc[~df.severity_category.isin(MIL_SEVERITY_CATEGORIES), "severity_category"]
    if len(bad):
        raise ValueError(f"invalid categories {bad.unique().tolist()}; use I, II, III, IV")

    out = df.copy()
    out["cm"] = failure_mode_criticality(out.beta, out.alpha, out.lambda_p, out.t)

    # Physical check: the alphas of an item's modes must sum to 1.
    sums = out.groupby(group).alpha.sum()
    off = sums[(sums - 1.0).abs() > 1e-6]
    if len(off):
        raise ValueError(
            "failure mode ratios (alpha) do not sum to 1 for: "
            + ", ".join(f"{k} (sum={v:.4f})" for k, v in off.items())
        )

    return (
        out.groupby([group, "severity_category"], as_index=False)
        .cm.sum()
        .rename(columns={"cm": "cr"})
        .sort_values("cr", ascending=False)
    )


def template() -> pd.DataFrame:
    """Empty FMEA worksheet with the correct schema."""
    return pd.DataFrame(columns=REQUIRED_COLUMNS)
