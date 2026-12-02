import unittest

import pandas as pd

from src.analysis import exclude_special_partners, selectable_aggregate_names
from src.reference import (
    AGGREGATES,
    FETCH_PARTNER_CODES,
    SPECIAL_PARTNER_CODES,
)


class AnalysisInputTests(unittest.TestCase):
    def test_special_partners_are_excluded_without_mutating_source_data(self):
        source = pd.DataFrame(
            [
                ("DE", 100.0),
                ("QP", 25.0),
                ("QZ", 50.0),
            ],
            columns=["partner", "value_eur"],
        )

        result = exclude_special_partners(source)

        self.assertEqual(result["partner"].tolist(), ["DE"])
        self.assertEqual(result["value_eur"].sum(), 100.0)
        self.assertEqual(source["value_eur"].sum(), 175.0)

    def test_special_only_aggregate_is_not_selectable_but_fetch_codes_remain(self):
        names = selectable_aggregate_names()

        self.assertNotIn("Különleges partnerkódok", names)
        self.assertIn("Világ összesen", names)
        self.assertTrue(set(SPECIAL_PARTNER_CODES).issubset(FETCH_PARTNER_CODES))
        self.assertTrue(
            set(SPECIAL_PARTNER_CODES).issubset(
                AGGREGATES["Különleges partnerkódok"]
            )
        )


if __name__ == "__main__":
    unittest.main()
