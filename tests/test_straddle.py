import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import straddle  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "sample_option_chain.json")


def load():
    with open(FIXTURE) as f:
        return json.load(f)


class TestAtmStraddle(unittest.TestCase):
    def test_straddle_from_sample(self):
        r = straddle.atm_straddle(load())
        self.assertEqual(r["atm"], 2400000)
        self.assertEqual(r["call_ltp"], 15500)
        self.assertEqual(r["put_ltp"], 14025)
        self.assertEqual(r["straddle"], 29525)            # 155.00 + 140.25 = 295.25
        self.assertAlmostEqual(r["straddle"] / straddle.SCALE, 295.25)
        self.assertTrue(r["atm_matches_nearest_to_cp"])

    def test_missing_atm_row_raises(self):
        data = load()
        data["chain"]["atm"] = 2500000
        with self.assertRaises(ValueError):
            straddle.atm_straddle(data)

    def test_null_ltp_raises(self):
        data = load()
        for row in data["chain"]["pe"]:
            if row["sp"] == 2400000:
                row["ltp"] = None
        with self.assertRaises(ValueError):
            straddle.atm_straddle(data)

    def test_cross_check_flags_disagreement(self):
        data = copy.deepcopy(load())
        data["chain"]["cp"] = 2404900                        # nearest strike is now 24050
        self.assertFalse(straddle.atm_straddle(data)["atm_matches_nearest_to_cp"])

    def test_live_request_shape(self):
        captured = {}

        class FakeResp:
            def raise_for_status(self):
                pass

            def json(self):
                return load()

        class FakeRequests:
            @staticmethod
            def get(url, params, headers, timeout):
                captured.update(url=url, params=params, headers=headers)
                return FakeResp()

        sys.modules["requests"] = FakeRequests
        try:
            straddle.fetch_option_chain(straddle.UAT_BASE_URL, "TOKEN", "DEVICE", "20991231")
        finally:
            del sys.modules["requests"]
        self.assertEqual(captured["url"], "https://uatapi.nubra.io/optionchains/NIFTY")
        self.assertEqual(captured["params"], {"exchange": "NSE", "expiry": "20991231"})
        self.assertEqual(captured["headers"], {"Authorization": "Bearer TOKEN", "x-device-id": "DEVICE"})


if __name__ == "__main__":
    unittest.main()
