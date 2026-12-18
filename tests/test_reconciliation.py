import unittest

import pandas as pd

from src.analysis import apply_dashboard_universe, period_distribution, selectable_aggregate_names
from src.reference import (
    AGGREGATES, CONTINENT_MEMBERS, KSH_CHAPTER_CODES, PARTNER_CODES,
    PRODUCT_CODES, SPECIAL_PARTNER_CODES,
)


class ReconciliationTests(unittest.TestCase):
    def test_eu_plus_noneu_equals_regular_partner_world(self):
        eu = set(AGGREGATES["Európai Unió"])
        noneu = set(AGGREGATES["EU-n kívüli országok"])
        world = set(AGGREGATES["Világ összesen"])
        self.assertFalse(eu & noneu)
        self.assertEqual(eu | noneu, world)
        self.assertEqual(world, set(PARTNER_CODES))
        self.assertFalse(world & set(SPECIAL_PARTNER_CODES))
        self.assertIn("GB", noneu)
        self.assertIn("HR", eu)

    def test_continents_equal_regular_partner_world_no_residual(self):
        continents = set().union(*CONTINENT_MEMBERS.values())
        self.assertEqual(continents, set(AGGREGATES["Világ összesen"]))
        self.assertNotIn("Egyéb és nem részletezett országok", AGGREGATES)
        self.assertNotIn("Különleges partnerkódok", selectable_aggregate_names())

    def test_ksh_chapter_set_excludes_00_includes_99(self):
        self.assertEqual(len(KSH_CHAPTER_CODES), 97)
        self.assertIn("99", KSH_CHAPTER_CODES)
        self.assertNotIn("00", KSH_CHAPTER_CODES)
        self.assertEqual(PRODUCT_CODES, ["TOTAL"] + KSH_CHAPTER_CODES)

    def test_dashboard_universe_drops_specials_and_00(self):
        data = pd.DataFrame(
            [("DE", "01", 60.0), ("QY", "01", 30.0), ("DE", "00", 5.0),
             ("DE", "TOTAL", 65.0), ("AT", "99", 10.0)],
            columns=["partner", "product", "value_eur"],
        )
        result = apply_dashboard_universe(data)
        self.assertEqual(result["value_eur"].sum(), 135.0)
        self.assertNotIn("QY", result["partner"].tolist())
        self.assertNotIn("00", result["product"].tolist())

    def test_country_ranking_denominator_excludes_specials_and_00(self):
        data = pd.DataFrame(
            [("2025", 2, "DE", "01", 60.0),
             ("2025", 2, "QY", "01", 30.0),
             ("2025", 2, "DE", "00", 5.0),
             ("2025", 2, "AT", "01", 10.0)],
            columns=["idoszak", "flow", "partner", "product", "value_eur"],
        )
        self.assertEqual(
            period_distribution(data, "2025", 2, "partner", 1),
            [("DE", 60.0, 60.0 / 70.0 * 100), ("Egyéb", 10.0, 10.0 / 70.0 * 100)],
        )


if __name__ == "__main__":
    unittest.main()
