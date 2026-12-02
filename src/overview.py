"""Data preparation helpers for the executive overview page."""

from src.reference import AGGREGATES

_EU_PARTNERS = set(AGGREGATES["Európai Unió"])
_NON_EU_PARTNERS = set(AGGREGATES["EU-n kívüli országok"])
_EU_ZONE_BY_PARTNER = {
    **{partner: "EU-n belüli" for partner in _EU_PARTNERS},
    **{partner: "EU-n kívüli" for partner in _NON_EU_PARTNERS},
}


def prepare_overview_data(df, periodizer):
    """Keep detailed rows and apply the current EU aggregates to each partner."""
    details = df.loc[df["product"] != "TOTAL"].copy()
    details["idoszak"] = details["month"].map(periodizer)
    details["eu_zone"] = details["partner"].map(_EU_ZONE_BY_PARTNER)
    if details["eu_zone"].isna().any():
        unknown = sorted(details.loc[details["eu_zone"].isna(), "partner"].unique())
        raise ValueError(f"Partner codes are missing from the EU aggregates: {', '.join(unknown)}")
    return details


def top_n_distribution(values, n=5, other_label="Egyéb", additional_other=0.0):
    """Return top positive categories and a remainder slice, including extra totals."""
    positive = values[values > 0].sort_values(ascending=False, kind="stable")
    top = positive.head(n)
    items = [(str(label), float(value)) for label, value in top.items()]
    remainder = float(positive.iloc[n:].sum()) + float(additional_other)
    if remainder > 0:
        items.append((other_label, remainder))
    return items
