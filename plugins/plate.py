from __future__ import absolute_import, print_function
#
# Vehicle lookup — NHTSA free government API (no key required)
#
# Reality of plate-to-VIN:
#   vPIC does not resolve a plate to a VIN. This module accepts a VIN supplied
#   by the vehicle owner and does not verify any plate-to-VIN association.
#
# Public NHTSA vehicle specification endpoints:
#   NHTSA VIN Decoder  : full specs from any 17-char VIN
#   NHTSA Model Search : all models for a given make + year
#
import os
import re
from urllib.parse import quote
import requests
from plugins.colors import BodyColors as bc
from plugins.banner import Logo

try:
    import __builtin__ as bi
except ImportError:
    import builtins as bi

NHTSA_DECODE_URL = 'https://vpic.nhtsa.dot.gov/api/vehicles/decodevinvalues/{}?format=json'
NHTSA_MAKES_URL  = 'https://vpic.nhtsa.dot.gov/api/vehicles/getallmakes?format=json'
NHTSA_MODELS_URL = 'https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMakeYear/make/{}/modelyear/{}?format=json'

NHTSA_FIELDS = [
    ('Make',           'Make'),
    ('Model',          'Model'),
    ('Year',           'ModelYear'),
    ('Body Class',     'BodyClass'),
    ('Vehicle Type',   'VehicleType'),
    ('Drive Type',     'DriveType'),
    ('Fuel Type',      'FuelTypePrimary'),
    ('Engine (L)',     'DisplacementL'),
    ('Cylinders',      'EngineCylinders'),
    ('Horsepower',     'EngineHP'),
    ('Transmission',   'TransmissionStyle'),
    ('Doors',          'Doors'),
    ('Seat Rows',      'SeatRows'),
    ('Series',         'Series'),
    ('Trim',           'Trim'),
    ('Manufacturer',   'Manufacturer'),
    ('Plant Country',  'PlantCountry'),
    ('GVWR',           'GVWR'),
    ('Brake System',   'BrakeSystemType'),
    ('Steering',       'SteeringType'),
    ('Wheelbase (in)', 'WheelBaseShort'),
    ('ABS',            'ABS'),
    ('Airbags',        'AirBagLocFront'),
    ('Rear Auto Brake', 'RearAutomaticEmergencyBraking'),
    ('Error Code',     'ErrorCode'),
    ('Error Text',     'ErrorText'),
]

US_STATES = [
    'AL','AK','AZ','AR','CA','CO','CT','DE','FL','GA','HI','ID','IL','IN',
    'IA','KS','KY','LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV',
    'NH','NJ','NM','NY','NC','ND','OH','OK','OR','PA','RI','SC','SD','TN',
    'TX','UT','VT','VA','WA','WV','WI','WY','DC',
]

VIN_RE = re.compile(r'^[A-HJ-NPR-Z0-9]{17}$')


def _request_results(url, timeout=12):
    """Return a list on success, None on transport or response failure."""
    try:
        response = requests.get(url, timeout=timeout)
    except requests.exceptions.Timeout:
        print("NHTSA request timed out.")
        return None
    except requests.exceptions.RequestException:
        print("NHTSA network request failed.")
        return None
    if response.status_code != 200:
        print("NHTSA returned HTTP {}.".format(response.status_code))
        return None
    try:
        data = response.json()
    except ValueError:
        print("NHTSA returned invalid JSON.")
        return None
    if not isinstance(data, dict) or not isinstance(data.get("Results"), list):
        print("NHTSA returned an unexpected response.")
        return None
    if any(not isinstance(item, dict) for item in data["Results"]):
        print("NHTSA returned malformed result records.")
        return None
    return data["Results"]


def _decode_vin(vin):
    """Decode vehicle specifications using NHTSA vPIC."""
    results = _request_results(NHTSA_DECODE_URL.format(vin))
    if results is None:
        return None
    if not results:
        return {}
    vehicle = results[0]
    # A response containing only error fields is not a successful decode.
    if not any(vehicle.get(key) for key in ("Make", "Model", "ModelYear", "VehicleType")):
        print("NHTSA could not identify the vehicle: {}".format(
            vehicle.get("ErrorText") or "No vehicle specifications returned."
        ))
        return {}
    return vehicle


