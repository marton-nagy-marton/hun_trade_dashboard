"""Helpers for preparing dashboard analysis inputs."""

import pandas as pd

from src.reference import AGGREGATES, SPECIAL_PARTNER_CODES

_SPECIAL_PARTNER_CODE_SET = set(SPECIAL_PARTNER_CODES)


def exclude_special_partners(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy that excludes special partner codes from dashboard analysis."""
    return df.loc[~df["partner"].isin(_SPECIAL_PARTNER_CODE_SET)].copy()


def selectable_aggregate_names() -> list[str]:
    """Return aggregates that include at least one regular partner code."""
    return [
        name
        for name, partner_codes in AGGREGATES.items()
        if not set(partner_codes).issubset(_SPECIAL_PARTNER_CODE_SET)
    ]


def same_months_previous_year(months):
    """Return the matching calendar months from one year earlier."""
    return [
        f"{int(month[:4]) - 1:04d}-{month[5:7]}"
        for month in months
    ]


def previous_year_flow_totals(
    df: pd.DataFrame,
    months,
    row_mask: pd.Series | None = None,
) -> dict[int, float]:
    """Sum flows for the matching months one year earlier, regardless of UI range."""
    previous_months = same_months_previous_year(months)
    selected = df["month"].isin(previous_months)
    if row_mask is not None:
        selected &= row_mask
    totals = (
        df.loc[selected, ["flow", "value_eur"]]
        .groupby("flow")["value_eur"]
        .sum()
    )
    return {flow: float(totals.get(flow, 0.0)) for flow in (1, 2)}


def period_group_totals(df, period, flow, group_column):
    """Sum detailed records by group for one selected time period and flow."""
    selected = df.loc[
        (df["idoszak"] == period)
        & (df["flow"] == flow)
        & (df["product"] != "TOTAL")
    ]
    return selected.groupby(group_column)["value_eur"].sum().sort_values(
        ascending=False,
        kind="stable",
    )


def period_distribution(df, period, flow, group_column, limit):
    """Return top groups and an optional remainder with shares of the period total."""
    totals = period_group_totals(df, period, flow, group_column)
    positive = totals[totals > 0]
    denominator = float(positive.sum())
    top = positive.head(limit)
    items = [(str(label), float(value)) for label, value in top.items()]
    remainder = float(positive.iloc[limit:].sum())
    if remainder > 0:
        items.append(("Egyéb", remainder))
    return [
        (label, value, value / denominator * 100 if denominator else 0.0)
        for label, value in items
    ]


def rank_color_map(groups, palette, other_label="Egyéb", other_color="#9E9E9E"):
    """Assign the same palette sequence by displayed rank and keep the remainder grey."""
    colors = {}
    rank = 0
    for group in groups:
        if group == other_label:
            colors[group] = other_color
        else:
            colors[group] = palette[rank % len(palette)]
            rank += 1
    return colors
