"""Weighted consumption quintiles for household survey data.

The main function is :func:`weighted_quintiles`. It ranks households by a welfare
measure that the caller supplies (for example consumption per person) and splits
them into five groups using the survey weights.

Two bases are supported and are never mixed in one result:

* ``basis="households"`` (default): each quintile holds about 20% of the
  weighted households. The weight is the household weight.
* ``basis="population"``: each quintile holds about 20% of the weighted people.
  The weight is household weight x household size, so a household-size column
  is required.

Households with the same welfare value are always placed in the same quintile,
so the result never depends on the order of the rows.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

BASES = ("households", "population")
_CUTS = (0.2, 0.4, 0.6, 0.8)


@dataclass
class QuintileResult:
    """The output of :func:`weighted_quintiles`.

    Attributes:
        data: A copy of the input rows that were used, with a quintile column added
            (1 = poorest, 5 = richest).
        thresholds: The four cut-points on the welfare scale. A household is in
            quintile k if its welfare is above cut-point k-1 and at most cut-point k.
        summary: One row per quintile with weighted households (and people, when a
            household-size column was given), their percentages, and the welfare
            range and weighted mean.
        basis: "households" or "population".
        n_dropped: Rows excluded because ``dropna=True`` and a value was missing or
            a weight was zero.
    """

    data: pd.DataFrame
    thresholds: pd.Series
    summary: pd.DataFrame
    basis: str
    n_dropped: int = 0


def _check_columns(df: pd.DataFrame, columns: dict[str, str | None]) -> None:
    """Raise a clear error if a named column is absent or not numeric."""
    for role, name in columns.items():
        if name is None:
            continue
        if name not in df.columns:
            raise KeyError(f"{role} column {name!r} is not in the data. Available columns: {list(df.columns)}")
        if not pd.api.types.is_numeric_dtype(df[name]):
            raise TypeError(f"{role} column {name!r} must be numeric, but its type is {df[name].dtype}.")


def _weighted_thresholds(values: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Weighted 20/40/60/80% cut-points.

    Each cut-point is the smallest welfare value at which the cumulative share of
    weight reaches the target. Weights of tied values are added together first, so
    tied households can never be split across a cut-point.
    """
    order = np.argsort(values, kind="stable")
    v, w = values[order], weights[order]
    unique_values, start = np.unique(v, return_index=True)
    weight_per_value = np.add.reduceat(w, start)               # total weight of each distinct value
    cum_share = np.cumsum(weight_per_value) / weight_per_value.sum()
    # small tolerance so that a share of exactly 0.2 computed as 0.19999999 still counts
    idx = np.searchsorted(cum_share, np.array(_CUTS) - 1e-12, side="left")
    return unique_values[idx]


def weighted_quintiles(
    df: pd.DataFrame,
    welfare: str,
    weight: str,
    basis: str = "households",
    household_size: str | None = None,
    dropna: bool = False,
    output_column: str = "quintile",
) -> QuintileResult:
    """Classify households into weighted consumption quintiles.

    Args:
        df: One row per household.
        welfare: Column used to rank households, for example consumption per person.
            It must be non-negative. The function uses it as given; it does not
            divide by household size or combine it with income.
        weight: Household survey weight column. Weights must be positive.
        basis: "households" (each quintile ~20% of households) or "population"
            (each quintile ~20% of people; requires ``household_size``).
        household_size: Number of members per household. Required when
            ``basis="population"``; optional otherwise (it adds people counts to the
            summary).
        dropna: If False (default), missing values or zero weights raise an error.
            If True, those rows are excluded and counted in ``n_dropped``.
            Negative weights and negative welfare always raise an error.
        output_column: Name of the quintile column added to the data.

    Returns:
        A :class:`QuintileResult`.

    Example:
        >>> result = weighted_quintiles(households, welfare="cons_per_person", weight="hh_weight")
        >>> result.summary
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, not {type(df).__name__}.")
    if basis not in BASES:
        raise ValueError(f"basis must be one of {BASES}, not {basis!r}.")
    if basis == "population" and household_size is None:
        raise ValueError("basis='population' needs a household_size column (people = weight x household size).")
    _check_columns(df, {"welfare": welfare, "weight": weight, "household_size": household_size})
    if output_column in df.columns:
        raise ValueError(f"The data already has a column named {output_column!r}; choose another output_column.")

    used = [c for c in (welfare, weight, household_size) if c is not None]
    data = df.copy()

    # values that are always errors, even with dropna=True
    if (data[weight] < 0).any():
        raise ValueError(f"{int((data[weight] < 0).sum())} rows have a negative weight in {weight!r}.")
    if (data[welfare] < 0).any():
        raise ValueError(f"{int((data[welfare] < 0).sum())} rows have negative welfare in {welfare!r}.")

    # values that can be excluded on request
    bad = data[used].isna().any(axis=1) | (data[weight] == 0)
    if household_size is not None:
        bad |= data[household_size] <= 0
    if bad.any() and not dropna:
        raise ValueError(
            f"{int(bad.sum())} rows have a missing value, a zero weight or a household size of zero or less "
            f"in {used}. Clean the data, or pass dropna=True to exclude these rows."
        )
    n_dropped = int(bad.sum())
    data = data[~bad]
    if data.empty:
        raise ValueError("No valid rows are left to classify.")

    hh_w = data[weight].to_numpy(float)
    rank_w = hh_w * data[household_size].to_numpy(float) if basis == "population" else hh_w
    values = data[welfare].to_numpy(float)

    thresholds = _weighted_thresholds(values, rank_w)
    # side="left": a value equal to a cut-point belongs to the lower quintile
    data[output_column] = np.searchsorted(thresholds, values, side="left") + 1

    summary = _summarise(data, output_column, welfare, hh_w, rank_w, household_size)
    return QuintileResult(
        data=data,
        thresholds=pd.Series(thresholds, index=["Q1/Q2", "Q2/Q3", "Q3/Q4", "Q4/Q5"], name=f"{welfare} cut-point"),
        summary=summary,
        basis=basis,
        n_dropped=n_dropped,
    )


def _summarise(data: pd.DataFrame, q: str, welfare: str, hh_w: np.ndarray, rank_w: np.ndarray,
               household_size: str | None) -> pd.DataFrame:
    """Weighted households (and people) and welfare range for each quintile 1-5.

    welfare_mean is weighted with the same weight used for ranking: the household
    weight for basis="households", household weight x size for basis="population".
    """
    x = data[welfare].to_numpy(float)
    frame = pd.DataFrame({"quintile": data[q].to_numpy(), "households": hh_w, "welfare": x,
                          "rank_w": rank_w, "rank_wx": rank_w * x})
    if household_size is not None:
        frame["people"] = hh_w * data[household_size].to_numpy(float)
    g = frame.groupby("quintile")
    out = pd.DataFrame(index=pd.Index(range(1, 6), name="quintile"))
    out["households"] = g.households.sum()
    out["pct_households"] = out.households / frame.households.sum() * 100
    if household_size is not None:
        out["people"] = g.people.sum()
        out["pct_people"] = out.people / frame.people.sum() * 100
    out["welfare_min"] = g.welfare.min()
    out["welfare_max"] = g.welfare.max()
    out["welfare_mean"] = g.rank_wx.sum() / g.rank_w.sum()
    # a quintile can be empty when many households share one value: show it with zero households
    return out.fillna({"households": 0.0, "pct_households": 0.0, "people": 0.0, "pct_people": 0.0})
