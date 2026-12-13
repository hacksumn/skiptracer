import builtins
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import requests

from plugins.plate import VinGrabber


VIN = "1M8GDM9AXKP042788"


class VehicleLookupTests(unittest.TestCase):
    def run_lookup(self, action, expected_rows=None, failure=None, status=None):
        response = Mock()
        response.status_code = status
        response.json.return_value = expected_rows
        if status:
            response.raise_for_status.side_effect = requests.HTTPError(response=response)
        output = io.StringIO()
        with patch.object(builtins, "outdata", {}, create=True), patch(
            "plugins.plate.requests.get", return_value=response, side_effect=failure
        ) as get, redirect_stdout(output):
            action()
            return output.getvalue(), dict(builtins.outdata), get

    def test_vin_normalizes_input_and_handles_nullable_and_numeric_fields(self):
        output, records, get = self.run_lookup(
            lambda: VinGrabber().decode_vin(" " + VIN.lower() + " "),
            {"Results": [{"Make": "Example", "Model": None, "ModelYear": 1989}]},
        )
        self.assertIn("Example", output)
        self.assertEqual(records["plate_lookup"]["year"], "1989")
        self.assertEqual(records["plate_lookup"]["vin"], VIN)
        self.assertNotIn("model", records["plate_lookup"])
        get.assert_called_once_with(
            "https://vpic.nhtsa.dot.gov/api/vehicles/decodevinvalues/" + VIN + "?format=json",
            timeout=12,
        )

    def test_invalid_vin_does_not_query_provider(self):
        output, records, get = self.run_lookup(lambda: VinGrabber().decode_vin("invalid"))
        self.assertIn("Invalid VIN format", output)
        self.assertFalse(records)
        get.assert_not_called()

    def test_rate_limit_is_not_reported_as_no_results(self):
        output, records, _ = self.run_lookup(lambda: VinGrabber().decode_vin(VIN), status=429)
        self.assertIn("rate-limiting", output)
        self.assertFalse(records)

    def test_timeout_and_bad_payload_leave_no_results(self):
        for options, message in (
            ({"failure": requests.Timeout()}, "timed out"),
            ({"expected_rows": {"Results": ["bad row"]}}, "unexpected result"),
        ):
            with self.subTest(message=message):
                output, records, _ = self.run_lookup(
                    lambda: VinGrabber().decode_vin(VIN), **options
                )
                self.assertIn(message, output)
                self.assertFalse(records)

    def test_empty_results_are_reported_as_empty(self):
        output, records, _ = self.run_lookup(
            lambda: VinGrabber().decode_vin(VIN), {"Results": []}
        )
        self.assertIn("returned no data", output)
        self.assertFalse(records)

    def test_model_search_escapes_make_and_keeps_model_results(self):
        with patch("builtins.input", side_effect=["Test / Make", "2020"]):
            output, records, get = self.run_lookup(
                VinGrabber().search_models,
                {"Results": [{"Model_Name": "One", "Model_ID": 7}]},
            )
        self.assertIn("One", output)
        self.assertEqual(records["model_search"]["models"][0]["Model_ID"], 7)
        self.assertIn("/make/Test%20%2F%20Make/modelyear/2020", get.call_args.args[0])

    def test_model_search_rejects_invalid_year(self):
        with patch("builtins.input", side_effect=["Ford", "22"]):
            output, _, get = self.run_lookup(VinGrabber().search_models)
        self.assertIn("Invalid input", output)
        get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
