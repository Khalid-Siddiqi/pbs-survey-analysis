"""Tests for weighted_quintiles, using small synthetic data only (no PBS microdata)."""
import numpy as np
import pandas as pd
import pytest

from pbs_survey_analysis import weighted_quintiles


def households(n: int = 10, seed: int = 0) -> pd.DataFrame:
    """n households with distinct consumption, equal weights and sizes 1..4."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        "cons_pp": np.arange(1, n + 1) * 1000.0,
        "w": np.ones(n),
        "size": rng.integers(1, 5, n),
    })


# --------------------------------------------------------------------------------------- valid data
def test_equal_weights_give_two_households_per_quintile():
    res = weighted_quintiles(households(10), welfare="cons_pp", weight="w")
    assert res.data.quintile.tolist() == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    assert res.summary.pct_households.tolist() == pytest.approx([20.0] * 5)
    assert res.thresholds.tolist() == [2000, 4000, 6000, 8000]
    assert res.basis == "households" and res.n_dropped == 0


def test_percentages_sum_to_100():
    df = pd.DataFrame({"x": np.random.default_rng(1).lognormal(9, 0.6, 500),
                       "w": np.random.default_rng(2).uniform(50, 500, 500)})
    res = weighted_quintiles(df, welfare="x", weight="w")
    assert res.summary.pct_households.sum() == pytest.approx(100.0)
    # with many distinct values every quintile is close to 20% of the weight
    assert res.summary.pct_households.between(18, 22).all()


def test_weights_move_the_cut_points():
    # weights 1,1,2,1: cumulative shares 0.2, 0.4, 0.8, 1.0
    df = pd.DataFrame({"x": [10.0, 20, 30, 40], "w": [1.0, 1, 2, 1]})
    res = weighted_quintiles(df, welfare="x", weight="w")
    assert res.thresholds.tolist() == [10, 20, 30, 30]
    assert res.data.quintile.tolist() == [1, 2, 3, 5]
    # the heavy household (40% of weight) cannot be split, so quintile 4 is empty
    assert res.summary.pct_households.tolist() == pytest.approx([20, 20, 40, 0, 20])


def test_input_is_not_modified():
    df = households(10)
    before = df.copy()
    weighted_quintiles(df, welfare="cons_pp", weight="w")
    pd.testing.assert_frame_equal(df, before)


# --------------------------------------------------------------------------------------- ties
def test_duplicate_values_share_a_quintile_and_row_order_does_not_matter():
    df = pd.DataFrame({"x": [1.0, 2, 2, 2, 3, 4, 5, 6, 7, 8], "w": np.ones(10)})
    res = weighted_quintiles(df, welfare="x", weight="w")
    assert res.data.loc[res.data.x == 2, "quintile"].nunique() == 1
    shuffled = weighted_quintiles(df.sample(frac=1, random_state=3), welfare="x", weight="w")
    assert shuffled.data.sort_index().quintile.tolist() == res.data.sort_index().quintile.tolist()


# --------------------------------------------------------------------------------------- population basis
def test_population_basis_balances_people_not_households():
    # poorer households are larger, as in real surveys. 50 people in 10 households.
    # Cumulative share of people: 0.24, 0.36, 0.48, 0.56, 0.64, 0.72, 0.80, 0.88, 0.94, 1.00
    df = pd.DataFrame({"x": np.arange(1, 11) * 1.0, "w": np.ones(10), "size": [12, 6, 6, 4, 4, 4, 4, 4, 3, 3]})
    hh = weighted_quintiles(df, welfare="x", weight="w", household_size="size")
    pop = weighted_quintiles(df, welfare="x", weight="w", basis="population", household_size="size")
    assert hh.summary.pct_households.tolist() == pytest.approx([20] * 5)
    assert pop.basis == "population"
    assert pop.data.quintile.tolist() == [1, 2, 2, 3, 3, 4, 4, 5, 5, 5]
    # the large poorest household alone is 24% of people, so the poorest people-quintile is only 10% of households
    assert pop.summary.pct_households.tolist() == pytest.approx([10, 20, 20, 20, 30])
    assert pop.summary.pct_people.tolist() == pytest.approx([24, 24, 16, 16, 20])
    assert pop.summary.pct_people.sum() == pytest.approx(100.0)


def test_population_basis_requires_household_size():
    with pytest.raises(ValueError, match="household_size"):
        weighted_quintiles(households(), welfare="cons_pp", weight="w", basis="population")


# --------------------------------------------------------------------------------------- PPP dollars
def test_ppp_rate_converts_values_but_not_quintiles():
    df = households(10)
    local = weighted_quintiles(df, welfare="cons_pp", weight="w")
    ppp = weighted_quintiles(df, welfare="cons_pp", weight="w", ppp_rate=50.0)
    assert ppp.data.quintile.tolist() == local.data.quintile.tolist()
    assert ppp.thresholds.tolist() == pytest.approx([40, 80, 120, 160])          # 2000/50, 4000/50, ...
    assert ppp.summary.welfare_mean.tolist() == pytest.approx((local.summary.welfare_mean / 50).tolist())
    assert ppp.data.cons_pp_ppp.tolist() == pytest.approx((df.cons_pp / 50).tolist())
    assert ppp.summary.pct_households.tolist() == local.summary.pct_households.tolist()
    assert (ppp.currency, ppp.ppp_rate) == ("PPP $", 50.0)
    assert (local.currency, local.ppp_rate) == ("local currency", None)


@pytest.mark.parametrize("bad_rate", [0, -67.96, float("nan"), float("inf"), "67.96", True])
def test_invalid_ppp_rate_raises(bad_rate):
    with pytest.raises(ValueError, match="ppp_rate must be a positive number"):
        weighted_quintiles(households(), welfare="cons_pp", weight="w", ppp_rate=bad_rate)


# --------------------------------------------------------------------------------------- missing and invalid values
def test_missing_consumption_raises_unless_dropna():
    df = households(10)
    df.loc[3, "cons_pp"] = np.nan
    with pytest.raises(ValueError, match="1 rows have a missing value"):
        weighted_quintiles(df, welfare="cons_pp", weight="w")
    res = weighted_quintiles(df, welfare="cons_pp", weight="w", dropna=True)
    assert res.n_dropped == 1 and len(res.data) == 9


def test_missing_weight_raises_unless_dropna():
    df = households(10)
    df.loc[0, "w"] = np.nan
    with pytest.raises(ValueError, match="missing value"):
        weighted_quintiles(df, welfare="cons_pp", weight="w")
    assert weighted_quintiles(df, welfare="cons_pp", weight="w", dropna=True).n_dropped == 1


def test_zero_weight_raises_unless_dropna():
    df = households(10)
    df.loc[5, "w"] = 0
    with pytest.raises(ValueError, match="zero weight"):
        weighted_quintiles(df, welfare="cons_pp", weight="w")
    assert weighted_quintiles(df, welfare="cons_pp", weight="w", dropna=True).n_dropped == 1


def test_negative_weight_always_raises():
    df = households(10)
    df.loc[2, "w"] = -1
    with pytest.raises(ValueError, match="negative weight"):
        weighted_quintiles(df, welfare="cons_pp", weight="w", dropna=True)


def test_negative_consumption_always_raises():
    df = households(10)
    df.loc[2, "cons_pp"] = -5
    with pytest.raises(ValueError, match="negative welfare"):
        weighted_quintiles(df, welfare="cons_pp", weight="w", dropna=True)


# --------------------------------------------------------------------------------------- invalid inputs
def test_unknown_column_raises():
    with pytest.raises(KeyError, match="not in the data"):
        weighted_quintiles(households(), welfare="spending", weight="w")


def test_non_numeric_column_raises():
    df = households()
    df["w"] = "one"
    with pytest.raises(TypeError, match="must be numeric"):
        weighted_quintiles(df, welfare="cons_pp", weight="w")


def test_invalid_basis_raises():
    with pytest.raises(ValueError, match="basis must be one of"):
        weighted_quintiles(households(), welfare="cons_pp", weight="w", basis="people")


def test_existing_output_column_raises():
    df = households()
    df["quintile"] = 0
    with pytest.raises(ValueError, match="already has a column"):
        weighted_quintiles(df, welfare="cons_pp", weight="w")


def test_version_matches_package_metadata():
    # pyproject.toml and __init__.py must carry the same version, or a release would be mislabelled
    from importlib.metadata import version

    import pbs_survey_analysis
    assert pbs_survey_analysis.__version__ == version("pbs-survey-analysis")


def test_not_a_dataframe_raises():
    with pytest.raises(TypeError, match="DataFrame"):
        weighted_quintiles([1, 2, 3], welfare="x", weight="w")
