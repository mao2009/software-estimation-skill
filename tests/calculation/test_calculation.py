"""Deterministic calculation and validation tests.

These tests never call an LLM. They exercise exact decimal rounding, pricing,
maintenance classification, policy validation, and cross-checks.
"""

from __future__ import annotations

import copy
import json
import unittest
from decimal import Decimal
from pathlib import Path

from scripts import validate_estimate as ve

ROOT = Path(__file__).resolve().parents[2]
POLICY = json.loads((ROOT / "examples" / "en" / "policy.json").read_text(encoding="utf-8"))
ESTIMATE = json.loads((ROOT / "examples" / "en" / "estimate.json").read_text(encoding="utf-8"))


def policy_copy() -> dict:
    return copy.deepcopy(POLICY)


def estimate_copy() -> dict:
    return copy.deepcopy(ESTIMATE)


def validate(estimate: dict | None = None, policy: dict | None = None) -> ve.Result:
    return ve.validate_estimate(
        estimate if estimate is not None else estimate_copy(),
        policy if policy is not None else policy_copy(),
        schema_path=None,
        policy_schema_path=None,
    )


def error_codes(result: ve.Result) -> set[str]:
    return {issue.code for issue in result.errors}


class RoundingTests(unittest.TestCase):
    def test_round_up_to_increment(self) -> None:
        self.assertEqual(ve.round_hours_up(Decimal("45.01"), Decimal("0.25")), Decimal("45.25"))

    def test_exact_value_is_unchanged(self) -> None:
        self.assertEqual(ve.round_hours_up(Decimal("45.00"), Decimal("0.25")), Decimal("45.00"))

    def test_whole_hour_increment(self) -> None:
        self.assertEqual(ve.round_hours_up(Decimal("45.01"), Decimal("1")), Decimal("46"))

    def test_tenth_increment(self) -> None:
        self.assertEqual(ve.round_hours_up(Decimal("45.05"), Decimal("0.1")), Decimal("45.1"))

    def test_invalid_increment(self) -> None:
        with self.assertRaises(ValueError):
            ve.round_hours_up(Decimal("1"), Decimal("0"))


class MoneyTests(unittest.TestCase):
    def test_zero_minor_units(self) -> None:
        self.assertEqual(ve.quantize_money(Decimal("570000.4"), 0), Decimal("570000"))
        self.assertEqual(ve.quantize_money(Decimal("570000.5"), 0), Decimal("570001"))

    def test_two_minor_units_half_up(self) -> None:
        self.assertEqual(ve.quantize_money(Decimal("1.005"), 2), Decimal("1.01"))
        self.assertEqual(ve.quantize_money(Decimal("2.675"), 2), Decimal("2.68"))

    def test_three_minor_units(self) -> None:
        self.assertEqual(ve.quantize_money(Decimal("1.2345"), 3), Decimal("1.235"))

    def test_binary_float_is_rejected(self) -> None:
        result = ve.Result()
        self.assertIsNone(ve._finite_decimal(120.0, "hourly_rate", result))
        self.assertIn("DECIMAL_NOT_STRING", error_codes(result))


