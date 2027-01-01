"""Extract, transform (validate and clean). Invalid rows are kept with a reason, never silently dropped."""
from pathlib import Path
import pandas as pd
from garbha.config import RAW_COLUMNS, TARGET, VALID_RANGES

YES = {"1", "1.0", "yes", "y", "true", "success"}
NO = {"0", "0.0", "no", "n", "false", "failure"}


def extract(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input not found: {path}")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def parse_outcome(value):
    v = str(value).strip().lower()
    if v in YES:
        return 1
    if v in NO:
        return 0
    return None


def transform(raw):
    """Returns (clean, rejected, quality)."""
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in RAW_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df = df[RAW_COLUMNS].apply(lambda s: s.astype(str).str.strip())
    rows_in = len(df)

    numeric = pd.DataFrame(
        {c: pd.to_numeric(df[c], errors="coerce") for c in VALID_RANGES}, index=df.index)
    outcome = df[TARGET].map(parse_outcome)

    reasons = []
    for idx in df.index:
        problems = []
        for col, (lo, hi) in VALID_RANGES.items():
            v = numeric.at[idx, col]
            if pd.isna(v):
                problems.append(f"{col} missing or not a number")
            elif not lo <= v <= hi:
                problems.append(f"{col} outside {lo} to {hi}")
        if pd.isna(outcome.at[idx]):
            problems.append("unrecognized outcome")
        reasons.append("; ".join(problems))

    reason = pd.Series(reasons, index=df.index)
    valid = reason.eq("")
    rejected = df.loc[~valid].assign(reason=reason[~valid]).reset_index(drop=True)

    clean = numeric.loc[valid].copy()
    clean[TARGET] = outcome.loc[valid].astype(int)
    clean["embryos_transferred"] = clean["embryos_transferred"].astype(int)
    clean["embryo_grade"] = clean["embryo_grade"].astype(int)
    before = len(clean)
    clean = clean.drop_duplicates().reset_index(drop=True)

    quality = {
        "rows_in": rows_in,
        "rows_valid": len(clean),
        "rows_rejected": int((~valid).sum()),
        "duplicates_removed": before - len(clean),
        "success_rate_pct": round(100 * clean[TARGET].mean(), 1) if len(clean) else 0.0,
    }
    return clean, rejected, quality