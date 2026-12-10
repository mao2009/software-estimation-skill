"""Scenario tests: each fictional case exercises a different estimation context.

Scenarios are patches over the English example. The harness recomputes effort
and pricing from the patched structured data, then runs the real validator.
No LLM is involved; only deterministic outcomes are asserted.
"""

from __future__ import annotations

import copy
import json
import unittest
from decimal import Decimal
from pathlib import Path

from scripts import validate_estimate as ve

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).parent / "data"
POLICY = json.loads((ROOT / "examples" / "en" / "policy.json").read_text(encoding="utf-8"))
ESTIMATE = json.loads((ROOT / "examples" / "en" / "estimate.json").read_text(encoding="utf-8"))


def fmt(value: Decimal | None) -> str | None:
    return None if value is None else format(value, "f")


def _parent(document, tokens):
    current = document
    for token in tokens[:-1]:
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current, tokens[-1]


def apply_patch(document, operation: dict) -> None:
    tokens = [token for token in operation["path"].split("/") if token]
    parent, last = _parent(document, tokens)
    op = operation["op"]
    if op == "add":
        if isinstance(parent, list):
            if last == "-":
                parent.append(operation["value"])
            else:
                parent.insert(int(last), operation["value"])
        else:
            parent[last] = operation["value"]
    elif op == "replace":
        if isinstance(parent, list):
            parent[int(last)] = operation["value"]
        else:
            parent[last] = operation["value"]
    elif op == "remove":
        if isinstance(parent, list):
            del parent[int(last)]
        else:
            del parent[last]
    else:
        raise ValueError(f"unsupported patch op: {op}")


def recompute_effort(estimate: dict) -> None:
    base = Decimal(0)
    contingency = Decimal(0)
    by_category: dict[str, Decimal] = {}
    for item in estimate["work_items"]:
        if item.get("base_hours") is None or item.get("contingency_hours") is None:
            continue
        base_hours = Decimal(item["base_hours"])
        contingency_hours = Decimal(item["contingency_hours"])
        base += base_hours
        contingency += contingency_hours
        by_category[item["category"]] = by_category.get(item["category"], Decimal(0)) + base_hours
    estimate["base_effort"] = {
        "hours": fmt(base),
        "by_category": {key: fmt(value) for key, value in by_category.items() if value != 0},
    }
    estimate["contingency"]["hours"] = fmt(contingency)
    estimate["total_effort"]["hours"] = fmt(base + contingency)


def recompute_pricing(estimate: dict, policy: dict) -> None:
    total = Decimal(estimate["total_effort"]["hours"])
    probe = ve.Result()
    minor_units = ve.resolve_currency_minor_units(policy, probe)
    computed = ve._compute_pricing(
        policy,
        estimate["maintenance_decision"]["request_kind"],
        total,
        minor_units,
        probe,
    )
    if probe.errors:
        raise AssertionError(f"cannot price scenario: {probe.errors}")
    estimate["billing"]["rounding_increment"] = policy["rounding_increment"]
    estimate["billing"]["rounded_hours"] = fmt(computed["rounded_hours"])
    estimate["billing"]["gross_amount"] = fmt(computed["gross_amount"])
    estimate["billing"]["minimum_charge_applied"] = computed["minimum_charge_applied"]
    decision = estimate["maintenance_decision"]
    decision["classification"] = computed["maintenance_classification"]
    decision["included_hours"] = fmt(computed["included_hours"])
    decision["chargeable_hours"] = fmt(computed["chargeable_hours"])
    decision["applicable_hourly_rate"] = fmt(computed["applicable_hourly_rate"])
    estimate["hourly_rate"] = policy["hourly_rate"]
    estimate["currency"] = policy["currency"]
    estimate["currency_minor_units"] = minor_units
    estimate["tax_rate"] = policy["tax_rate"]
    estimate["subtotal"] = fmt(computed["subtotal"])
    estimate["tax"] = fmt(computed["tax"])
    estimate["total"] = fmt(computed["total"])


class ScenarioTests(unittest.TestCase):
    def test_all_scenarios(self) -> None:
        paths = sorted(DATA.glob("*.json"))
        self.assertGreaterEqual(len(paths), 11)
        for path in paths:
            scenario = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(scenario=scenario["id"]):
                self._run_scenario(scenario)

    def _run_scenario(self, scenario: dict) -> None:
        estimate = copy.deepcopy(ESTIMATE)
        policy = copy.deepcopy(POLICY)
        for operation in scenario.get("patches", []):
            apply_patch(estimate, operation)
        if scenario.get("recompute_effort", True):
            recompute_effort(estimate)
        if scenario.get("recompute_pricing", True):
            recompute_pricing(estimate, policy)

        result = ve.validate_estimate(
            estimate, policy, schema_path=None, policy_schema_path=None
        )
        expected = scenario["expected"]
        message = "\n".join(str(issue) for issue in result.errors + result.warnings)
        self.assertEqual(result.ok, expected["valid"], msg=message)

        error_codes = {issue.code for issue in result.errors}
        warning_codes = {issue.code for issue in result.warnings}
        for code in expected.get("error_codes_include", []):
            self.assertIn(code, error_codes, msg=message)
        for code in expected.get("warning_codes_include", []):
            self.assertIn(code, warning_codes, msg=message)

        computed = result.computed
        if "classification" in expected:
            self.assertEqual(computed.get("maintenance_classification"), expected["classification"])
        for key in ("included_hours", "chargeable_hours"):
            if key in expected:
                self.assertEqual(Decimal(expected[key]), Decimal(computed[key]))
        for key in ("subtotal", "tax", "total"):
            if key in expected:
                self.assertEqual(Decimal(expected[key]), computed[key])
        if "total_hours" in expected:
            self.assertEqual(Decimal(expected["total_hours"]), Decimal(estimate["total_effort"]["hours"]))

        if "reuse_requirements" in expected:
            reused = {
                reference
                for item in estimate["work_items"]
                if item["category"] == "reuse_verification"
                for reference in item.get("related_requirements", [])
            }
            self.assertEqual(sorted(reused), expected["reuse_requirements"])

        if "cognitive_to_base_min" in expected:
            ratio = Decimal(estimate["cognitive_effort"]["total_hours"]) / Decimal(
                estimate["base_effort"]["hours"]
            )
            self.assertGreaterEqual(ratio, Decimal(expected["cognitive_to_base_min"]))


if __name__ == "__main__":
    unittest.main()