class PricingTests(unittest.TestCase):
    def compute(self, policy: dict, request_kind: str, hours: str = "47.50", minor: int = 2) -> dict:
        result = ve.Result()
        return ve._compute_pricing(policy, request_kind, Decimal(hours), minor, result)

    def test_chargeable_enhancement(self) -> None:
        computed = self.compute(policy_copy(), "enhancement")
        self.assertEqual(computed["rounded_hours"], Decimal("47.50"))
        self.assertEqual(computed["gross_amount"], Decimal("5700.00"))
        self.assertEqual(computed["chargeable_hours"], Decimal("47.50"))
        self.assertEqual(computed["subtotal"], Decimal("5700.00"))
        self.assertEqual(computed["tax"], Decimal("570.00"))
        self.assertEqual(computed["total"], Decimal("6270.00"))

    def test_maintenance_with_excess_hours(self) -> None:
        computed = self.compute(policy_copy(), "maintenance")
        self.assertEqual(computed["maintenance_classification"], "included")
        self.assertEqual(computed["included_hours"], Decimal("2.00"))
        self.assertEqual(computed["chargeable_hours"], Decimal("45.50"))
        self.assertEqual(computed["applicable_hourly_rate"], Decimal("150.00"))
        self.assertEqual(computed["subtotal"], Decimal("6825.00"))
        self.assertEqual(computed["tax"], Decimal("682.50"))
        self.assertEqual(computed["total"], Decimal("7507.50"))

    def test_included_only_rule(self) -> None:
        policy = policy_copy()
        policy["maintenance_policy"]["billing_rule"] = "included_only"
        computed = self.compute(policy, "maintenance")
        self.assertEqual(computed["chargeable_hours"], Decimal("0"))
        self.assertEqual(computed["subtotal"], Decimal("0.00"))
        self.assertEqual(computed["total"], Decimal("0.00"))

    def test_minimum_charge(self) -> None:
        policy = policy_copy()
        policy["minimum_charge"] = "10000.00"
        computed = self.compute(policy, "enhancement")
        self.assertTrue(computed["minimum_charge_applied"])
        self.assertEqual(computed["subtotal"], Decimal("10000.00"))
        self.assertEqual(computed["tax"], Decimal("1000.00"))
        self.assertEqual(computed["total"], Decimal("11000.00"))

    def test_minimum_charge_not_applied_to_fully_included_work(self) -> None:
        policy = policy_copy()
        policy["maintenance_policy"]["billing_rule"] = "included_only"
        policy["minimum_charge"] = "10000.00"
        computed = self.compute(policy, "maintenance")
        self.assertFalse(computed["minimum_charge_applied"])
        self.assertEqual(computed["subtotal"], Decimal("0.00"))

    def test_zero_minor_currency(self) -> None:
        policy = policy_copy()
        policy["currency"] = "JPY"
        policy["currency_minor_units"] = 0
        policy["hourly_rate"] = "12000"
        computed = self.compute(policy, "enhancement", minor=0)
        self.assertEqual(computed["gross_amount"], Decimal("570000"))
        self.assertEqual(computed["subtotal"], Decimal("570000"))
        self.assertEqual(computed["tax"], Decimal("57000"))
        self.assertEqual(computed["total"], Decimal("627000"))

    def test_rounding_before_multiplying(self) -> None:
        computed = self.compute(policy_copy(), "enhancement", hours="45.01")
        self.assertEqual(computed["rounded_hours"], Decimal("45.25"))
        self.assertEqual(computed["unrounded_amount"], Decimal("5401.20"))
        self.assertEqual(computed["gross_amount"], Decimal("5430.00"))
        self.assertEqual(computed["subtotal"], Decimal("5430.00"))

    def test_undetermined_maintenance_has_no_price(self) -> None:
        computed = self.compute(policy_copy(), "undetermined")
        self.assertEqual(computed["maintenance_classification"], "undetermined")
        self.assertIsNone(computed["chargeable_hours"])
        self.assertIsNone(computed.get("subtotal"))


