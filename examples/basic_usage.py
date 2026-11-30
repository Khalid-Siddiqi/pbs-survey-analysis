"""Basic usage of pbs-survey-analysis with synthetic household data.

Run:  python examples/basic_usage.py
No PBS microdata is used; the households below are randomly generated.
"""
import numpy as np
import pandas as pd

from pbs_survey_analysis import weighted_quintiles

rng = np.random.default_rng(42)
n = 1_000
households = pd.DataFrame({
    "household_size": rng.integers(1, 11, n),
    "household_weight": rng.uniform(500, 3_000, n),        # each household represents this many households
})
# consumption per person per month: skewed, and lower in larger households (as in real surveys)
households["consumption_per_person"] = rng.lognormal(9.2, 0.5, n) / np.sqrt(households.household_size / 4)

# 1. quintiles of households (default)
res = weighted_quintiles(households, welfare="consumption_per_person", weight="household_weight",
                         household_size="household_size")
print("Basis:", res.basis)
print("\nCut-points (consumption per person per month):")
print(res.thresholds.round(0).to_string())
print("\nSummary:")
print(res.summary.round(1).to_string())
print("\nFirst rows with their quintile:")
print(res.data.head().round(1).to_string())

# 2. quintiles of people: each quintile holds 20% of people, so the poorest quintile holds fewer (larger) households
pop = weighted_quintiles(households, welfare="consumption_per_person", weight="household_weight",
                         basis="population", household_size="household_size")
print("\nBasis:", pop.basis)
print(pop.summary[["pct_households", "pct_people"]].round(1).to_string())

# 3. the same quintiles, with values shown in PPP dollars per person per day.
#    ILLUSTRATIVE rate only: use the rate, reference year and price adjustment that fit your study, and report them.
ILLUSTRATIVE_RATE = 67.96                                    # local currency per PPP dollar
households["consumption_per_person_day"] = households.consumption_per_person / (365 / 12)
ppp = weighted_quintiles(households, welfare="consumption_per_person_day", weight="household_weight",
                         ppp_rate=ILLUSTRATIVE_RATE)
print(f"\nCut-points in {ppp.currency} per person per day (rate {ppp.ppp_rate}):")
print(ppp.thresholds.round(2).to_string())
print(ppp.summary[["pct_households", "welfare_min", "welfare_max", "welfare_mean"]].round(2).to_string())
