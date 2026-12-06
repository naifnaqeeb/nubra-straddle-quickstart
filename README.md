# NIFTY ATM straddle with Nubra's REST API v3

Companion code for my **Nubra API Product Intern assessment** (Naif Naqeeb). It does the three steps from my Part 1 quick-start:

1. Fetch the NIFTY option chain for a given expiry (`GET /optionchains/NIFTY?exchange=NSE&expiry=YYYYMMDD`).
2. Identify the ATM strike from the response's `atm` field.
3. Calculate the straddle price: the `ltp` of the ATM call (`ce[]`) plus the ATM put (`pe[]`), matched on `sp`.

It also checks `atm` against the strike nearest to `cp` and warns if they differ.

> This is not official Nubra code or documentation. The sample data in `tests/fixtures/` is **synthetic** (made-up values in the response's shape), not real market data.

## Run it offline (no credentials needed)

```bash
python straddle.py --from-file tests/fixtures/sample_option_chain.json
python -m unittest discover -s tests -v
```

Expected output for the synthetic sample:

```
Expiry:      20991231
NIFTY (cp):  24010.25
ATM strike:  24000
ATM call:    155.00
ATM put:     140.25
Straddle:    295.25
```

## Run it against Nubra's API

You need a `session_token` and the `x-device-id` you used to log in, from Nubra's REST v3 login flow (docs: *REST API v3 › Authentication*).

```bash
pip install -r requirements.txt
cp .env.example .env            # .env is git-ignored; fill in your own values
export NUBRA_SESSION_TOKEN=...  # or load them from .env
export NUBRA_DEVICE_ID=...
python straddle.py --expiry YYYYMMDD
```

By default it calls UAT (`https://uatapi.nubra.io`). Set `NUBRA_BASE_URL=https://api.nubra.io` for production.

Credentials are read only from environment variables. Never put them in the code or commit them.

## Caveats (same as my quick-start)

- **Units are inferred.** In the response I examined, prices and strikes were integers 100× the display value (option prices in rupees; NIFTY's level and strikes in index points). Nubra documents a paise convention on other pages, but not for the option chain endpoint. The script divides by 100 (`SCALE`) only when printing.
- **Expiry must be given explicitly.** Nubra's docs don't document how to find the nearest expiry, whether `all_expiries` is always sorted, or what the API returns if `expiry` is omitted, so the script doesn't guess.
- **`client_id`.** Nubra's REST v3 overview lists an API key (`client_id`) as required for all REST requests, but neither the login nor the option chain examples show how to send it. Confirm with Nubra.
- **Cross-check tie-break.** If `cp` sits exactly halfway between two strikes, the cross-check picks the lower one. That's my choice for the warning only; the result always uses the API's `atm`.

## Files

| File | What it is |
|---|---|
| `straddle.py` | The script: fetch (live) or load (offline), then ATM and straddle |
| `tests/test_straddle.py` | Unit tests: the calculation, the error cases, and the exact request (URL, params, headers) |
| `tests/fixtures/sample_option_chain.json` | Synthetic sample response |
| `prototype/index.html` | Prototype of my Part 3 proposal: a "Your first REST call" page with an in-browser straddle checker |
| `.env.example` | Template for your own credentials (copy to the git-ignored `.env`) |