class PolicyValidationTests(unittest.TestCase):
    def test_template_policy_is_valid(self) -> None:
        policy = json.loads(
            (ROOT / "templates" / "estimation-policy.example.json").read_text(encoding="utf-8")
        )
        result = ve.validate_policy(policy, schema_path=None)
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])

    def test_unresolved_value_is_an_error_in_final_policy(self) -> None:
        policy = policy_copy()
        policy["hourly_rate"] = None
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("UNRESOLVED_SETTING", error_codes(result))

    def test_unresolved_value_is_a_warning_for_draft_policy(self) -> None:
        policy = policy_copy()
        policy["hourly_rate"] = None
        result = ve.validate_policy(policy, draft=True, schema_path=None)
        self.assertTrue(result.ok)
        self.assertIn("UNRESOLVED_SETTING", {issue.code for issue in result.warnings})

    def test_invalid_tax_rate(self) -> None:
        policy = policy_copy()
        policy["tax_rate"] = "1.5"
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("INVALID_TAX_RATE", error_codes(result))

    def test_invalid_rounding_increment(self) -> None:
        policy = policy_copy()
        policy["rounding_increment"] = "0"
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("INVALID_ROUNDING", error_codes(result))

    def test_unknown_currency_needs_explicit_minor_units(self) -> None:
        policy = policy_copy()
        policy["currency"] = "XYZ"
        policy["currency_minor_units"] = None
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("UNKNOWN_CURRENCY_MINOR_UNITS", error_codes(result))

    def test_invalid_maintenance_classification(self) -> None:
        policy = policy_copy()
        policy["maintenance_policy"]["request_kind_classification"]["maintenance"] = "free"
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("INVALID_MAINTENANCE_CLASSIFICATION", error_codes(result))

    def test_fixed_rate_needs_default(self) -> None:
        policy = policy_copy()
        policy["contingency_policy"]["mode"] = "fixed_rate"
        policy["contingency_policy"]["default_rate"] = None
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("UNRESOLVED_CONTINGENCY_RATE", error_codes(result))

    def test_unresolved_settings_are_reported(self) -> None:
        policy = policy_copy()
        policy["unresolved_settings"] = ["hourly_rate"]
        result = ve.validate_policy(policy, schema_path=None)
        self.assertIn("UNRESOLVED_SETTINGS", error_codes(result))


