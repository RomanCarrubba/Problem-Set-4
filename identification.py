"""Three identification strategies behind one interface (ECON 5200 PS4)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from rdrobust import rdrobust

CONTROLS = "Q('prior earnings') + education + Q('job search') + eligible"
DISTANCE = "Q('distance to programme')"

# your estimator for selection on observables

def selection_on_observables(data: pd.DataFrame, cutoff: float) -> float:
    """Estimate the average effect by adjusting for observed covariates."""
    fit = smf.ols(
        f"earnings ~ enrolled_num + {CONTROLS} + {DISTANCE}",
        data=data, missing="raise",
    ).fit()
    return float(fit.params["enrolled_num"])

# your IV estimator (distance as the instrument)

def instrumental_variables(data: pd.DataFrame, cutoff: float) -> float:
    """Estimate the distance-complier effect using two-stage least squares.

    Returns only a point estimate; ordinary second-stage OLS standard errors
    are not valid IV standard errors.
    """
    first = smf.ols(
        f"enrolled_num ~ {DISTANCE} + {CONTROLS}",
        data=data, missing="raise",
    ).fit()

    if abs(first.params[DISTANCE]) < 1e-12:
        raise ValueError("Distance has no detectable first-stage coefficient.")

    iv_data = data.assign(predicted_enrollment=first.fittedvalues)
    second = smf.ols(
        f"earnings ~ predicted_enrollment + {CONTROLS}",
        data=iv_data, missing="raise",
    ).fit()
    return float(second.params["predicted_enrollment"])

# your fuzzy RD estimator (the eligibility cutoff)

def fuzzy_rd(data: pd.DataFrame, cutoff: float) -> float:
    """Estimate the effect for eligibility compliers at the cutoff."""
    running = cutoff - data["prior earnings"]

    if (running == 0).any():
        raise ValueError("Workers exactly at the cutoff need special handling.")

    fit = rdrobust(
        y=data["earnings"],
        x=running,
        c=0,
        fuzzy=data["enrolled_num"],
        cluster=data["office"],
        vce="cr1",
    )
    return float(fit.coef.loc["Robust", "Coeff"])


if __name__ == "__main__":
    #setting up simulation
    rng = np.random.default_rng(2025)
    n = 40_000
    cutoff = 25_000.0

    prior = rng.uniform(15_000, 35_000, n)
    education = rng.normal(12, 2, n)
    job_search = rng.normal(5, 2, n)
    distance = rng.choice([2.0, 8.0], n)
    office = rng.integers(0, 50, n)
    eligible = prior < cutoff

    baseline = (
        26_000 + 0.5 * (prior - cutoff)
        + 300 * education + 200 * job_search
    )

    base = pd.DataFrame({
        "prior earnings": prior,
        "education": education,
        "job search": job_search,
        "distance to programme": distance,
        "eligible": eligible,
        "office": office,
    })

    # world 1 where selection depends only on observed characteristics.
    probability = 1 / (1 + np.exp(-(-1 + 0.1 * education + 0.4 * eligible)))
    enrolled = rng.random(n) < probability
    truth_average = 1_200.0

    obs = base.assign(
        enrolled=enrolled,
        earnings=baseline + truth_average * enrolled + rng.normal(0, 1500, n),
    )

    # world 2 where distance is random, but latent motivation affects enrollment.
    latent = rng.normal(0, 1, n)
    near_takeup = latent > -0.7
    far_takeup = latent > 0.7
    compliers = near_takeup & ~far_takeup

    effect = np.where(compliers, 1_500.0, 2_100.0)
    enrolled = np.where(distance == 2, near_takeup, far_takeup)

    iv = base.assign(
        enrolled=enrolled,
        earnings=baseline + 1000 * latent + effect * enrolled
                 + rng.normal(0, 1500, n),
    )
    truth_compliers = float(effect[compliers].mean())

    # world 3 where eligibility changes take-up but has no direct earnings effect.
    latent = rng.normal(0, 1, n)
    eligible_takeup = latent > -0.7
    ineligible_takeup = latent > 0.7
    cutoff_compliers = eligible_takeup & ~ineligible_takeup

    effect = np.where(cutoff_compliers, 1_800.0, 2_400.0)
    enrolled = np.where(eligible, eligible_takeup, ineligible_takeup)

    rd = base.assign(
        enrolled=enrolled,
        earnings=baseline + 500 * latent + effect * enrolled
                 + rng.normal(0, 500, n),
    )
    truth_cutoff = 1_800.0

    for design, world, truth in [
        ("observables", obs, truth_average),
        ("iv", iv, truth_compliers),
        ("rd", rd, truth_cutoff),
    ]:
        result = estimate(world, design, cutoff)
        print(f"{design}: estimate ${result:,.0f}; target ${truth:,.0f}")
        assert abs(result - truth) < 300, f"{design} did not recover its target"

    print("All three self-checks passed.")

