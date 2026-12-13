"""Certificate Transparency lookup for authorized domain inventories."""
import builtins as bi
import re
from urllib.parse import urlsplit

import requests
from plugins.base import PageGrabber
from plugins.colors import BodyColors as bc


def normalize_domain(value):
    value = str(value).strip()
    parsed = urlsplit(value if "://" in value else "//" + value)
    if parsed.scheme not in ("", "http", "https") or parsed.username or parsed.password:
        raise ValueError("Enter a domain or HTTP(S) URL.")
    host = (parsed.hostname or "").rstrip(".").encode("idna").decode("ascii").lower()
    labels = host.split(".")
    if len(host) > 253 or len(labels) < 2 or not all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in labels
    ) or labels[-1].isdigit():
        raise ValueError("Enter a valid DNS domain.")
    return host


class SubDomainGrabber(PageGrabber):
    def get_info(self, domain):
        print("[" + bc.CPRP + "?" + bc.CEND + "] " + bc.CCYN + "crt.sh " + bc.CEND)
        try:
            domain = normalize_domain(domain)
        except (ValueError, UnicodeError) as exc:
            print("Invalid domain: {}".format(exc))
            return
        try:
            response = requests.get(
                "https://crt.sh/",
                params={"q": "%." + domain, "output": "json"},
                timeout=15,
            )
        except requests.exceptions.Timeout:
            print("crt.sh timed out; results are unavailable.")
            return
        except requests.exceptions.RequestException:
            print("crt.sh network request failed; results are unavailable.")
            return
        if response.status_code != 200:
            print("crt.sh returned HTTP {}; results are unavailable.".format(response.status_code))
            return
        try:
            records = response.json()
        except ValueError:
            print("crt.sh returned invalid JSON; results are unavailable.")
            return
        if not isinstance(records, list):
            print("crt.sh returned an unexpected response; results are unavailable.")
            return
        found = set()
        for record in records:
            if not isinstance(record, dict):
                continue
            value = record.get("name_value")
            if not isinstance(value, str):
                continue
            for name in value.splitlines():
                name = name.strip().lower().rstrip(".")
                if name.startswith("*."):
                    continue
                try:
                    if normalize_domain(name) != name:
                        continue
                except (ValueError, UnicodeError):
                    continue
                if name.endswith("." + domain):
                    found.add(name)
        found = sorted(found)
        for name in found:
            print("[" + bc.CGRN + "+" + bc.CEND + "] " + bc.CRED + "Subdomain: " + bc.CEND + name)
        self.info_dict["subdomains"] = found
        bi.outdata["crt"] = self.info_dict
        if not found:
            print("No matching concrete subdomains in the returned certificate records.")
        else:
            print()
        return
