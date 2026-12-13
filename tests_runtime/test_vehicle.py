"""Vehicle specification tests using synthetic NHTSA responses."""
import builtins
import contextlib
import io
import unittest
from unittest.mock import Mock, patch

import requests
from plugins.plate import VinGrabber, _decode_vin, _print_vehicle, vehicle_menu


class VehicleTests(unittest.TestCase):
    VIN = "1HGCM82633A004352"  # Public documentation example, never sent over network.

    def setUp(self):
        self.state = patch.object(builtins, "outdata", {}, create=True)
        self.state.start()
        self.addCleanup(self.state.stop)

    def response(self, payload=None, status=200):
        result = Mock(status_code=status)
        result.json.return_value = payload
        return result

    def test_nullable_numeric_fields(self):
        with contextlib.redirect_stdout(io.StringIO()):
            fields = _print_vehicle({"Make": "Example", "Model": None, "ModelYear": 2020,
                                     "Doors": 0, "ErrorCode": "0"})
        self.assertEqual(fields["make"], "Example")
        self.assertEqual(fields["year"], "2020")
        self.assertEqual(fields["doors"], "0")
        self.assertNotIn("model", fields)
        self.assertNotIn("error_code", fields)

    def test_direct_vin_normalizes_and_reports_specs(self):
        response = self.response({"Results": [{"Make": "Example", "Model": "Test", "ModelYear": 2020}]})
        with patch("plugins.plate.requests.get", return_value=response) as get:
            with contextlib.redirect_stdout(io.StringIO()):
                VinGrabber().decode_vin(" " + self.VIN.lower() + " ")
        self.assertIn(self.VIN, get.call_args.args[0])
        self.assertEqual(builtins.outdata["plate_lookup"]["make"], "Example")

    def test_invalid_vin_no_request(self):
        with patch("plugins.plate.requests.get") as get:
            with contextlib.redirect_stdout(io.StringIO()):
                VinGrabber().decode_vin("INVALID")
        get.assert_not_called()

    def test_http_failure(self):
        with patch("plugins.plate.requests.get", return_value=self.response(status=429)):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertIsNone(_decode_vin(self.VIN))
        self.assertIn("HTTP 429", output.getvalue())

    def test_timeout(self):
        with patch("plugins.plate.requests.get", side_effect=requests.exceptions.Timeout):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertIsNone(_decode_vin(self.VIN))
        self.assertIn("timed out", output.getvalue())

    def test_malformed_payload(self):
        for payload in ([], {"Results": {}}, {"Results": [None]}):
            with patch("plugins.plate.requests.get", return_value=self.response(payload)):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertIsNone(_decode_vin(self.VIN))

    def test_invalid_json(self):
        response = self.response()
        response.json.side_effect = ValueError("invalid JSON")
        with patch("plugins.plate.requests.get", return_value=response):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(_decode_vin(self.VIN))

    def test_empty_or_error_only_decode(self):
        for records in ([], [{"ErrorCode": "6", "ErrorText": "Unable to decode"}]):
            with patch("plugins.plate.requests.get", return_value=self.response({"Results": records})):
                with contextlib.redirect_stdout(io.StringIO()):
                    VinGrabber().decode_vin(self.VIN)
            self.assertNotIn("plate_lookup", builtins.outdata)

    def test_model_search(self):
        response = self.response({"Results": [{"Model_Name": "Test", "Model_ID": 42},
                                               {"Model_Name": None}]})
        with patch("builtins.input", side_effect=["Example / Make", "2020"]):
            with patch("plugins.plate.requests.get", return_value=response) as get:
                with contextlib.redirect_stdout(io.StringIO()):
                    VinGrabber().search_models()
        self.assertIn("Example%20%2F%20Make", get.call_args.args[0])
        self.assertEqual(len(builtins.outdata["model_search"]["models"]), 1)

    def test_model_search_unsupported_year(self):
        with patch("builtins.input", side_effect=["Ford", "1995"]):
            with patch("plugins.plate.requests.get") as get:
                with contextlib.redirect_stdout(io.StringIO()):
                    VinGrabber().search_models()
        get.assert_not_called()

    def test_vehicle_menu_no_recursion_after_invalid_input(self):
        with patch("plugins.plate.os.system"), patch("plugins.plate.Logo"):
            with patch("builtins.input", side_effect=["bad"] * 1100 + ["4"]):
                with contextlib.redirect_stdout(io.StringIO()):
                    vehicle_menu()

    def test_vehicle_menu_returns_at_eof(self):
        with patch("plugins.plate.os.system"), patch("plugins.plate.Logo"):
            with patch("builtins.input", side_effect=EOFError):
                with contextlib.redirect_stdout(io.StringIO()):
                    vehicle_menu()

    def test_vehicle_menu_dispatch(self):
        with patch("plugins.plate.os.system"), patch("plugins.plate.Logo"):
            with patch("plugins.plate.VinGrabber") as grabber:
                with patch("builtins.input", side_effect=["1", "", "3", "", "4"]):
                    with contextlib.redirect_stdout(io.StringIO()):
                        vehicle_menu()
        grabber.return_value.decode_vin.assert_called_once_with()
        grabber.return_value.search_models.assert_called_once_with()

    def test_state_prompt_can_cancel(self):
        with patch("builtins.input", return_value=""):
            with patch("plugins.plate.requests.get") as get:
                with contextlib.redirect_stdout(io.StringIO()):
                    VinGrabber().get_info("EXAMPLE")
        get.assert_not_called()

    def test_transport_failure_not_reported_as_empty_decode(self):
        with patch("plugins.plate.requests.get", return_value=self.response(status=503)):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                VinGrabber().decode_vin(self.VIN)
        self.assertIn("HTTP 503", output.getvalue())
        self.assertNotIn("returned no data", output.getvalue())


if __name__ == "__main__":
    unittest.main()
