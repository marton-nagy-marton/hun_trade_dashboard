import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts import fetch_local


class FetchLocalTests(unittest.TestCase):
    def test_partial_smoke_data_does_not_start_full_fetch(self):
        partial = pd.DataFrame([
            {"month": "2025-01", "partner": "DE", "product": "TOTAL",
             "flow": flow, "value_eur": 1}
            for flow in (1, 2)
        ])
        with tempfile.TemporaryDirectory() as temp_dir:
            args = ["fetch_local.py", "--out", str(Path(temp_dir) / "output.parquet")]
            with patch.object(sys, "argv", args), \
                    patch.object(fetch_local, "run") as run, \
                    patch.object(pd, "read_parquet", return_value=partial):
                run.return_value.returncode = 0
                with self.assertRaisesRegex(SystemExit, "SIKERTELEN"):
                    fetch_local.main()
                run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
