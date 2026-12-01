# PBS Survey Analysis

[![PyPI](https://img.shields.io/pypi/v/pbs-survey-analysis)](https://pypi.org/project/pbs-survey-analysis/)
[![Python](https://img.shields.io/pypi/pyversions/pbs-survey-analysis)](https://pypi.org/project/pbs-survey-analysis/)
[![Tests](https://github.com/Khalid-Siddiqi/pbs-survey-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/Khalid-Siddiqi/pbs-survey-analysis/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24703079.svg)](https://doi.org/10.5281/zenodo.24703079)

Reusable Python tools for analysing household survey data published by the **Pakistan Bureau of Statistics (PBS)**, such as the Household Integrated Economic Survey (HIES) and the Pakistan Social and Living Standards Measurement Survey (PSLM).

> **Independent project.** This is a community-developed library. It is **not** an official PBS product and is not endorsed by or affiliated with the Pakistan Bureau of Statistics. PBS microdata are not included; obtain them from PBS under its terms of use.

## Why this library exists

Researchers working with PBS microdata repeat the same steps: applying survey weights, ranking households, building quintiles, and summarising the results. Small differences in these steps produce different numbers that are hard to compare. This library implements them once, transparently and with tests, so that results can be checked and reproduced.

## Who can use it

Economists, students, analysts and journalists working with Pakistani household survey data in Python. You need basic pandas knowledge. The library works on any household-level table, so the column names in your data can be anything.

## Installation

```bash
pip install pbs-survey-analysis
```

To work on the code itself, see [`CONTRIBUTING.md`](CONTRIBUTING.md).

Requirements: Python 3.10 or newer, NumPy and pandas.

## Basic usage

```python
import pandas as pd
from pbs_survey_analysis import weighted_quintiles

# one row per household: your own consumption measure and the survey weight
households = pd.read_csv("my_households.csv")

result = weighted_quintiles(
    households,
    welfare="consumption_per_person",   # the measure used to rank households
    weight="household_weight",           # the household survey weight
)

result.data        # your rows with a new `quintile` column (1 = poorest, 5 = richest)
result.thresholds  # the four cut-points on the welfare scale
result.summary     # weighted households and % of households in each quintile
```

To make each quintile hold 20% of **people** instead of 20% of households, pass the household size:

```python
result = weighted_quintiles(households, welfare="consumption_per_person", weight="household_weight",
                            basis="population", household_size="household_size")
```

### Values in PPP dollars

Pass your purchasing-power-parity conversion rate, in local currency per PPP dollar, to see all values in PPP dollars:

```python
result = weighted_quintiles(households, welfare="consumption_per_person", weight="household_weight",
                            ppp_rate=67.96)   # your rate: rupees per PPP dollar
result.currency    # "PPP $"
result.thresholds  # cut-points in PPP dollars
result.summary     # welfare_min / welfare_max / welfare_mean in PPP dollars
result.data        # adds a consumption_per_person_ppp column
```

- The library has **no built-in rate**. The rate, its reference year and any price adjustment (for example a PPP for a base year moved to survey prices with the CPI) are your choice, and you should report them.
- The quintiles themselves do not change, because dividing every value by the same rate keeps every household's rank.
- The time period does not change either: a monthly value becomes PPP dollars per month. For dollars per day, divide your welfare column by the number of days first, e.g. `df["cons_pp_day"] = df["cons_pp_month"] / (365 / 12)`.

A runnable example with synthetic data is in [`examples/basic_usage.py`](examples/basic_usage.py).

## Functionality in v0.1.0

`weighted_quintiles(df, welfare, weight, basis="households", household_size=None, dropna=False, output_column="quintile", ppp_rate=None)`

- Calculates weighted quintile cut-points (20/40/60/80%).
- Assigns every household to a quintile.
- Returns the weighted number and percentage of households in each quintile. It also returns people, when a household size is given, and the welfare minimum, maximum and weighted mean.
- Optionally reports all values in PPP dollars, using a conversion rate you supply.

## Methodology and assumptions

1. **The welfare measure is yours.** The function ranks households by the column you pass, for example monthly consumption per person. It does not construct consumption, divide by household size, adjust for adult equivalence or prices, or combine consumption with income. Those are separate analytical decisions, so you make them before calling the function and state them when you report results.
2. **Two bases, never mixed.**
   - `basis="households"` (default): the household weight is used, and each quintile holds about 20% of weighted households.
   - `basis="population"`: the weight is household weight × household size, and each quintile holds about 20% of weighted people. Some official reports use this convention, so check which one you are comparing with.

   The summary always reports the percentage of households. With a household size it also reports the percentage of people.
3. **Cut-points.** Households are sorted by welfare. Cut-point *k* is the smallest welfare value at which the cumulative share of weight reaches 20%, 40%, 60% or 80%. A household belongs to quintile *k* if its welfare is above cut-point *k−1* and at most cut-point *k*. The household that straddles a boundary therefore belongs to the lower quintile.
4. **Ties.** Households with the same welfare value are always in the same quintile, so results never depend on the order of the rows. When many households share a value at a cut-point, quintile shares can differ from 20%, and a quintile can even be empty. This is reported, not hidden.
5. **Validation.**
   - Missing welfare, a missing or zero weight, or a household size of zero or less raises an error. Pass `dropna=True` to exclude such rows; the number excluded is in `result.n_dropped`.
   - Negative weights and negative welfare always raise an error.
6. **Point estimates only.** No standard errors or confidence intervals are computed in v0.1.0.

7. **PPP dollars.** With `ppp_rate`, every value is divided by the rate you give. This changes only the unit of the reported values; quintiles, percentages and counts are unchanged.

**Not included, by design:** dollar-a-day thresholds or "social class" labels, such as "$3 a day". Those need explicitly chosen and justified lines, and may come in a later release.

## Limitations

- Quintiles only. Other quantile groups, poverty measures and inequality indices are not yet available.
- No survey-design variance estimation (strata, clusters).
- No readers for PBS file formats. You load and prepare the data yourself.
- Tested on synthetic data. On the HIES 2024-25 household data, the cut-points matched an independent calculation exactly. 3 of 30,123 households (those exactly at the boundaries) were assigned differently, because of the boundary rule in point 3.

## Contributing

Contributions of every size are welcome, from fixing a typo to adding a new analysis. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains how to set up the project, run the tests and open a pull request. Good places to start:

- [Report a bug or suggest a feature](https://github.com/Khalid-Siddiqi/pbs-survey-analysis/issues/new/choose)
- Issues labelled [`good first issue`](https://github.com/Khalid-Siddiqi/pbs-survey-analysis/labels/good%20first%20issue)

Tests run automatically on every pull request. Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Citation

If you use this library in research, please cite it:

> Siddiqui, K. K. (2026). *PBS Survey Analysis: tools for analysing Pakistan Bureau of Statistics household survey data* (Version 0.1.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24703079

The DOI above always points to the latest version; each release also has its own DOI on [Zenodo](https://doi.org/10.5281/zenodo.24703079). Full citation details are in [`CITATION.cff`](CITATION.cff), and GitHub's "Cite this repository" button uses that file.

## License

MIT, see [`LICENSE`](LICENSE).
