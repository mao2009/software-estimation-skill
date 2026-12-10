"""Localization tests.

The same fictional case is expressed in six languages. Only display text is
translated; IDs, enum-like values, and numeric inputs stay identical. These
tests assert deterministic invariants (requirement set, effort, pricing), not
the exact hours an LLM might propose for a requirement.
"""

from __future__ import annotations

import copy
import json
import unittest
from decimal import Decimal
from pathlib import Path

from scripts import validate_estimate as ve

ROOT = Path(__file__).resolve().parents[2]
CASES = Path(__file__).parent / "cases"
POLICY = json.loads((ROOT / "examples" / "en" / "policy.json").read_text(encoding="utf-8"))
ESTIMATE = json.loads((ROOT / "examples" / "en" / "estimate.json").read_text(encoding="utf-8"))
EXPECTED_LANGUAGES = {"en", "ja", "de", "fr", "es", "zh-Hans"}
EXPECTED_REQUIREMENTS = ["REQ-001", "REQ-002", "REQ-003", "REQ-004"]


def load_cases() -> dict[str, dict]:
    cases = {}
    for path in sorted(CASES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cases[data["language"]] = data
    return cases


class LocalizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cases = load_cases()

    def test_all_required_languages_are_present(self) -> None:
        self.assertEqual(set(self.cases), EXPECTED_LANGUAGES)

    def test_requirement_ids_and_count_are_stable(self) -> None:
        for language, case in self.cases.items():
            with self.subTest(language=language):
                ids = [requirement["id"] for requirement in case["requirements"]]
                self.assertEqual(ids, EXPECTED_REQUIREMENTS)
                for requirement in case["requirements"]:
                    self.assertTrue(requirement["title"].strip())
                    self.assertTrue(requirement["description"].strip())

    def test_numeric_inputs_are_identical(self) -> None:
        efforts = {
            (case["effort"]["base_hours"], case["effort"]["contingency_hours"])
            for case in self.cases.values()
        }
        self.assertEqual(efforts, {("40.00", "5.00")})

    def test_deterministic_pricing_is_translation_invariant(self) -> None:
        outcomes = {}
        for language, case in self.cases.items():
            with self.subTest(language=language):
                policy = copy.deepcopy(POLICY)
                policy["output_language"] = language
                policy["locale"] = case["locale"]
                self.assertTrue(
                    ve.validate_policy(policy, schema_path=None).ok,
                    msg=f"policy rejected for {language}",
                )
                total = Decimal(case["effort"]["base_hours"]) + Decimal(
                    case["effort"]["contingency_hours"]
                )
                computed = ve._compute_pricing(policy, "enhancement", total, 2, ve.Result())
                outcomes[language] = (
                    computed["rounded_hours"],
                    computed["subtotal"],
                    computed["tax"],
                    computed["total"],
                )
        unique = set(outcomes.values())
        self.assertEqual(len(unique), 1, msg=f"pricing changed by language: {outcomes}")

    def test_language_and_locale_are_independent(self) -> None:
        policy = copy.deepcopy(POLICY)
        policy["output_language"] = "ja"
        policy["locale"] = "de-DE"
        policy["currency"] = "USD"
        result = ve.validate_policy(policy, schema_path=None)
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])

    def test_currency_is_independent_from_language(self) -> None:
        policy = copy.deepcopy(POLICY)
        policy["output_language"] = "ja"
        policy["locale"] = "ja-JP"
        policy["currency"] = "JPY"
        policy["currency_minor_units"] = 0
        self.assertTrue(ve.validate_policy(policy, schema_path=None).ok)
        computed = ve._compute_pricing(policy, "enhancement", Decimal("47.50"), 0, ve.Result())
        self.assertEqual(computed["total"], Decimal("6270"))

    def test_translated_requirement_text_does_not_change_totals(self) -> None:
        for language, case in self.cases.items():
            with self.subTest(language=language):
                estimate = copy.deepcopy(ESTIMATE)
                translations = {item["id"]: item for item in case["requirements"]}
                for requirement in estimate["requirements"]:
                    translated = translations.get(requirement["id"])
                    if translated:
                        requirement["title"] = translated["title"]
                        requirement["description"] = translated["description"]
                policy = copy.deepcopy(POLICY)
                policy["output_language"] = language
                policy["locale"] = case["locale"]
                result = ve.validate_estimate(
                    estimate, policy, schema_path=None, policy_schema_path=None
                )
                self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])
                self.assertEqual(result.computed["total"], Decimal("6270.00"))

    def test_unknown_language_is_not_rejected(self) -> None:
        policy = copy.deepcopy(POLICY)
        policy["output_language"] = "sw"
        policy["locale"] = "ke-KE"
        result = ve.validate_policy(policy, schema_path=None)
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])

    def test_input_and_output_language_may_differ(self) -> None:
        case = self.cases["ja"]
        policy = copy.deepcopy(POLICY)
        policy["output_language"] = "en"
        policy["locale"] = "en-US"
        self.assertNotEqual(case["language"], policy["output_language"])
        self.assertTrue(ve.validate_policy(policy, schema_path=None).ok)

    def test_mixed_language_text_preserves_requirement_identity(self) -> None:
        case = self.cases["ja"]
        estimate = copy.deepcopy(ESTIMATE)
        requirement = estimate["requirements"][0]
        requirement["description"] = case["requirements"][0]["description"] + " (CSV export, bitte prüfen)"
        policy = copy.deepcopy(POLICY)
        result = ve.validate_estimate(estimate, policy, schema_path=None, policy_schema_path=None)
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])
        self.assertEqual(
            [item["id"] for item in estimate["requirements"]],
            EXPECTED_REQUIREMENTS,
        )
        self.assertEqual(result.computed["total"], Decimal("6270.00"))
        self.assertIn("CSV", estimate["requirements"][0]["description"])


if __name__ == "__main__":
    unittest.main()