class EstimateValidationTests(unittest.TestCase):
    def test_example_is_valid(self) -> None:
        result = validate()
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])
        self.assertEqual(result.computed["total"], Decimal("6270.00"))

    def test_base_total_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["base_effort"]["hours"] = "41.00"
        self.assertIn("BASE_TOTAL_MISMATCH", error_codes(validate(estimate)))

    def test_contingency_total_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["contingency"]["hours"] = "5.00"
        self.assertIn("CONTINGENCY_TOTAL_MISMATCH", error_codes(validate(estimate)))

    def test_total_effort_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["total_effort"]["hours"] = "47.00"
        self.assertIn("TOTAL_EFFORT_MISMATCH", error_codes(validate(estimate)))

    def test_subtotal_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["subtotal"] = "5701.00"
        self.assertIn("SUBTOTAL_MISMATCH", error_codes(validate(estimate)))

    def test_tax_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["tax"] = "571.00"
        self.assertIn("TAX_MISMATCH", error_codes(validate(estimate)))

    def test_grand_total_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["total"] = "6271.00"
        self.assertIn("GRAND_TOTAL_MISMATCH", error_codes(validate(estimate)))

    def test_rounding_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["billing"]["rounded_hours"] = "47.75"
        self.assertIn("ROUNDING_MISMATCH", error_codes(validate(estimate)))

    def test_maintenance_classification_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["maintenance_decision"]["classification"] = "included"
        self.assertIn("MAINTENANCE_CLASSIFICATION_MISMATCH", error_codes(validate(estimate)))

    def test_missing_requirement_coverage(self) -> None:
        estimate = estimate_copy()
        estimate["requirements"].append(
            {
                "id": "REQ-099",
                "title": "Uncovered requirement",
                "status": "confirmed",
                "acceptance_criteria": ["Something must happen."],
            }
        )
        self.assertIn("MISSING_REQUIREMENT_COVERAGE", error_codes(validate(estimate)))

    def test_duplicate_id(self) -> None:
        estimate = estimate_copy()
        estimate["scope"].append(
            {
                "id": "REQ-001",
                "requirement_ids": ["REQ-001"],
                "action": "new",
                "description": "Duplicate id across collections.",
            }
        )
        self.assertIn("DUPLICATE_ID", error_codes(validate(estimate)))

    def test_unknown_reference(self) -> None:
        estimate = estimate_copy()
        estimate["work_items"][0]["related_requirements"] = ["REQ-999"]
        self.assertIn("UNKNOWN_REFERENCE", error_codes(validate(estimate)))

    def test_double_counting_risk_as_base_effort(self) -> None:
        estimate = estimate_copy()
        estimate["contingency"]["risk_factors"].append(
            {
                "id": "RISK-099",
                "risk": "Normal comprehension charged as contingency",
                "category": "code_comprehension",
                "severity": "medium",
                "additional_hours": "1.00",
                "rationale": "Invalid on purpose.",
            }
        )
        self.assertIn("DOUBLE_COUNTING", error_codes(validate(estimate)))

    def test_null_hours_in_final_estimate(self) -> None:
        estimate = estimate_copy()
        estimate["work_items"][0]["base_hours"] = None
        estimate["work_items"][0]["unresolved_reason"] = "Not measured yet."
        self.assertIn("UNRESOLVED_HOURS", error_codes(validate(estimate)))

    def test_binary_float_rejected(self) -> None:
        estimate = estimate_copy()
        estimate["hourly_rate"] = 120.0
        self.assertIn("DECIMAL_NOT_STRING", error_codes(validate(estimate)))

    def test_missing_policy_value(self) -> None:
        policy = policy_copy()
        policy["hourly_rate"] = None
        self.assertIn("UNRESOLVED_SETTING", error_codes(validate(policy=policy)))

    def test_invalid_policy_tax(self) -> None:
        policy = policy_copy()
        policy["tax_rate"] = "1.5"
        self.assertIn("INVALID_TAX_RATE", error_codes(validate(policy=policy)))

    def test_profile_entry_missing(self) -> None:
        estimate = estimate_copy()
        estimate["developer_profiles"] = [
            entry
            for entry in estimate["developer_profiles"]
            if entry["profile"] != "standard_professional"
        ]
        self.assertIn("MISSING_PROFILE_ENTRY", error_codes(validate(estimate)))

    def test_blocking_question_in_final_estimate(self) -> None:
        estimate = estimate_copy()
        estimate["unresolved_questions"].append(
            {
                "id": "Q-099",
                "question": "Unanswered blocking question",
                "owner": "customer",
                "impact": "Unknown",
                "blocking": True,
            }
        )
        self.assertIn("BLOCKING_UNRESOLVED", error_codes(validate(estimate)))

    def test_currency_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["currency"] = "EUR"
        self.assertIn("CURRENCY_MISMATCH", error_codes(validate(estimate)))

    def test_category_total_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["base_effort"]["by_category"]["implementation"] = "9.00"
        self.assertIn("CATEGORY_TOTAL_MISMATCH", error_codes(validate(estimate)))

    def test_contingency_allocation_mismatch(self) -> None:
        estimate = estimate_copy()
        estimate["contingency"]["risk_factors"][0]["additional_hours"] = "3.00"
        codes = error_codes(validate(estimate))
        self.assertIn("CONTINGENCY_TOTAL_MISMATCH", codes)
        self.assertIn("CONTINGENCY_ALLOCATION_MISMATCH", codes)

    def test_contingency_rate_exceeded(self) -> None:
        estimate = estimate_copy()
        estimate["contingency"]["risk_factors"][0]["additional_hours"] = "20.00"
        self.assertIn("CONTINGENCY_RATE_EXCEEDED", error_codes(validate(estimate)))

    def test_analysis_work_does_not_cover_requirement(self) -> None:
        estimate = estimate_copy()
        estimate["requirements"].append(
            {
                "id": "REQ-099",
                "title": "Requirement covered only by discovery",
                "status": "confirmed",
                "acceptance_criteria": ["The behavior exists."],
            }
        )
        estimate["work_items"].append(
            {
                "id": "WI-099",
                "category": "code_discovery",
                "title": "Look around for REQ-099",
                "related_requirements": ["REQ-099"],
                "base_hours": "1.00",
                "contingency_hours": "0",
                "rationale": "Discovery alone does not satisfy a requirement.",
            }
        )
        self.assertIn("MISSING_REQUIREMENT_COVERAGE", error_codes(validate(estimate)))

    def test_undetermined_maintenance_blocks_final(self) -> None:
        estimate = estimate_copy()
        estimate["maintenance_decision"]["request_kind"] = "undetermined"
        self.assertIn("UNRESOLVED_MAINTENANCE", error_codes(validate(estimate)))

    def test_null_price_field_in_final(self) -> None:
        estimate = estimate_copy()
        estimate["subtotal"] = None
        self.assertIn("UNRESOLVED_TOTAL", error_codes(validate(estimate)))

    def test_invalid_rounding_in_policy_does_not_crash_estimate(self) -> None:
        policy = policy_copy()
        policy["rounding_increment"] = "0"
        result = validate(policy=policy)
        self.assertIn("INVALID_ROUNDING", error_codes(result))

    def test_malformed_policy_types_do_not_crash_estimate(self) -> None:
        policy = policy_copy()
        policy["contingency_policy"] = "oops"
        policy["maintenance_policy"] = "oops"
        policy["developer_profile_multipliers"] = "oops"
        result = validate(policy=policy)
        self.assertIn("NOT_OBJECT", error_codes(result))

    def test_nested_required_text_and_id_format(self) -> None:
        estimate = estimate_copy()
        estimate["unresolved_questions"][0]["owner"] = ""
        estimate["scope"][0]["id"] = "bad id"
        codes = error_codes(validate(estimate))
        self.assertIn("INVALID_TEXT", codes)
        self.assertIn("INVALID_ID_FORMAT", codes)

    def test_malformed_estimate_members_do_not_crash(self) -> None:
        estimate = estimate_copy()
        estimate["work_items"][0]["category"] = []
        estimate["work_items"][0]["related_requirements"] = 5
        estimate["complexity_assessment"]["measures"][0]["evidence_ids"] = 5
        estimate["developer_profiles"][0]["profile"] = []
        estimate["requirements"][0]["acceptance_criteria"] = "not-a-list"
        result = validate(estimate)
        self.assertIn("NOT_ARRAY", error_codes(result))

    def test_implementation_for_reused_feature(self) -> None:
        estimate = estimate_copy()
        estimate["work_items"].append(
            {
                "id": "WI-099",
                "category": "implementation",
                "title": "Re-implement a reused feature",
                "related_requirements": ["REQ-004"],
                "base_hours": "1.00",
                "contingency_hours": "0",
                "rationale": "Invalid on purpose.",
            }
        )
        self.assertIn("IMPLEMENTATION_FOR_REUSED_FEATURE", error_codes(validate(estimate)))

    def test_missing_reuse_verification(self) -> None:
        estimate = estimate_copy()
        for item in estimate["work_items"]:
            if item["id"] == "WI-014":
                item["category"] = "documentation"
        self.assertIn("MISSING_REUSE_VERIFICATION", error_codes(validate(estimate)))

    def test_reuse_without_reference_warns(self) -> None:
        estimate = estimate_copy()
        for item in estimate["work_items"]:
            if item["id"] == "WI-014":
                item.pop("reuse_of", None)
        result = validate(estimate)
        self.assertIn("REUSE_WITHOUT_REFERENCE", {issue.code for issue in result.warnings})

    def test_unresolved_requirement_without_question(self) -> None:
        estimate = estimate_copy()
        estimate["requirements"].append(
            {
                "id": "REQ-099",
                "title": "Unresolved and unlinked",
                "status": "unresolved",
                "acceptance_criteria": ["TBD"],
            }
        )
        self.assertIn("UNRESOLVED_REQUIREMENT_NOT_RAISED", error_codes(validate(estimate)))

    def test_missing_category_total(self) -> None:
        estimate = estimate_copy()
        del estimate["base_effort"]["by_category"]["implementation"]
        self.assertIn("MISSING_CATEGORY_TOTAL", error_codes(validate(estimate)))

    def test_contingency_not_allowed_when_policy_disables_it(self) -> None:
        policy = policy_copy()
        policy["contingency_policy"]["mode"] = "none"
        self.assertIn("CONTINGENCY_NOT_ALLOWED", error_codes(validate(policy=policy)))

    def test_fixed_rate_mismatch(self) -> None:
        policy = policy_copy()
        policy["contingency_policy"]["mode"] = "fixed_rate"
        policy["contingency_policy"]["default_rate"] = "0.10"
        self.assertIn("CONTINGENCY_FIXED_RATE_MISMATCH", error_codes(validate(policy=policy)))

    def test_profile_multiplier_mismatch_warns(self) -> None:
        estimate = estimate_copy()
        for entry in estimate["developer_profiles"]:
            if entry["profile"] == "standard_professional":
                entry["multiplier"] = "1.10"
        result = validate(estimate)
        self.assertIn("PROFILE_MULTIPLIER_MISMATCH", {issue.code for issue in result.warnings})

    def test_unverified_measurement_warns(self) -> None:
        estimate = estimate_copy()
        for item in estimate["evidence"]:
            if item["id"] == "EV-008":
                item["verified"] = False
        result = validate(estimate)
        self.assertIn("UNVERIFIED_MEASUREMENT", {issue.code for issue in result.warnings})

    def test_no_acceptance_criteria_warns(self) -> None:
        estimate = estimate_copy()
        estimate["requirements"][0]["acceptance_criteria"] = []
        result = validate(estimate)
        self.assertIn("NO_ACCEPTANCE_CRITERIA", {issue.code for issue in result.warnings})

    def test_negative_cognitive_hours(self) -> None:
        estimate = estimate_copy()
        estimate["cognitive_effort"]["activities"][0]["hours"] = "-3.00"
        estimate["cognitive_effort"]["total_hours"] = "17.00"
        self.assertIn("NEGATIVE_HOURS", error_codes(validate(estimate)))

    def test_overtime_rate_required_for_excess_billing(self) -> None:
        policy = policy_copy()
        policy["maintenance_policy"]["overtime_hourly_rate"] = None
        self.assertIn("UNRESOLVED_OVERTIME_RATE", error_codes(ve.validate_policy(policy, schema_path=None)))

    def test_non_string_excluded_category_does_not_crash(self) -> None:
        policy = policy_copy()
        policy["contingency_policy"]["excluded_categories"] = [{}]
        result = validate(policy=policy)
        self.assertIn("INVALID_CATEGORY", error_codes(result))

    def test_extreme_decimal_magnitude_is_reported(self) -> None:
        policy = policy_copy()
        policy["hourly_rate"] = "1" * 30
        result = validate(policy=policy)
        self.assertIn("DECIMAL_RANGE", error_codes(result))

    def test_overtime_rate_fallback_warns(self) -> None:
        policy = policy_copy()
        policy["maintenance_policy"]["overtime_hourly_rate"] = None
        result = ve.Result()
        computed = ve._compute_pricing(policy, "maintenance", Decimal("47.50"), 2, result)
        self.assertIn("OVERTIME_RATE_FALLBACK", {issue.code for issue in result.warnings})
        self.assertEqual(computed["applicable_hourly_rate"], Decimal("120.00"))


