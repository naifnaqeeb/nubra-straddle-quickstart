"""NIFTY ATM straddle from Nubra's REST API v3 option chain.

Companion code for my Nubra API Product Intern assessment (Part 1 quick-start).

Usage:
    # Live request (needs your own Nubra session token and device ID):
    export NUBRA_SESSION_TOKEN=...   # from the REST v3 login flow
    export NUBRA_DEVICE_ID=...       # the x-device-id you used to log in
    python straddle.py --expiry YYYYMMDD

    # Offline, from a saved option chain response:
    python straddle.py --from-file tests/fixtures/sample_option_chain.json

Caveats (same as the quick-start):
  * Units: in the response I examined, prices and strikes were integers 100x the
    display value. This is inferred, not documented for the option chain endpoint.
  * Expiry: Nubra's docs don't document how to find the nearest expiry or what the
    API returns if expiry is omitted, so this script requires an explicit expiry.
  * client_id: Nubra's REST v3 overview lists an API key (client_id) as required,
    but no example shows how to send it. Confirm with Nubra before relying on this.
"""
import argparse
import json
import os
import sys

UAT_BASE_URL = "https://uatapi.nubra.io"     # production: https://api.nubra.io
SCALE = 100                                  # inferred: raw values are 100x display values


def fetch_option_chain(base_url, session_token, device_id, expiry, symbol="NIFTY", exchange="NSE"):
    """GET /optionchains/{symbol}?exchange=...&expiry=... and return the parsed JSON."""
    import requests  # imported here so offline use doesn't need it

    resp = requests.get(
        f"{base_url}/optionchains/{symbol}",
        params={"exchange": exchange, "expiry": expiry},
        headers={"Authorization": f"Bearer {session_token}", "x-device-id": device_id},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def row_at_strike(rows, strike):
    """Return the row whose sp (raw strike) equals strike."""
    for row in rows:
        if row.get("sp") == strike:
            return row
    raise ValueError(f"No row with sp == {strike}")


def nearest_strike_to_cp(chain):
    """Cross-check only: the strike in ce[] closest to cp (ties go to the lower strike)."""
    cp = chain["cp"]
    return min((row["sp"] for row in chain["ce"]), key=lambda sp: (abs(sp - cp), sp))


def atm_straddle(response):
    """Return raw ATM strike, call/put ltp and straddle from an option chain response."""
    chain = response["chain"]
    atm = chain["atm"]                       # the API's own ATM strike (raw)
    call = row_at_strike(chain["ce"], atm)
    put = row_at_strike(chain["pe"], atm)
    if call.get("ltp") is None or put.get("ltp") is None:
        raise ValueError("ATM call or put has no last traded price")
    return {
        "expiry": chain.get("expiry"),
        "cp": chain["cp"],
        "atm": atm,
        "call_ltp": call["ltp"],
        "put_ltp": put["ltp"],
        "straddle": call["ltp"] + put["ltp"],
        "atm_matches_nearest_to_cp": nearest_strike_to_cp(chain) == atm,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="NIFTY ATM straddle from Nubra's option chain")
    parser.add_argument("--expiry", help="Expiry in YYYYMMDD (required for a live request)")
    parser.add_argument("--from-file", help="Use a saved option chain response instead of calling the API")
    args = parser.parse_args(argv)

    if args.from_file:
        with open(args.from_file) as f:
            response = json.load(f)
    else:
        token = os.environ.get("NUBRA_SESSION_TOKEN")
        device_id = os.environ.get("NUBRA_DEVICE_ID")
        if not (token and device_id and args.expiry):
            parser.error("live mode needs NUBRA_SESSION_TOKEN, NUBRA_DEVICE_ID and --expiry")
        base_url = os.environ.get("NUBRA_BASE_URL", UAT_BASE_URL)
        response = fetch_option_chain(base_url, token, device_id, args.expiry)

    r = atm_straddle(response)
    print(f"Expiry:      {r['expiry']}")
    print(f"NIFTY (cp):  {r['cp'] / SCALE:.2f}")
    print(f"ATM strike:  {r['atm'] / SCALE:.0f}")
    print(f"ATM call:    {r['call_ltp'] / SCALE:.2f}")
    print(f"ATM put:     {r['put_ltp'] / SCALE:.2f}")
    print(f"Straddle:    {r['straddle'] / SCALE:.2f}")
    if not r["atm_matches_nearest_to_cp"]:
        print("Note: atm differs from the strike nearest to cp; check before relying on it.", file=sys.stderr)


if __name__ == "__main__":
    main()
