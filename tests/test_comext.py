import unittest
from unittest.mock import Mock, patch

import requests

from src.comext import fetch_comext, jsonstat_to_rows


class ComextTests(unittest.TestCase):
    def test_jsonstat_parses_top_level_dimensions_and_sparse_values(self):
        payload = {
            "id": ["partner", "time"],
            "dimension": {
                "partner": {"category": {"index": {"AT": 1, "DE": 0}}},
                "time": {"category": {"index": {"2025-01": 0, "2025-02": 1}}},
            },
            "value": {"0": 42, "3": 10},
        }
        self.assertEqual(jsonstat_to_rows(payload), [
            {"partner": "DE", "time": "2025-01", "value": 42},
            {"partner": "AT", "time": "2025-02", "value": 10},
        ])

    @patch("src.comext.time.sleep")
    def test_parser_error_is_not_retried(self, sleep):
        session = Mock()
        session.get.return_value.json.return_value = {"dimension": {}}
        with self.assertRaises(KeyError):
            fetch_comext(session=session)
        self.assertEqual(session.get.call_count, 1)
        sleep.assert_not_called()

    @patch("src.comext.time.sleep")
    def test_transient_errors_retry_without_sleep_after_last_attempt(self, sleep):
        session = Mock()
        session.get.side_effect = requests.Timeout("timed out")
        with self.assertRaisesRegex(RuntimeError, "timed out"):
            fetch_comext(session=session, max_retries=2)
        self.assertEqual(session.get.call_count, 2)
        sleep.assert_called_once_with(2)

    @patch("src.comext.time.sleep")
    def test_async_warning_exhaustion_reports_error(self, sleep):
        session = Mock()
        session.get.return_value.json.return_value = {"warning": {"status": 413}}
        with self.assertRaisesRegex(RuntimeError, "413"):
            fetch_comext(session=session, max_retries=2)
        sleep.assert_called_once_with(20)

    @patch("src.comext.time.sleep")
    def test_client_error_is_not_retried(self, sleep):
        session = Mock()
        response = requests.Response()
        response.status_code = 400
        session.get.return_value.raise_for_status.side_effect = requests.HTTPError(
            "bad request", response=response
        )
        with self.assertRaises(requests.HTTPError):
            fetch_comext(session=session)
        self.assertEqual(session.get.call_count, 1)
        sleep.assert_not_called()

    @patch("src.comext.time.sleep")
    def test_server_error_retries_and_returns_data(self, sleep):
        response = requests.Response()
        response.status_code = 503
        failed = Mock()
        failed.raise_for_status.side_effect = requests.HTTPError(
            "unavailable", response=response
        )
        successful = Mock()
        successful.json.return_value = {
            "id": ["time"],
            "dimension": {"time": {"category": {"index": {"2025-01": 0}}}},
            "value": {"0": 42},
        }
        session = Mock()
        session.get.side_effect = [failed, successful]
        self.assertEqual(fetch_comext(session=session), [
            {"time": "2025-01", "value": 42}
        ])
        sleep.assert_called_once_with(2)


if __name__ == "__main__":
    unittest.main()
