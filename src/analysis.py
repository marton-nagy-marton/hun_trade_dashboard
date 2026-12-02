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
