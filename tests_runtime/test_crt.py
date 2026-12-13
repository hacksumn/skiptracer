"""Mocked certificate lookup tests; never sends a network request."""
import builtins
import contextlib
import io
import unittest
from unittest.mock import Mock, patch

import requests
from plugins.crt import SubDomainGrabber, normalize_domain


class CertificateLookupTests(unittest.TestCase):
    def setUp(self):
        self.plugin = SubDomainGrabber.__new__(SubDomainGrabber)
        self.plugin.info_dict = {}
        self.state = patch.object(builtins, "outdata", {}, create=True)
        self.state.start()
        self.addCleanup(self.state.stop)

    def invoke(self, domain="example.com", status=200, payload=None, error=None):
        response = Mock(status_code=status)
        response.json.return_value = payload
        with patch("plugins.crt.requests.get", return_value=response, side_effect=error) as get:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.plugin.get_info(domain)
            return get, output.getvalue()

    def test_normalize(self):
        self.assertEqual(normalize_domain("https://EXAMPLE.com:443/path?q=x"), "example.com")
        self.assertEqual(normalize_domain("example.com."), "example.com")
        for value in ["127.0.0.1", "*.example.com", "bad host", "https://user@example.com"]:
            with self.assertRaises(ValueError):
                normalize_domain(value)

    def test_scope_and_duplicate_records(self):
        get, _ = self.invoke(payload=[
            {"name_value": "WWW.example.com\nwww.example.com\n*.example.com\nother.test"},
            {"name_value": "api.example.com\nnotexample.com\na.example.com.evil.test"},
            {"name_value": None}, "malformed",
        ])
        get.assert_called_once_with("https://crt.sh/", params={"q": "%.example.com", "output": "json"}, timeout=15)
        self.assertEqual(builtins.outdata["crt"]["subdomains"], ["api.example.com", "www.example.com"])

    def test_http_error_not_empty_result(self):
        _, output = self.invoke(status=429)
        self.assertIn("HTTP 429", output)
        self.assertNotIn("crt", builtins.outdata)

    def test_timeout(self):
        _, output = self.invoke(error=requests.exceptions.Timeout())
        self.assertIn("timed out", output)
        self.assertNotIn("crt", builtins.outdata)

    def test_unexpected_schema(self):
        _, output = self.invoke(payload={"error": "unavailable"})
        self.assertIn("unexpected response", output)
        self.assertNotIn("crt", builtins.outdata)

    def test_empty_success(self):
        _, output = self.invoke(payload=[])
        self.assertIn("No matching", output)
        self.assertEqual(builtins.outdata["crt"]["subdomains"], [])

    def test_invalid_json(self):
        response = Mock(status_code=200)
        response.json.side_effect = ValueError("invalid")
        with patch("plugins.crt.requests.get", return_value=response):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.plugin.get_info("example.com")
        self.assertIn("invalid JSON", output.getvalue())
        self.assertNotIn("crt", builtins.outdata)


if __name__ == "__main__":
    unittest.main()
