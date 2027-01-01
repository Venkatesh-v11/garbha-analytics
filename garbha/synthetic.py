"""Generates SYNTHETIC cycles for demos and tests. These are not real patients."""
import numpy as np
import pandas as pd
from garbha.config import DEFAULT_INPUT


def generate(n=3000, seed=42, dirty_fraction=0.02):
    rng = np.random.default_rng(seed)
    age = np.clip(rng.normal(34, 5, n), 18, 55).round(1)
    amh = np.clip(rng.lognormal(0.7, 0.6, n), 0.1, 15).round(2)
    embryos = rng.integers(1, 4, n)
    grade = rng.integers(1, 6, n)
    endo = np.clip(rng.normal(9.5, 2.0, n), 4, 20).round(1)

    logit = 0.8 - 0.12 * (age - 30) + 0.25 * (amh - 2.5) + 0.35 * (grade - 3) + 0.10 * (endo - 9)
    success = rng.random(n) < 1 / (1 + np.exp(-logit))

    outcome = np.where(success, "1", "0").astype(object)
    text_style = rng.random(n) < 0.1
    outcome[text_style & success] = "yes"
    outcome[text_style & ~success] = "no"

    df = pd.DataFrame({
        "age": age, "amh": amh, "embryos_transferred": embryos,
        "embryo_grade": grade, "endometrium_mm": endo, "successful": outcome,
    }).astype(object)

    # Inject realistic dirty rows so the ETL rejection logic is exercised.
    bad = rng.choice(n, size=int(n * dirty_fraction), replace=False)
    third = len(bad) // 3
    df.loc[bad[:third], "age"] = 99
    df.loc[bad[third:2 * third], "amh"] = ""
    df.loc[bad[2 * third:], "successful"] = "maybe"
    return pd.concat([df, df.head(10)], ignore_index=True)


def write_demo_csv(path=DEFAULT_INPUT, n=3000):
    path.parent.mkdir(parents=True, exist_ok=True)
    generate(n).to_csv(path, index=False)
    return path


if __name__ == "__main__":
    print(f"[OK] SYNTHETIC demo data written: {write_demo_csv()}")