def _print_vehicle(vehicle, plate=None, state=None, vin=None):
    """Print decoded vehicle fields."""
    if plate:
        print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CRED+"Plate:  "+bc.CEND+plate)
    if state:
        print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CRED+"State:  "+bc.CEND+state)
    if vin:
        print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CRED+"VIN:    "+bc.CEND+vin)
    print()

    result = {}
    for label, key in NHTSA_FIELDS:
        raw = vehicle.get(key)
        val = str(raw).strip() if raw is not None else ''
        if not val or val in ('Not Applicable', 'Not Available'):
            continue
        # Skip error fields unless there's actually an error
        if key == 'ErrorCode' and val == '0':
            continue
        if key == 'ErrorText' and 'PASS' in val.upper():
            continue
        print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CRED +
              "{:<16}".format(label)+bc.CEND+val)
        result[label.lower().replace(' ', '_')] = val

    return result


class VinGrabber:

    def __init__(self):
        self.info_dict = {}

    # ── Direct VIN decode ──────────────────────────────────────────────────────

    def decode_vin(self, vin=None):
        """Decode a VIN directly — prompts for VIN if not supplied."""
        print("["+bc.CPRP+"?"+bc.CEND+"] "+bc.CCYN+"VIN Decoder (NHTSA)"+bc.CEND)

        if not vin:
            vin = input("  ["+bc.CRED+"!"+bc.CEND+"] "+bc.CYLW +
                        "Enter 17-character VIN: "+bc.CEND).strip().upper()

        vin = str(vin).strip().upper()
        if not VIN_RE.fullmatch(vin):
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW +
                  "Invalid VIN format. Must be 17 characters (A-H, J-N, P-Z, 0-9).\n"+bc.CEND)
            return

        print("  ["+bc.CBLU+"~"+bc.CEND+"] "+bc.CYLW+"Querying NHTSA API..."+bc.CEND)
        vehicle = _decode_vin(vin)

        if vehicle is None:
            return
        if not vehicle:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"NHTSA returned no data.\n"+bc.CEND)
            return

        result = _print_vehicle(vehicle, vin=vin)
        if not result:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"NHTSA could not decode this VIN.\n"+bc.CEND)
            return

        self.info_dict = {'vin': vin, **result}
        try:
            bi.outdata['plate_lookup'] = self.info_dict
        except AttributeError:
            pass
        print()

    # ── Plate + manual VIN fallback ───────────────────────────────────────────

    def get_info(self, plate):
        """Plate lookup: automated sources are all blocked, falls back to manual VIN."""
        print("["+bc.CPRP+"?"+bc.CEND+"] "+bc.CCYN+"License Plate Lookup"+bc.CEND)

        while True:
            state = input("  ["+bc.CRED+"!"+bc.CEND+"] "+bc.CYLW +
                          "State abbreviation [ex: FL, CA, TX; Enter to cancel]: "+bc.CEND).strip().upper()
            if not state:
                return
            if state in US_STATES:
                break
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"Invalid state."+bc.CEND)

        plate = str(plate).upper().strip()
        print()
        print("  ["+bc.CYLW+"!"+bc.CEND+"] "+bc.CRED+"Plate: "+bc.CEND+plate+" / "+state)
        print()
        print("  ["+bc.CBLU+"i"+bc.CEND+"] "+bc.CYLW +
              "NHTSA does not provide plate-to-VIN lookup."+bc.CEND)
        print("  ["+bc.CBLU+"i"+bc.CEND+"] "+bc.CYLW +
              "Any plate and VIN pairing entered here is user-supplied, not verified."+bc.CEND)
        print("  ["+bc.CBLU+"i"+bc.CEND+"] "+bc.CYLW +
              "If you have the VIN (found on dashboard, door jamb, or title), enter it below."+bc.CEND)
        print()

        vin = input("  ["+bc.CRED+"?"+bc.CEND+"] "+bc.CYLW +
                    "Enter VIN to decode (or press Enter to cancel): "+bc.CEND).strip().upper()

        if not vin:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"No VIN entered.\n"+bc.CEND)
            return

        if not VIN_RE.match(vin):
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW +
                  "Invalid VIN — must be exactly 17 characters.\n"+bc.CEND)
            return

        print("  ["+bc.CBLU+"~"+bc.CEND+"] "+bc.CYLW+"Decoding via NHTSA API..."+bc.CEND)
        vehicle = _decode_vin(vin)

        if vehicle is None:
            return
        if not vehicle:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"NHTSA returned no data.\n"+bc.CEND)
            return

        result = _print_vehicle(vehicle, plate=plate, state=state, vin=vin)
        self.info_dict = {'plate': plate, 'state': state, 'vin': vin, **result}
        try:
            bi.outdata['plate_lookup'] = self.info_dict
        except AttributeError:
            pass
        print()

    # ── Model search by make + year ───────────────────────────────────────────

    def search_models(self):
        """List all NHTSA-registered models for a given make and year."""
        print("["+bc.CPRP+"?"+bc.CEND+"] "+bc.CCYN+"Vehicle Model Search (NHTSA)"+bc.CEND)

        make = input("  ["+bc.CRED+"!"+bc.CEND+"] "+bc.CYLW +
                     "Enter vehicle make (e.g. Ford, Toyota, BMW): "+bc.CEND).strip()
        year = input("  ["+bc.CRED+"!"+bc.CEND+"] "+bc.CYLW +
                     "Enter model year (e.g. 2021): "+bc.CEND).strip()

        if not make or not re.fullmatch(r'[0-9]{4}', year) or int(year) <= 1995:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW+"Invalid input. NHTSA model-year search requires a make and a year after 1995.\n"+bc.CEND)
            return

        print("  ["+bc.CBLU+"~"+bc.CEND+"] "+bc.CYLW +
              "Querying NHTSA for {} {}...".format(year, make)+bc.CEND)

        models = _request_results(
            NHTSA_MODELS_URL.format(quote(make, safe=""), year), timeout=10
        )
        if models is None:
            return
        models = [m for m in models if isinstance(m.get("Model_Name"), str)
                  and m["Model_Name"].strip()]
 
        if not models:
            print("  ["+bc.CRED+"X"+bc.CEND+"] "+bc.CYLW +
                  "No models found for {} {}.\n".format(year, make)+bc.CEND)
            return

        print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CRED +
              "Found {} model(s) for {} {}:\n".format(len(models), year, make.upper())+bc.CEND)
        for m in models:
            name = m['Model_Name'].strip()
            mid  = m.get('Model_ID', '')
            print("  ["+bc.CGRN+"+"+bc.CEND+"] "+bc.CYLW+name+bc.CEND +
                  (bc.CBLU+" (ID: {})".format(mid)+bc.CEND if mid else ''))

        try:
            bi.outdata['model_search'] = {'make': make, 'year': year, 'models': models}
        except AttributeError:
            pass
        print()


def vehicle_menu():
    """Iterative vehicle submenu. Retains all four existing options."""
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        Logo().banner()
        print("Vehicle / VIN lookup")
        print("  [1] Decode VIN - NHTSA vehicle specifications")
        print("  [2] Plate + VIN - enter both manually (not a verified pairing)")
        print("  [3] Model Search - models by make and year")
        print("  [4] Back")
        print("NHTSA does not resolve license plates to VINs.")
        try:
            choice = input("Select: ").strip()
            if choice == "4":
                return
            if choice not in {"1", "2", "3"}:
                print("Invalid selection.")
                continue
            bi.lookup = "plate"
            grabber = VinGrabber()
            if choice == "1":
                grabber.decode_vin()
            elif choice == "2":
                plate = input("Enter plate number (or Enter to cancel): ").strip()
                if plate:
                    grabber.get_info(plate)
            else:
                grabber.search_models()
            input("Press ENTER to continue")
        except EOFError:
            return
