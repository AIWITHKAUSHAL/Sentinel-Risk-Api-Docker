"""Exercise a running API using only the Python standard library."""

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def request(base_url, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(
        base_url.rstrip("/") + path,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=10) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default="http://localhost:8000")
    args = parser.parse_args()
    health = request(args.base_url, "/health")
    assert health["status"] == "ok", health
    print("Health:", json.dumps(health))

    examples = (
        ("clean", 0, []),
        ("risky-device", 55, ["R01", "R03", "R05"]),
        ("risky-account", 100, ["R01", "R02", "R03", "R04", "R05", "R06"]),
    )
    for name, expected_score, expected_codes in examples:
        payload = json.loads((ROOT / "examples" / f"{name}.json").read_text())
        result = request(args.base_url, "/score", payload)
        assert result == {"risk_score": expected_score, "reason_codes": expected_codes}, result
        print(f"{name}: {json.dumps(result)}")

    baseline = json.loads((ROOT / "examples/clean.json").read_text())
    boundaries = (
        ({"distance_km": 500, "hour": 6, "failed_attempts": 2, "amount": 300, "account_age_days": 7}, 0, []),
        ({"is_new_device": True}, 20, ["R01"]),
        ({"distance_km": 501}, 20, ["R02"]),
        ({"hour": 5}, 10, ["R03"]),
        ({"failed_attempts": 3}, 20, ["R04"]),
        ({"amount": 301}, 25, ["R05"]),
        ({"account_age_days": 6}, 15, ["R06"]),
        ({"customer_avg_90d": 0, "amount": 1}, 25, ["R05"]),
        ({"customer_avg_90d": 0, "amount": 0}, 0, []),
    )
    for changes, expected_score, expected_codes in boundaries:
        result = request(args.base_url, "/score", baseline | changes)
        assert result == {"risk_score": expected_score, "reason_codes": expected_codes}, (changes, result)

    without_age = {key: value for key, value in baseline.items() if key != "account_age_days"}
    assert request(args.base_url, "/score", without_age)["reason_codes"] == []

    for changes in ({"amount": -1}, {"hour": 24}, {"hour": 1.5}, {"failed_attempts": -1}, {"account_age_days": -1}, {"unexpected": 1}):
        try:
            request(args.base_url, "/score", baseline | changes)
        except HTTPError as error:
            assert error.code == 422, error.code
        else:
            raise AssertionError(f"Invalid input accepted: {changes}")
    print("PASS: three examples, every rule, boundary cases, optional account age, and invalid inputs.")


if __name__ == "__main__":
    main()
