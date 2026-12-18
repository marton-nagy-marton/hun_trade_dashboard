import unittest

import pandas as pd

from src.analysis import period_distribution, selectable_aggregate_names
from src.reference import AGGREGATES, CONTINENT_MEMBERS, SPECIAL_PARTNER_CODES


class ReconciliationTests(unittest.TestCase):
    def test_eu_plus_noneu_equals_world_including_specials(self):
        eu = set(AGGREGATES["Európai Unió"])
        noneu = set(AGGREGATES["EU-n kívüli országok"])
        world = set(AGGREGATES["Világ összesen"])
        self.assertFalse(eu & noneu)
        self.assertEqual(eu | noneu, world)
        self.assertIn("QY", eu)
        self.assertIn("QZ", noneu)
        self.assertIn("GB", noneu)
        self.assertIn("HR", eu)

    def test_continents_plus_residual_equals_world(self):
        continents = set().union(*CONTINENT_MEMBERS.values())
        residual = set(AGGREGATES["Egyéb és nem részletezett országok"])
        self.assertEqual(residual, set(SPECIAL_PARTNER_CODES))
        self.assertFalse(continents & residual)
        self.assertEqual(continents | residual,
                         set(AGGREGATES["Világ összesen"]))
        self.assertIn("Egyéb és nem részletezett országok",
                      selectable_aggregate_names())

    def test_country_ranking_excludes_specials_but_keeps_denominator(self):
        data = pd.DataFrame(
            [("2025", 2, "DE", "01", 60.0),
             ("2025", 2, "QY", "01", 30.0),
             ("2025", 2, "AT", "01", 10.0)],
            columns=["idoszak", "flow", "partner", "product", "value_eur"],
        )
        self.assertEqual(
            period_distribution(data, "2025", 2, "partner", 1),
            [("DE", 60.0, 60.0), ("Egyéb", 40.0, 40.0)],
        )


if __name__ == "__main__":
    unittest.main()