class SchemaTests(unittest.TestCase):
    @unittest.skipUnless(
        __import__("importlib").util.find_spec("jsonschema") is not None,
        "optional dependency jsonschema is not installed",
    )
    def test_policy_and_estimate_conform_to_schemas(self) -> None:
        policy_result = ve.validate_policy(policy_copy())
        estimate_result = validate()
        self.assertTrue(policy_result.ok, msg=[str(issue) for issue in policy_result.errors])
        self.assertTrue(estimate_result.ok, msg=[str(issue) for issue in estimate_result.errors])

    @unittest.skipUnless(
        __import__("importlib").util.find_spec("jsonschema") is not None,
        "optional dependency jsonschema is not installed",
    )
    def test_unresolved_draft_conforms_to_schema(self) -> None:
        estimate = estimate_copy()
        estimate["status"] = "draft"
        estimate["work_items"][0]["base_hours"] = None
        estimate["work_items"][0]["unresolved_reason"] = "Not measured yet."
        estimate["base_effort"]["hours"] = None
        estimate["contingency"]["hours"] = None
        estimate["total_effort"]["hours"] = None
        estimate["billing"]["rounded_hours"] = None
        estimate["billing"]["gross_amount"] = None
        estimate["subtotal"] = None
        estimate["tax"] = None
        estimate["total"] = None
        estimate["maintenance_decision"]["chargeable_hours"] = None
        result = ve.validate_estimate(estimate, policy_copy())
        schema_errors = [issue for issue in result.errors if issue.code == "SCHEMA"]
        self.assertEqual(schema_errors, [], msg=[str(issue) for issue in schema_errors])


if __name__ == "__main__":
    unittest.main()
