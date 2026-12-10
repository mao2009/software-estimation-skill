#!/usr/bin/env python3
"""Validate and recompute software estimation data with exact decimal arithmetic.

This script is deterministic and offline. It never calls an AI model, never
executes investigated content, and never writes to the files it reads.

Usage:
    python3 scripts/validate_estimate.py policy --policy policy.json
    python3 scripts/validate_estimate.py estimate --estimate estimate.json --policy policy.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterable

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"
POLICY_SCHEMA_PATH = SCHEMA_DIR / "estimation-policy.schema.json"
ESTIMATE_SCHEMA_PATH = SCHEMA_DIR / "estimate.schema.json"

DECIMAL_RE = re.compile(r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?$")
ID_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")

WORK_CATEGORIES = (
    "environment_setup",
    "code_discovery",
    "code_comprehension",
    "domain_research",
    "history_investigation",
    "data_model_understanding",
    "impact_analysis",
    "design",
    "implementation",
    "code_review",
    "unit_testing",
    "integration_testing",
    "regression_testing",
    "real_data_validation",
    "gui_report_validation",
    "documentation",
    "build",
    "deployment",
    "reuse_verification",
)

# Work that only informs the estimate does not, by itself, satisfy a requirement.
ANALYSIS_ONLY_CATEGORIES = frozenset(
    {
        "environment_setup",
        "code_discovery",
        "code_comprehension",
        "domain_research",
        "history_investigation",
        "data_model_understanding",
        "impact_analysis",
    }
)

COGNITIVE_ACTIVITIES = (
    "code_discovery",
    "code_comprehension",
    "domain_understanding",
    "historical_investigation",
    "data_model_understanding",
    "impact_analysis",
    "design_decision_making",
    "debugging",
    "verification",
)

COMPLEXITY_FACTORS = (
    "codebase_size",
    "related_code_size",
    "architecture",
    "module_dependencies",
    "cyclomatic_complexity",
    "cognitive_complexity",
    "conditional_branching",
    "nesting",
    "data_structures",
    "data_transformation",
    "state_management",
    "external_libraries",
    "side_effects",
    "testability",
    "documentation",
    "build_runtime_environment",
)

DEVELOPER_PROFILES = (
    "existing_maintainer",
    "standard_professional",
    "unfamiliar_engineer",
    "ai_assisted_engineer",
)

REQUEST_KINDS = ("maintenance", "incident", "enhancement", "undetermined")

MAINTENANCE_CLASSIFICATIONS = ("included", "chargeable", "undetermined", "not_applicable")

# ISO 4217 minor units for common currencies. A policy may override this with
# currency_minor_units; unknown currencies must be specified explicitly.
CURRENCY_MINOR_UNITS = {
    "AUD": 2, "BGN": 2, "BRL": 2, "CAD": 2, "CHF": 2, "CLP": 0, "CNY": 2,
    "CZK": 2, "DKK": 2, "EUR": 2, "GBP": 2, "HKD": 2, "HUF": 2, "IDR": 2,
    "INR": 2, "ISK": 0, "JPY": 0, "KRW": 0, "MXN": 2, "MYR": 2, "NOK": 2,
    "NZD": 2, "PHP": 2, "PLN": 2, "RON": 2, "SEK": 2, "SGD": 2, "THB": 2,
    "TRY": 2, "TWD": 2, "USD": 2, "VND": 0, "ZAR": 2,
}


@dataclass
class Issue:
    code: str
    path: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "path": self.path, "message": self.message}

    def __str__(self) -> str:
        return f"[{self.code}] {self.path}: {self.message}"


@dataclass
class Result:
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)
    computed: dict[str, Any] = field(default_factory=dict)

    def error(self, code: str, path: str, message: str) -> None:
        self.errors.append(Issue(code, path, message))

    def warn(self, code: str, path: str, message: str) -> None:
        self.warnings.append(Issue(code, path, message))

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: "Result", *, prefix: str = "") -> None:
        for issue in other.errors:
            self.errors.append(Issue(issue.code, _join(prefix, issue.path), issue.message))
        for issue in other.warnings:
            self.warnings.append(Issue(issue.code, _join(prefix, issue.path), issue.message))


def _join(prefix: str, path: str) -> str:
    if not prefix:
        return path
    if not path:
        return prefix
    return f"{prefix}.{path}"


def load_json(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle, parse_float=Decimal)


def _finite_decimal(value: Any, path: str, result: Result, *, nullable: bool = False) -> Decimal | None:
    """Convert a JSON decimal string to Decimal.

    Binary floats are rejected: JSON numbers decoded as float would reintroduce
    the rounding error this project explicitly forbids.
    """
    if value is None:
        if nullable:
            return None
        result.error("UNRESOLVED_VALUE", path, "value is unresolved (null); it is not zero")
        return None
    if isinstance(value, bool) or not isinstance(value, str):
        result.error(
            "DECIMAL_NOT_STRING",
            path,
            "hours and money must be exact decimal strings, not JSON numbers",
        )
        return None
    if not DECIMAL_RE.fullmatch(value):
        result.error("DECIMAL_FORMAT", path, f"invalid decimal string: {value!r}")
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        result.error("DECIMAL_FORMAT", path, f"invalid decimal string: {value!r}")
        return None
    if not number.is_finite():
        result.error("DECIMAL_FORMAT", path, "decimal must be finite")
        return None
    if number.adjusted() > 12:
        result.error(
            "DECIMAL_RANGE",
            path,
            "magnitude is too large for exact money/hour arithmetic",
        )
        return None
    return number


def _string(value: Any, path: str, result: Result, *, nullable: bool = False) -> str | None:
    if value is None:
        if nullable:
            return None
        result.error("MISSING_TEXT", path, "required text is missing or null")
        return None
    if not isinstance(value, str) or not value.strip():
        result.error("INVALID_TEXT", path, "expected a non-empty string")
        return None
    return value


def _object(value: Any, path: str, result: Result) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        result.error("NOT_OBJECT", path, "expected a JSON object")
        return None
    return value


def _list(value: Any, path: str, result: Result) -> list[Any] | None:
    if not isinstance(value, list):
        result.error("NOT_ARRAY", path, "expected a JSON array")
        return None
    return value


def _as_list(value: Any) -> list[Any]:
    """Return a list for iteration without raising on malformed input."""
    return value if isinstance(value, list) else []


def _require_keys(data: dict[str, Any], keys: Iterable[str], path: str, result: Result) -> None:
    for key in keys:
        if key not in data:
            result.error("MISSING_FIELD", _join(path, key), "required field is missing")


def _schema_validate(data: Any, schema_path: Path, result: Result, label: str) -> None:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        result.warn(
            "SCHEMA_CHECK_SKIPPED",
            label,
            "optional dependency 'jsonschema' is not installed; structural schema check skipped",
        )
        return
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = jsonschema.Draft202012Validator(schema)
        errors = sorted(validator.iter_errors(data), key=lambda error: list(error.path))
    except (OSError, json.JSONDecodeError, jsonschema.SchemaError) as exc:  # pragma: no cover
        result.error("SCHEMA_LOAD_ERROR", label, f"cannot load schema {schema_path}: {exc}")
        return
    for error in errors:
        location = ".".join(str(part) for part in error.path) or label
        result.error("SCHEMA", location, error.message)


# ---------------------------------------------------------------------------
# Policy
# ---------------------------------------------------------------------------


def resolve_currency_minor_units(policy: dict[str, Any], result: Result) -> int | None:
    explicit = policy.get("currency_minor_units")
    if explicit is not None:
        if isinstance(explicit, bool) or not isinstance(explicit, int) or not 0 <= explicit <= 4:
            result.error(
                "INVALID_MINOR_UNITS",
                "currency_minor_units",
                "must be an integer between 0 and 4, or null",
            )
            return None
        return explicit
    currency = policy.get("currency")
    if isinstance(currency, str) and currency in CURRENCY_MINOR_UNITS:
        return CURRENCY_MINOR_UNITS[currency]
    result.error(
        "UNKNOWN_CURRENCY_MINOR_UNITS",
        "currency_minor_units",
        f"no default minor units for currency {currency!r}; specify currency_minor_units explicitly",
    )
    return None


def validate_policy(
    policy: Any,
    *,
    draft: bool = False,
    schema_path: Path | None = POLICY_SCHEMA_PATH,
) -> Result:
    result = Result()
    if schema_path is not None:
        _schema_validate(policy, schema_path, result, "policy")
    data = _object(policy, "policy", result)
    if data is None:
        return result

    _require_keys(
        data,
        (
            "schema_version",
            "output_language",
            "locale",
            "currency",
            "hourly_rate",
            "tax_rate",
            "rounding_increment",
            "developer_profile",
            "contingency_policy",
            "maintenance_policy",
            "minimum_charge",
            "output_format",
            "customer_item_classification",
        ),
        "policy",
        result,
    )

    _string(data.get("output_language"), "output_language", result)
    _string(data.get("locale"), "locale", result)

    currency = data.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        result.error("INVALID_CURRENCY", "currency", "expected a three-letter uppercase ISO 4217 code")

    hourly_rate = _finite_decimal(data.get("hourly_rate"), "hourly_rate", result, nullable=True)
    tax_rate = _finite_decimal(data.get("tax_rate"), "tax_rate", result, nullable=True)
    increment = _finite_decimal(data.get("rounding_increment"), "rounding_increment", result, nullable=True)
    minimum_charge = _finite_decimal(
        data.get("minimum_charge"), "minimum_charge", result, nullable=True
    )

    for name, value in (
        ("hourly_rate", hourly_rate),
        ("tax_rate", tax_rate),
        ("rounding_increment", increment),
        ("minimum_charge", minimum_charge),
    ):
        if value is None:
            issue = result.warn if draft else result.error
            issue(
                "UNRESOLVED_SETTING",
                name,
                "required policy value is unresolved (null); it is not zero or a default",
            )

    if hourly_rate is not None and hourly_rate < 0:
        result.error("NEGATIVE_RATE", "hourly_rate", "hourly rate must not be negative")
    if tax_rate is not None and not (Decimal(0) <= tax_rate <= Decimal(1)):
        result.error("INVALID_TAX_RATE", "tax_rate", "tax rate must be a fraction between 0 and 1")
    if increment is not None and increment <= 0:
        result.error("INVALID_ROUNDING", "rounding_increment", "rounding increment must be positive")
    if minimum_charge is not None and minimum_charge < 0:
        result.error("NEGATIVE_MINIMUM", "minimum_charge", "minimum charge must not be negative")

    profile = data.get("developer_profile")
    if profile not in DEVELOPER_PROFILES:
        result.error("INVALID_PROFILE", "developer_profile", f"unknown profile: {profile!r}")

    multipliers = data.get("developer_profile_multipliers")
    if multipliers is not None:
        multipliers_obj = _object(multipliers, "developer_profile_multipliers", result)
        if multipliers_obj is not None:
            for key, value in multipliers_obj.items():
                if key not in DEVELOPER_PROFILES:
                    result.warn(
                        "UNKNOWN_PROFILE_MULTIPLIER",
                        f"developer_profile_multipliers.{key}",
                        "not a known developer profile",
                    )
                multiplier = _finite_decimal(
                    value, f"developer_profile_multipliers.{key}", result, nullable=False
                )
                if multiplier is not None and multiplier <= 0:
                    result.error(
                        "INVALID_MULTIPLIER",
                        f"developer_profile_multipliers.{key}",
                        "multiplier must be positive",
                    )

    contingency = data.get("contingency_policy")
    if contingency is not None:
        contingency_obj = _object(contingency, "contingency_policy", result)
        if contingency_obj is not None:
            for key in ("mode", "excluded_categories"):
                if key not in contingency_obj:
                    result.error(
                        "MISSING_FIELD",
                        f"contingency_policy.{key}",
                        "required field is missing",
                    )
            mode = contingency_obj.get("mode")
            if mode not in ("risk_based", "fixed_rate", "none"):
                result.error(
                    "INVALID_CONTINGENCY_MODE",
                    "contingency_policy.mode",
                    "expected risk_based, fixed_rate, or none",
                )
            default_rate = _finite_decimal(
                contingency_obj.get("default_rate"),
                "contingency_policy.default_rate",
                result,
                nullable=True,
            )
            min_rate = _finite_decimal(
                contingency_obj.get("min_rate"), "contingency_policy.min_rate", result, nullable=True
            )
            max_rate = _finite_decimal(
                contingency_obj.get("max_rate"), "contingency_policy.max_rate", result, nullable=True
            )
            for name, rate in (("default_rate", default_rate), ("min_rate", min_rate), ("max_rate", max_rate)):
                if rate is not None and rate < 0:
                    result.error(
                        "NEGATIVE_CONTINGENCY_RATE",
                        f"contingency_policy.{name}",
                        "contingency rate must not be negative",
                    )
            if min_rate is not None and max_rate is not None and min_rate > max_rate:
                result.error(
                    "CONTINGENCY_RANGE",
                    "contingency_policy",
                    "min_rate must not exceed max_rate",
                )
            if mode == "fixed_rate" and default_rate is None:
                issue = result.warn if draft else result.error
                issue(
                    "UNRESOLVED_CONTINGENCY_RATE",
                    "contingency_policy.default_rate",
                    "fixed_rate mode needs a default_rate",
                )
            excluded = contingency_obj.get("excluded_categories")
            if excluded is not None:
                excluded_list = _list(excluded, "contingency_policy.excluded_categories", result)
                if excluded_list is not None:
                    for index, category in enumerate(excluded_list):
                        if not isinstance(category, str) or not category:
                            result.error(
                                "INVALID_CATEGORY",
                                f"contingency_policy.excluded_categories[{index}]",
                                "expected a non-empty string",
                            )

    maintenance = data.get("maintenance_policy")
    if maintenance is not None:
        maintenance_obj = _object(maintenance, "maintenance_policy", result)
        if maintenance_obj is not None:
            enabled = maintenance_obj.get("enabled")
            if not isinstance(enabled, bool):
                result.error("INVALID_BOOLEAN", "maintenance_policy.enabled", "expected a boolean")
            included_hours = _finite_decimal(
                maintenance_obj.get("included_hours_per_request"),
                "maintenance_policy.included_hours_per_request",
                result,
                nullable=True,
            )
            if included_hours is not None and included_hours < 0:
                result.error(
                    "NEGATIVE_INCLUDED_HOURS",
                    "maintenance_policy.included_hours_per_request",
                    "included hours must not be negative",
                )
            overtime = _finite_decimal(
                maintenance_obj.get("overtime_hourly_rate"),
                "maintenance_policy.overtime_hourly_rate",
                result,
                nullable=True,
            )
            if overtime is not None and overtime < 0:
                result.error(
                    "NEGATIVE_RATE",
                    "maintenance_policy.overtime_hourly_rate",
                    "overtime rate must not be negative",
                )
            rule = maintenance_obj.get("billing_rule")
            if rule not in ("included_only", "excess_hourly", "all_hourly"):
                result.error(
                    "INVALID_BILLING_RULE",
                    "maintenance_policy.billing_rule",
                    "expected included_only, excess_hourly, or all_hourly",
                )
            classification = maintenance_obj.get("request_kind_classification")
            if classification is not None:
                classification_obj = _object(
                    classification, "maintenance_policy.request_kind_classification", result
                )
                if classification_obj is not None:
                    for kind in REQUEST_KINDS:
                        value = classification_obj.get(kind)
                        if value not in MAINTENANCE_CLASSIFICATIONS:
                            result.error(
                                "INVALID_MAINTENANCE_CLASSIFICATION",
                                f"maintenance_policy.request_kind_classification.{kind}",
                                f"expected one of {MAINTENANCE_CLASSIFICATIONS}, got {value!r}",
                            )
            if maintenance_obj.get("minimum_charge_applies_to") not in ("chargeable_only", "all"):
                result.error(
                    "INVALID_MINIMUM_CHARGE_SCOPE",
                    "maintenance_policy.minimum_charge_applies_to",
                    "expected chargeable_only or all",
                )
            if enabled and included_hours is None and rule != "all_hourly":
                issue = result.warn if draft else result.error
                issue(
                    "UNRESOLVED_INCLUDED_HOURS",
                    "maintenance_policy.included_hours_per_request",
                    "maintenance is enabled but included hours are unresolved",
                )
            if enabled and rule == "excess_hourly" and overtime is None:
                issue = result.warn if draft else result.error
                issue(
                    "UNRESOLVED_OVERTIME_RATE",
                    "maintenance_policy.overtime_hourly_rate",
                    "excess_hourly billing needs an overtime rate (or an explicit decision to use the normal rate)",
                )

    output_format = data.get("output_format")
    if output_format is not None:
        formats = _list(output_format, "output_format", result)
        if formats is not None:
            if not formats:
                result.error("EMPTY_OUTPUT_FORMAT", "output_format", "at least one format is required")
            for index, value in enumerate(formats):
                if value not in ("markdown", "json", "email"):
                    result.error(
                        "INVALID_OUTPUT_FORMAT",
                        f"output_format[{index}]",
                        f"unknown format: {value!r}",
                    )
            string_formats = [value for value in formats if isinstance(value, str)]
            if len(string_formats) != len(set(string_formats)):
                result.error(
                    "DUPLICATE_OUTPUT_FORMAT",
                    "output_format",
                    "output formats must be unique",
                )

    classification = data.get("customer_item_classification")
    if classification is not None:
        classification_obj = _object(classification, "customer_item_classification", result)
        if classification_obj is not None:
            for key in classification_obj:
                if key not in WORK_CATEGORIES:
                    result.warn(
                        "UNKNOWN_WORK_CATEGORY",
                        f"customer_item_classification.{key}",
                        "not a known work-item category",
                    )

    resolve_currency_minor_units(data, result)

    unresolved = data.get("unresolved_settings")
    if unresolved is not None:
        unresolved_list = _list(unresolved, "unresolved_settings", result)
        if unresolved_list:
            for index, value in enumerate(unresolved_list):
                _string(value, f"unresolved_settings[{index}]", result)
            issue = result.warn if draft else result.error
            issue(
                "UNRESOLVED_SETTINGS",
                "unresolved_settings",
                f"{len(unresolved_list)} policy setting(s) remain unresolved",
            )

    return result


# ---------------------------------------------------------------------------
# Estimate
# ---------------------------------------------------------------------------


def round_hours_up(hours: Decimal, increment: Decimal) -> Decimal:
    """Round billable hours up to the policy increment."""
    if increment <= 0:
        raise ValueError("rounding increment must be positive")
    return (hours / increment).to_integral_value(rounding=ROUND_CEILING) * increment


def quantize_money(amount: Decimal, minor_units: int) -> Decimal:
    """Quantize money to the currency's minor units using half-up rounding."""
    quantum = Decimal(1).scaleb(-minor_units)
    return amount.quantize(quantum, rounding=ROUND_HALF_UP)


def _sum_decimals(values: Iterable[Decimal]) -> Decimal:
    total = Decimal(0)
    for value in values:
        total += value
    return total


def _id_map(items: list[Any], path: str, result: Result) -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        item_path = f"{path}[{index}]"
        obj = _object(item, item_path, result)
        if obj is None:
            continue
        item_id = obj.get("id")
        if not isinstance(item_id, str) or not item_id:
            result.error("MISSING_ID", f"{item_path}.id", "every item needs a non-empty string id")
            continue
        if not ID_RE.fullmatch(item_id):
            result.error(
                "INVALID_ID_FORMAT",
                f"{item_path}.id",
                "expected uppercase letters, digits, and hyphens, starting with a letter",
            )
        if item_id in mapping:
            result.error("DUPLICATE_ID", f"{item_path}.id", f"duplicate id: {item_id}")
            continue
        mapping[item_id] = obj
    return mapping


def _check_refs(refs: Any, known: dict[str, Any], path: str, result: Result) -> None:
    if refs is None:
        return
    ref_list = _list(refs, path, result)
    if ref_list is None:
        return
    seen: set[str] = set()
    for index, ref in enumerate(ref_list):
        if not isinstance(ref, str):
            result.error("INVALID_REFERENCE", f"{path}[{index}]", "reference must be a string id")
            continue
        if ref in seen:
            result.error("DUPLICATE_REFERENCE", f"{path}[{index}]", f"duplicate reference: {ref}")
        seen.add(ref)
        if ref not in known:
            result.error("UNKNOWN_REFERENCE", f"{path}[{index}]", f"unknown id: {ref}")


def _register_global_ids(collections: dict[str, dict[str, Any]], result: Result) -> None:
    seen: dict[str, str] = {}
    for collection, mapping in collections.items():
        for item_id in mapping:
            if item_id in seen:
                result.error(
                    "DUPLICATE_ID",
                    f"{collection}.{item_id}",
                    f"id {item_id} is already used in {seen[item_id]}",
                )
            else:
                seen[item_id] = collection


def _compute_maintenance(
    policy: dict[str, Any],
    request_kind: str,
    rounded_hours: Decimal,
    result: Result,
) -> dict[str, Any]:
    maintenance = policy.get("maintenance_policy")
    if not isinstance(maintenance, dict):
        maintenance = {}
    enabled = maintenance.get("enabled", False)
    hourly_rate = _policy_decimal(policy, "hourly_rate")
    if not enabled:
        classification = "not_applicable"
        included = Decimal(0)
        chargeable = rounded_hours
        applicable_rate = hourly_rate
    else:
        classification_map = maintenance.get("request_kind_classification")
        if not isinstance(classification_map, dict):
            classification_map = {}
        classification = classification_map.get(request_kind)
        if classification not in MAINTENANCE_CLASSIFICATIONS:
            result.error(
                "UNRESOLVED_MAINTENANCE",
                "maintenance_decision.request_kind",
                f"no classification for request kind {request_kind!r}",
            )
            return {}
        included_hours = _policy_decimal(maintenance, "included_hours_per_request")
        rule = maintenance.get("billing_rule")
        overtime = _policy_decimal(maintenance, "overtime_hourly_rate")
        if classification == "included" and included_hours is None:
            result.warn(
                "UNRESOLVED_INCLUDED_HOURS",
                "maintenance_policy.included_hours_per_request",
                "included hours are unresolved; the included amount cannot be verified",
            )
        if classification == "included":
            included = min(rounded_hours, included_hours) if included_hours is not None else Decimal(0)
            if rule == "included_only":
                chargeable = Decimal(0)
                applicable_rate = hourly_rate
            elif rule == "excess_hourly":
                chargeable = rounded_hours - included
                if overtime is None:
                    result.warn(
                        "OVERTIME_RATE_FALLBACK",
                        "maintenance_policy.overtime_hourly_rate",
                        "no overtime rate is configured; excess hours use the normal hourly rate",
                    )
                applicable_rate = overtime if overtime is not None else hourly_rate
            else:  # all_hourly
                chargeable = rounded_hours
                applicable_rate = hourly_rate
        elif classification == "chargeable":
            included = Decimal(0)
            chargeable = rounded_hours
            applicable_rate = hourly_rate
        elif classification == "not_applicable":
            included = Decimal(0)
            chargeable = rounded_hours
            applicable_rate = hourly_rate
        else:  # undetermined
            included = Decimal(0)
            chargeable = None
            applicable_rate = None
    return {
        "classification": classification,
        "included_hours": included,
        "chargeable_hours": chargeable,
        "applicable_hourly_rate": applicable_rate,
    }


def _policy_decimal(data: dict[str, Any], key: str) -> Decimal | None:
    value = data.get(key)
    if value is None:
        return None
    if isinstance(value, str) and DECIMAL_RE.fullmatch(value):
        number = Decimal(value)
        if number.adjusted() > 12:
            return None
        return number
    return None


def _compute_pricing(
    policy: dict[str, Any],
    request_kind: str,
    total_hours: Decimal,
    minor_units: int,
    result: Result,
) -> dict[str, Any]:
    increment = _policy_decimal(policy, "rounding_increment")
    hourly_rate = _policy_decimal(policy, "hourly_rate")
    tax_rate = _policy_decimal(policy, "tax_rate")
    if increment is None or hourly_rate is None or tax_rate is None:
        result.error(
            "UNRESOLVED_POLICY",
            "policy",
            "hourly_rate, tax_rate, and rounding_increment must be resolved before pricing",
        )
        return {}
    if increment <= 0:
        result.error(
            "INVALID_ROUNDING",
            "rounding_increment",
            "rounding increment must be positive",
        )
        return {}

    rounded = round_hours_up(total_hours, increment)
    gross = quantize_money(rounded * hourly_rate, minor_units)
    unrounded_amount = quantize_money(total_hours * hourly_rate, minor_units)
    maintenance = _compute_maintenance(policy, request_kind, rounded, result)
    if not maintenance:
        return {
            "rounded_hours": rounded,
            "gross_amount": gross,
            "unrounded_amount": unrounded_amount,
        }

    chargeable = maintenance["chargeable_hours"]
    applicable_rate = maintenance["applicable_hourly_rate"]
    minimum_charge = _policy_decimal(policy, "minimum_charge")
    maintenance_policy = policy.get("maintenance_policy")
    if not isinstance(maintenance_policy, dict):
        maintenance_policy = {}
    minimum_scope = maintenance_policy.get("minimum_charge_applies_to")
    applied = False

    if chargeable is None or applicable_rate is None:
        subtotal_raw = None
    else:
        subtotal_raw = chargeable * applicable_rate
        charge_applies = (
            maintenance["classification"] == "chargeable"
            or (maintenance["classification"] == "included" and chargeable > 0)
            or maintenance["classification"] == "not_applicable"
        )
        if minimum_charge is not None and subtotal_raw < minimum_charge:
            if minimum_scope == "all" or charge_applies:
                subtotal_raw = minimum_charge
                applied = True

    subtotal = quantize_money(subtotal_raw, minor_units) if subtotal_raw is not None else None
    tax = quantize_money(subtotal * tax_rate, minor_units) if subtotal is not None else None
    total = subtotal + tax if subtotal is not None and tax is not None else None

    return {
        "rounded_hours": rounded,
        "gross_amount": gross,
        "unrounded_amount": unrounded_amount,
        "maintenance_classification": maintenance["classification"],
        "included_hours": maintenance["included_hours"],
        "chargeable_hours": chargeable,
        "applicable_hourly_rate": applicable_rate,
        "minimum_charge_applied": applied,
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
    }


def _compare(
    declared: Decimal | None,
    computed: Decimal | None,
    path: str,
    result: Result,
    *,
    code: str,
) -> None:
    if declared is None or computed is None:
        return
    if declared != computed:
        result.error(code, path, f"declared {declared} does not match computed {computed}")


def _compare_required(
    declared: Decimal | None,
    computed: Decimal | None,
    path: str,
    result: Result,
    *,
    code: str,
    is_final: bool,
) -> None:
    """Compare a value that must be present in a final estimate."""
    if declared is None:
        issue = result.error if is_final else result.warn
        issue("UNRESOLVED_TOTAL", path, "value is unresolved; it is not treated as zero")
        return
    _compare(declared, computed, path, result, code=code)


def _check_unresolved_question_refs(
    questions: dict[str, dict[str, Any]], requirements: dict[str, Any], result: Result
) -> None:
    referenced: set[str] = set()
    for question_id, question in questions.items():
        refs = question.get("related_requirements")
        if isinstance(refs, list):
            referenced.update(ref for ref in refs if isinstance(ref, str))
        _check_refs(refs, requirements, f"unresolved_questions.{question_id}.related_requirements", result)
    for requirement_id, requirement in requirements.items():
        if requirement.get("status") == "unresolved" and requirement_id not in referenced:
            result.error(
                "UNRESOLVED_REQUIREMENT_NOT_RAISED",
                f"requirements.{requirement_id}",
                "unresolved requirement is not linked to any unresolved question",
            )


def validate_estimate(
    estimate: Any,
    policy: Any,
    *,
    schema_path: Path | None = ESTIMATE_SCHEMA_PATH,
    policy_schema_path: Path | None = POLICY_SCHEMA_PATH,
) -> Result:
    result = Result()
    if schema_path is not None:
        _schema_validate(estimate, schema_path, result, "estimate")
    data = _object(estimate, "estimate", result)
    if data is None:
        return result
    policy_obj = _object(policy, "policy", result)
    if policy_obj is None:
        return result
    raw_contingency = policy_obj.get("contingency_policy")
    contingency_policy = raw_contingency if isinstance(raw_contingency, dict) else {}
    raw_multipliers = policy_obj.get("developer_profile_multipliers")
    profile_multipliers = raw_multipliers if isinstance(raw_multipliers, dict) else {}

    status = data.get("status")
    is_final = status == "final"
    if status not in ("draft", "final"):
        result.error("INVALID_STATUS", "status", "expected draft or final")

    policy_result = validate_policy(policy_obj, draft=not is_final, schema_path=policy_schema_path)
    result.extend(policy_result, prefix="policy")

    _require_keys(
        data,
        (
            "schema_version",
            "estimate_id",
            "case_id",
            "status",
            "input_language",
            "output_language",
            "locale",
            "developer_profile",
            "requirements",
            "scope",
            "exclusions",
            "assumptions",
            "evidence",
            "complexity_assessment",
            "cognitive_effort",
            "work_items",
            "developer_profiles",
            "base_effort",
            "contingency",
            "total_effort",
            "billing",
            "hourly_rate",
            "currency",
            "currency_minor_units",
            "tax_rate",
            "subtotal",
            "tax",
            "total",
            "maintenance_decision",
            "confidence",
            "unresolved_questions",
        ),
        "estimate",
        result,
    )

    if data.get("schema_version") != "1.0.0":
        result.error("INVALID_SCHEMA_VERSION", "schema_version", "expected 1.0.0")
    estimate_id = _string(data.get("estimate_id"), "estimate_id", result)
    if estimate_id is not None and not ID_RE.fullmatch(estimate_id):
        result.error(
            "INVALID_ID_FORMAT",
            "estimate_id",
            "expected uppercase letters, digits, and hyphens, starting with a letter",
        )
    _string(data.get("case_id"), "case_id", result)
    for key in ("input_language", "output_language", "locale"):
        _string(data.get(key), key, result)

    # --- collections and IDs -------------------------------------------------
    requirements_list = _list(data.get("requirements"), "requirements", result) or []
    scope_list = _list(data.get("scope"), "scope", result) or []
    exclusions_list = _list(data.get("exclusions"), "exclusions", result) or []
    assumptions_list = _list(data.get("assumptions"), "assumptions", result) or []
    evidence_list = _list(data.get("evidence"), "evidence", result) or []
    work_items_list = _list(data.get("work_items"), "work_items", result) or []
    profile_list = _list(data.get("developer_profiles"), "developer_profiles", result) or []
    questions_list = _list(data.get("unresolved_questions"), "unresolved_questions", result) or []

    requirements = _id_map(requirements_list, "requirements", result)
    scope = _id_map(scope_list, "scope", result)
    exclusions = _id_map(exclusions_list, "exclusions", result)
    assumptions = _id_map(assumptions_list, "assumptions", result)
    evidence = _id_map(evidence_list, "evidence", result)
    work_items = _id_map(work_items_list, "work_items", result)
    profiles = _id_map(profile_list, "developer_profiles", result)
    questions = _id_map(questions_list, "unresolved_questions", result)

    complexity = _object(data.get("complexity_assessment"), "complexity_assessment", result) or {}
    measures_list = _list(complexity.get("measures"), "complexity_assessment.measures", result) or []
    measures = _id_map(measures_list, "complexity_assessment.measures", result)

    cognitive = _object(data.get("cognitive_effort"), "cognitive_effort", result) or {}
    activities_list = _list(cognitive.get("activities"), "cognitive_effort.activities", result) or []
    activities = _id_map(activities_list, "cognitive_effort.activities", result)

    contingency_obj = _object(data.get("contingency"), "contingency", result) or {}
    risks_list = _list(contingency_obj.get("risk_factors"), "contingency.risk_factors", result) or []
    risks = _id_map(risks_list, "contingency.risk_factors", result)

    _register_global_ids(
        {
            "requirements": requirements,
            "scope": scope,
            "exclusions": exclusions,
            "assumptions": assumptions,
            "evidence": evidence,
            "complexity_assessment.measures": measures,
            "cognitive_effort.activities": activities,
            "work_items": work_items,
            "developer_profiles": profiles,
            "contingency.risk_factors": risks,
            "unresolved_questions": questions,
        },
        result,
    )

    # --- requirement, scope, exclusion integrity -----------------------------
    for requirement_id, requirement in requirements.items():
        path = f"requirements.{requirement_id}"
        _string(requirement.get("title"), f"{path}.title", result)
        if requirement.get("status") not in ("confirmed", "provisional", "unresolved"):
            result.error("INVALID_REQUIREMENT_STATUS", f"{path}.status", "unknown requirement status")
        if "description" in requirement:
            _string(requirement.get("description"), f"{path}.description", result)
        criteria = _list(requirement.get("acceptance_criteria"), f"{path}.acceptance_criteria", result)
        if criteria is not None:
            for index, criterion in enumerate(criteria):
                _string(criterion, f"{path}.acceptance_criteria[{index}]", result)
        if criteria is not None and not criteria:
            result.warn(
                "NO_ACCEPTANCE_CRITERIA",
                f"{path}.acceptance_criteria",
                "no acceptance criteria recorded",
            )

    for scope_id, item in scope.items():
        path = f"scope.{scope_id}"
        _check_refs(item.get("requirement_ids"), requirements, f"{path}.requirement_ids", result)
        _string(item.get("description"), f"{path}.description", result)
        if item.get("action") not in (
            "new",
            "change",
            "reuse_no_change",
            "config_only",
            "operation_only",
            "investigation_only",
        ):
            result.error("INVALID_SCOPE_ACTION", f"{path}.action", "unknown scope action")

    for exclusion_id, item in exclusions.items():
        path = f"exclusions.{exclusion_id}"
        _check_refs(item.get("requirement_ids"), requirements, f"{path}.requirement_ids", result)
        _string(item.get("description"), f"{path}.description", result)
        _string(item.get("rationale"), f"{path}.rationale", result)

    for assumption_id, item in assumptions.items():
        path = f"assumptions.{assumption_id}"
        _string(item.get("description"), f"{path}.description", result)
        _string(item.get("impact_if_false"), f"{path}.impact_if_false", result)
        if "validated" in item and not isinstance(item.get("validated"), bool):
            result.error("INVALID_BOOLEAN", f"{path}.validated", "validated must be a boolean")

    # --- evidence ------------------------------------------------------------
    for evidence_id, item in evidence.items():
        path = f"evidence.{evidence_id}"
        if item.get("kind") not in ("code", "runtime", "document", "history", "test", "expert_judgement"):
            result.error("INVALID_EVIDENCE_KIND", f"{path}.kind", "unknown evidence kind")
        if not isinstance(item.get("verified"), bool):
            result.error("INVALID_BOOLEAN", f"{path}.verified", "verified must be a boolean")
        _string(item.get("reference"), f"{path}.reference", result)
        _string(item.get("summary"), f"{path}.summary", result)
        if "level" in item and item.get("level") not in ("measured", "estimated", "qualitative"):
            result.error("INVALID_EVIDENCE_LEVEL", f"{path}.level", "unknown evidence level")

    for measure_id, measure in measures.items():
        path = f"complexity_assessment.measures.{measure_id}"
        if measure.get("factor") not in COMPLEXITY_FACTORS:
            result.error("INVALID_COMPLEXITY_FACTOR", f"{path}.factor", "unknown complexity factor")
        if measure.get("kind") not in ("measured", "estimated", "qualitative"):
            result.error("INVALID_EVIDENCE_LEVEL", f"{path}.kind", "unknown evidence level")
        _string(measure.get("rationale"), f"{path}.rationale", result)
        if "value" in measure:
            _string(measure.get("value"), f"{path}.value", result)
        _check_refs(measure.get("evidence_ids"), evidence, f"{path}.evidence_ids", result)
        if measure.get("kind") == "measured":
            for ref in _as_list(measure.get("evidence_ids")):
                if isinstance(ref, str) and ref in evidence and not evidence[ref].get("verified"):
                    result.warn(
                        "UNVERIFIED_MEASUREMENT",
                        f"{path}.evidence_ids",
                        f"measured value cites unverified evidence {ref}",
                    )

    # --- cognitive effort ----------------------------------------------------
    cognitive_total = Decimal(0)
    cognitive_unresolved = False
    for activity_id, activity in activities.items():
        path = f"cognitive_effort.activities.{activity_id}"
        if activity.get("activity") not in COGNITIVE_ACTIVITIES:
            result.error("INVALID_COGNITIVE_ACTIVITY", f"{path}.activity", "unknown cognitive activity")
        _string(activity.get("driver"), f"{path}.driver", result)
        _string(activity.get("rationale"), f"{path}.rationale", result)
        hours = _finite_decimal(activity.get("hours"), f"{path}.hours", result, nullable=True)
        if hours is None:
            cognitive_unresolved = True
            issue = result.warn if not is_final else result.error
            issue("UNRESOLVED_HOURS", f"{path}.hours", "cognitive hours are unresolved")
        else:
            if hours < 0:
                result.error("NEGATIVE_HOURS", f"{path}.hours", "cognitive hours must not be negative")
            cognitive_total += hours
        _check_refs(activity.get("evidence_ids"), evidence, f"{path}.evidence_ids", result)
        _check_refs(
            activity.get("related_requirements"), requirements, f"{path}.related_requirements", result
        )
    declared_cognitive = _finite_decimal(
        cognitive.get("total_hours"), "cognitive_effort.total_hours", result, nullable=True
    )
    if declared_cognitive is not None and declared_cognitive < 0:
        result.error(
            "NEGATIVE_HOURS",
            "cognitive_effort.total_hours",
            "cognitive total must not be negative",
        )
    if cognitive_unresolved:
        result.warn(
            "TOTALS_INCOMPLETE",
            "cognitive_effort",
            "cognitive total cannot be verified while hours are unresolved",
        )
        _compare_required(
            declared_cognitive,
            None,
            "cognitive_effort.total_hours",
            result,
            code="COGNITIVE_TOTAL_MISMATCH",
            is_final=is_final,
        )
    else:
        _compare_required(
            declared_cognitive,
            cognitive_total,
            "cognitive_effort.total_hours",
            result,
            code="COGNITIVE_TOTAL_MISMATCH",
            is_final=is_final,
        )

    # --- work items ----------------------------------------------------------
    base_sum = Decimal(0)
    contingency_sum = Decimal(0)
    category_sums: dict[str, Decimal] = {}
    unresolved_hours = False
    for item_id, item in work_items.items():
        path = f"work_items.{item_id}"
        category = item.get("category")
        if category not in WORK_CATEGORIES:
            result.error("INVALID_WORK_CATEGORY", f"{path}.category", f"unknown category: {category!r}")
        _string(item.get("title"), f"{path}.title", result)
        _string(item.get("rationale"), f"{path}.rationale", result)
        _check_refs(
            item.get("related_requirements"), requirements, f"{path}.related_requirements", result
        )
        _check_refs(item.get("evidence_ids"), evidence, f"{path}.evidence_ids", result)
        if "developer_profile" in item and item.get("developer_profile") not in DEVELOPER_PROFILES:
            result.error("INVALID_PROFILE", f"{path}.developer_profile", "unknown profile")
        if "reuse_of" in item:
            reuse_of = _string(item.get("reuse_of"), f"{path}.reuse_of", result)
            if reuse_of is not None and not ID_RE.fullmatch(reuse_of):
                result.error("INVALID_ID_FORMAT", f"{path}.reuse_of", "invalid id format")

        base = _finite_decimal(item.get("base_hours"), f"{path}.base_hours", result, nullable=True)
        contingency_hours = _finite_decimal(
            item.get("contingency_hours"), f"{path}.contingency_hours", result, nullable=True
        )
        if base is None or contingency_hours is None:
            unresolved_hours = True
            if not item.get("unresolved_reason"):
                result.error(
                    "MISSING_UNRESOLVED_REASON",
                    path,
                    "null hours require an unresolved_reason; null is never treated as zero",
                )
            issue = result.warn if not is_final else result.error
            issue("UNRESOLVED_HOURS", path, "hours are unresolved")
        else:
            if base < 0 or contingency_hours < 0:
                result.error("NEGATIVE_HOURS", path, "hours must not be negative")
            base_sum += base
            contingency_sum += contingency_hours
            if isinstance(category, str):
                category_sums[category] = category_sums.get(category, Decimal(0)) + base
        if category == "reuse_verification" and not item.get("reuse_of"):
            result.warn(
                "REUSE_WITHOUT_REFERENCE",
                path,
                "reuse verification should reference the reused evidence or artifact via reuse_of",
            )

    # --- base effort ---------------------------------------------------------
    base_effort = _object(data.get("base_effort"), "base_effort", result) or {}
    declared_base = _finite_decimal(base_effort.get("hours"), "base_effort.hours", result, nullable=True)
    if unresolved_hours:
        result.warn(
            "TOTALS_INCOMPLETE",
            "work_items",
            "totals cannot be verified while hours are unresolved; they are not treated as zero",
        )
    else:
        _compare_required(
            declared_base,
            base_sum,
            "base_effort.hours",
            result,
            code="BASE_TOTAL_MISMATCH",
            is_final=is_final,
        )
    by_category = _object(base_effort.get("by_category"), "base_effort.by_category", result) or {}
    by_category_sum = Decimal(0)
    for category, value in by_category.items():
        path = f"base_effort.by_category.{category}"
        if category not in WORK_CATEGORIES:
            result.error("UNKNOWN_WORK_CATEGORY", path, "not a known work-item category")
        hours = _finite_decimal(value, path, result, nullable=False)
        if hours is not None:
            by_category_sum += hours
            if not unresolved_hours:
                expected = category_sums.get(category, Decimal(0))
                _compare(hours, expected, path, result, code="CATEGORY_TOTAL_MISMATCH")
    if not unresolved_hours:
        _compare(by_category_sum, base_sum, "base_effort.by_category", result, code="BASE_TOTAL_MISMATCH")
        for category, hours in category_sums.items():
            if category not in by_category and hours != 0:
                result.error(
                    "MISSING_CATEGORY_TOTAL",
                    f"base_effort.by_category.{category}",
                    f"work items contain {hours} hours in this category but it is missing from by_category",
                )

    # --- contingency ---------------------------------------------------------
    risk_sum = Decimal(0)
    excluded_categories = {
        category
        for category in _as_list(contingency_policy.get("excluded_categories"))
        if isinstance(category, str)
    }
    work_item_ids = set(work_items)
    for risk_id, risk in risks.items():
        path = f"contingency.risk_factors.{risk_id}"
        _string(risk.get("risk"), f"{path}.risk", result)
        _string(risk.get("category"), f"{path}.category", result)
        _string(risk.get("rationale"), f"{path}.rationale", result)
        hours = _finite_decimal(risk.get("additional_hours"), f"{path}.additional_hours", result, nullable=False)
        if hours is not None:
            if hours < 0:
                result.error("NEGATIVE_HOURS", f"{path}.additional_hours", "hours must not be negative")
            risk_sum += hours
        if risk.get("severity") not in ("low", "medium", "high", "critical"):
            result.error("INVALID_SEVERITY", f"{path}.severity", "unknown severity")
        category = risk.get("category")
        if isinstance(category, str) and category in excluded_categories:
            result.error(
                "DOUBLE_COUNTING",
                f"{path}.category",
                f"{category} is base effort and must not be charged as contingency",
            )
        _check_refs(risk.get("related_requirements"), requirements, f"{path}.related_requirements", result)
        _check_refs(risk.get("related_work_items"), work_items, f"{path}.related_work_items", result)
        related = _as_list(risk.get("related_work_items"))
        if isinstance(related, list) and any(ref in work_item_ids for ref in related):
            if not risk.get("overlap_justification"):
                result.warn(
                    "POSSIBLE_DOUBLE_COUNTING",
                    path,
                    "risk overlaps base work items without an overlap_justification",
                )
    declared_contingency = _finite_decimal(
        contingency_obj.get("hours"), "contingency.hours", result, nullable=True
    )
    if not unresolved_hours:
        _compare_required(
            declared_contingency,
            risk_sum,
            "contingency.hours",
            result,
            code="CONTINGENCY_TOTAL_MISMATCH",
            is_final=is_final,
        )
        _compare(
            contingency_sum,
            risk_sum,
            "contingency.risk_factors",
            result,
            code="CONTINGENCY_ALLOCATION_MISMATCH",
        )
        if contingency_policy.get("mode") == "none" and risk_sum != 0:
            result.error(
                "CONTINGENCY_NOT_ALLOWED",
                "contingency.hours",
                "the policy disables contingency but risk hours were added",
            )
        if base_sum > 0:
            rate = risk_sum / base_sum
            max_rate = _policy_decimal(contingency_policy, "max_rate")
            min_rate = _policy_decimal(contingency_policy, "min_rate")
            if max_rate is not None and rate > max_rate:
                result.error(
                    "CONTINGENCY_RATE_EXCEEDED",
                    "contingency.hours",
                    f"buffer rate {rate:.4f} exceeds policy max_rate {max_rate}",
                )
            if min_rate is not None and rate < min_rate:
                result.warn(
                    "CONTINGENCY_BELOW_MIN",
                    "contingency.hours",
                    f"buffer rate {rate:.4f} is below policy min_rate {min_rate}",
                )
            if contingency_policy.get("mode") == "fixed_rate":
                fixed_rate = _policy_decimal(contingency_policy, "default_rate")
                if fixed_rate is None:
                    result.error(
                        "UNRESOLVED_CONTINGENCY_RATE",
                        "contingency.hours",
                        "fixed_rate mode needs a default_rate",
                    )
                else:
                    expected = (base_sum * fixed_rate).quantize(
                        Decimal("0.01"), rounding=ROUND_HALF_UP
                    )
                    if risk_sum != expected:
                        result.error(
                            "CONTINGENCY_FIXED_RATE_MISMATCH",
                            "contingency.hours",
                            f"fixed_rate mode expects {expected} but risk factors total {risk_sum}",
                        )

    # --- total effort --------------------------------------------------------
    total_effort = _object(data.get("total_effort"), "total_effort", result) or {}
    declared_total_hours = _finite_decimal(
        total_effort.get("hours"), "total_effort.hours", result, nullable=True
    )
    computed_total = base_sum + contingency_sum
    if not unresolved_hours:
        _compare_required(
            declared_total_hours,
            computed_total,
            "total_effort.hours",
            result,
            code="TOTAL_EFFORT_MISMATCH",
            is_final=is_final,
        )

    # --- requirement coverage ------------------------------------------------
    covered: set[str] = set()
    reuse_covered: set[str] = set()
    for item in work_items.values():
        category = item.get("category")
        for ref in _as_list(item.get("related_requirements")):
            if isinstance(ref, str) and category not in ANALYSIS_ONLY_CATEGORIES:
                covered.add(ref)
        if category == "reuse_verification":
            for ref in _as_list(item.get("related_requirements")):
                if isinstance(ref, str):
                    reuse_covered.add(ref)
    for work_item_id, work_item in work_items.items():
        if work_item.get("category") != "implementation":
            continue
        for ref in _as_list(work_item.get("related_requirements")):
            if ref in reuse_covered:
                result.error(
                    "IMPLEMENTATION_FOR_REUSED_FEATURE",
                    f"work_items.{work_item_id}",
                    f"new implementation counted for reused requirement {ref}",
                )
    for scope_id, item in scope.items():
        action = item.get("action")
        refs = [ref for ref in _as_list(item.get("requirement_ids")) if isinstance(ref, str)]
        if action in ("reuse_no_change", "config_only", "operation_only", "investigation_only"):
            covered.update(refs)
        if action == "reuse_no_change":
            for ref in refs:
                if ref not in reuse_covered:
                    result.error(
                        "MISSING_REUSE_VERIFICATION",
                        f"scope.{scope_id}",
                        f"reuse_no_change requirement {ref} has no reuse_verification work item",
                    )
    excluded_requirements: set[str] = set()
    for exclusion in exclusions.values():
        for ref in _as_list(exclusion.get("requirement_ids")):
            if isinstance(ref, str):
                excluded_requirements.add(ref)
    for requirement_id, requirement in requirements.items():
        if requirement_id in covered or requirement_id in excluded_requirements:
            continue
        if requirement.get("status") == "unresolved":
            result.warn(
                "UNCOVERED_REQUIREMENT",
                f"requirements.{requirement_id}",
                "unresolved requirement is not covered by scope or work items",
            )
        else:
            result.error(
                "MISSING_REQUIREMENT_COVERAGE",
                f"requirements.{requirement_id}",
                "requirement is neither covered by work items/scope nor explicitly excluded",
            )

    # --- developer profiles --------------------------------------------------
    selected_profile = data.get("developer_profile")
    if selected_profile not in DEVELOPER_PROFILES:
        result.error("INVALID_PROFILE", "developer_profile", f"unknown profile: {selected_profile!r}")
    profile_names = {
        entry.get("profile")
        for entry in profiles.values()
        if isinstance(entry.get("profile"), str)
    }
    if selected_profile not in profile_names:
        result.error(
            "MISSING_PROFILE_ENTRY",
            "developer_profiles",
            f"selected profile {selected_profile!r} has no entry",
        )
    policy_multipliers = profile_multipliers
    for profile_id, entry in profiles.items():
        path = f"developer_profiles.{profile_id}"
        if entry.get("profile") not in DEVELOPER_PROFILES:
            result.error("INVALID_PROFILE", f"{path}.profile", "unknown profile")
        _string(entry.get("rationale"), f"{path}.rationale", result)
        multiplier = _finite_decimal(entry.get("multiplier"), f"{path}.multiplier", result, nullable=False)
        if multiplier is not None and multiplier <= 0:
            result.error("INVALID_MULTIPLIER", f"{path}.multiplier", "multiplier must be positive")
        profile_name = entry.get("profile")
        policy_multiplier = (
            policy_multipliers.get(profile_name) if isinstance(profile_name, str) else None
        )
        if multiplier is not None and isinstance(policy_multiplier, str) and DECIMAL_RE.fullmatch(policy_multiplier):
            if multiplier != Decimal(policy_multiplier):
                result.warn(
                    "PROFILE_MULTIPLIER_MISMATCH",
                    f"{path}.multiplier",
                    f"differs from policy value {policy_multiplier}",
                )

    # --- unresolved questions ------------------------------------------------
    for question_id, question in questions.items():
        path = f"unresolved_questions.{question_id}"
        _string(question.get("question"), f"{path}.question", result)
        _string(question.get("owner"), f"{path}.owner", result)
        _string(question.get("impact"), f"{path}.impact", result)
        if not isinstance(question.get("blocking"), bool):
            result.error("INVALID_BOOLEAN", f"{path}.blocking", "blocking must be a boolean")
    _check_unresolved_question_refs(questions, requirements, result)
    blocking = [
        question_id
        for question_id, question in questions.items()
        if question.get("blocking") is True
    ]
    if blocking and is_final:
        result.error(
            "BLOCKING_UNRESOLVED",
            "unresolved_questions",
            f"final estimate has blocking questions: {', '.join(sorted(blocking))}",
        )

    # --- pricing -------------------------------------------------------------
    policy_rate = _policy_decimal(policy_obj, "hourly_rate")
    policy_tax = _policy_decimal(policy_obj, "tax_rate")
    policy_increment = _policy_decimal(policy_obj, "rounding_increment")
    minor_units = resolve_currency_minor_units(policy_obj, result)

    declared_rate = _finite_decimal(data.get("hourly_rate"), "hourly_rate", result, nullable=True)
    declared_tax = _finite_decimal(data.get("tax_rate"), "tax_rate", result, nullable=True)
    declared_currency = data.get("currency")
    declared_minor = data.get("currency_minor_units")
    if declared_currency != policy_obj.get("currency"):
        result.error(
            "CURRENCY_MISMATCH",
            "currency",
            f"estimate uses {declared_currency!r} but policy uses {policy_obj.get('currency')!r}",
        )
    if minor_units is not None and declared_minor != minor_units:
        if declared_minor is None and not is_final:
            result.warn(
                "UNRESOLVED_PRICE",
                "currency_minor_units",
                "currency minor units are unresolved in this draft",
            )
        else:
            result.error(
                "MINOR_UNITS_MISMATCH",
                "currency_minor_units",
                f"estimate uses {declared_minor!r} but policy resolves to {minor_units}",
            )
    _compare_required(
        declared_rate, policy_rate, "hourly_rate", result, code="RATE_MISMATCH", is_final=is_final
    )
    _compare_required(
        declared_tax, policy_tax, "tax_rate", result, code="TAX_RATE_MISMATCH", is_final=is_final
    )
    if data.get("developer_profile") != policy_obj.get("developer_profile"):
        result.warn(
            "PROFILE_DIFFERS_FROM_POLICY",
            "developer_profile",
            "estimate profile differs from the policy default",
        )

    billing = _object(data.get("billing"), "billing", result) or {}
    declared_increment = _finite_decimal(
        billing.get("rounding_increment"), "billing.rounding_increment", result, nullable=True
    )
    _compare_required(
        declared_increment,
        policy_increment,
        "billing.rounding_increment",
        result,
        code="ROUNDING_MISMATCH",
        is_final=is_final,
    )

    maintenance_decision = _object(data.get("maintenance_decision"), "maintenance_decision", result) or {}
    _string(maintenance_decision.get("rationale"), "maintenance_decision.rationale", result)
    request_kind = maintenance_decision.get("request_kind")
    if request_kind not in REQUEST_KINDS:
        result.error(
            "INVALID_REQUEST_KIND",
            "maintenance_decision.request_kind",
            f"expected one of {REQUEST_KINDS}",
        )

    can_price = (
        not unresolved_hours
        and minor_units is not None
        and policy_rate is not None
        and policy_tax is not None
        and policy_increment is not None
        and request_kind in REQUEST_KINDS
    )
    if can_price:
        computed = _compute_pricing(policy_obj, request_kind, computed_total, minor_units, result)
        result.computed.update(computed)
        if computed.get("subtotal") is None:
            issue = result.error if is_final else result.warn
            issue(
                "UNRESOLVED_MAINTENANCE",
                "maintenance_decision",
                "maintenance classification leaves the price undetermined",
            )

        declared_rounded = _finite_decimal(
            billing.get("rounded_hours"), "billing.rounded_hours", result, nullable=True
        )
        declared_gross = _finite_decimal(
            billing.get("gross_amount"), "billing.gross_amount", result, nullable=True
        )
        _compare_required(
            declared_rounded,
            computed.get("rounded_hours"),
            "billing.rounded_hours",
            result,
            code="ROUNDING_MISMATCH",
            is_final=is_final,
        )
        _compare_required(
            declared_gross,
            computed.get("gross_amount"),
            "billing.gross_amount",
            result,
            code="GROSS_AMOUNT_MISMATCH",
            is_final=is_final,
        )

        if billing.get("minimum_charge_applied") is not computed.get("minimum_charge_applied"):
            result.error(
                "MINIMUM_CHARGE_FLAG_MISMATCH",
                "billing.minimum_charge_applied",
                f"declared {billing.get('minimum_charge_applied')!r} but computed {computed.get('minimum_charge_applied')!r}",
            )

        declared_classification = maintenance_decision.get("classification")
        if declared_classification != computed.get("maintenance_classification"):
            result.error(
                "MAINTENANCE_CLASSIFICATION_MISMATCH",
                "maintenance_decision.classification",
                f"declared {declared_classification!r} but policy gives {computed.get('maintenance_classification')!r}",
            )
        declared_included = _finite_decimal(
            maintenance_decision.get("included_hours"), "maintenance_decision.included_hours", result, nullable=True
        )
        declared_chargeable = _finite_decimal(
            maintenance_decision.get("chargeable_hours"), "maintenance_decision.chargeable_hours", result, nullable=True
        )
        declared_applicable_rate = _finite_decimal(
            maintenance_decision.get("applicable_hourly_rate"),
            "maintenance_decision.applicable_hourly_rate",
            result,
            nullable=True,
        )
        _compare_required(
            declared_included,
            computed.get("included_hours"),
            "maintenance_decision.included_hours",
            result,
            code="MAINTENANCE_HOURS_MISMATCH",
            is_final=is_final,
        )
        _compare_required(
            declared_chargeable,
            computed.get("chargeable_hours"),
            "maintenance_decision.chargeable_hours",
            result,
            code="MAINTENANCE_HOURS_MISMATCH",
            is_final=is_final,
        )
        _compare_required(
            declared_applicable_rate,
            computed.get("applicable_hourly_rate"),
            "maintenance_decision.applicable_hourly_rate",
            result,
            code="MAINTENANCE_RATE_MISMATCH",
            is_final=is_final,
        )

        declared_subtotal = _finite_decimal(data.get("subtotal"), "subtotal", result, nullable=True)
        declared_tax_amount = _finite_decimal(data.get("tax"), "tax", result, nullable=True)
        declared_grand_total = _finite_decimal(data.get("total"), "total", result, nullable=True)
        _compare_required(
            declared_subtotal, computed.get("subtotal"), "subtotal", result, code="SUBTOTAL_MISMATCH", is_final=is_final
        )
        _compare_required(
            declared_tax_amount, computed.get("tax"), "tax", result, code="TAX_MISMATCH", is_final=is_final
        )
        _compare_required(
            declared_grand_total, computed.get("total"), "total", result, code="GRAND_TOTAL_MISMATCH", is_final=is_final
        )

        if computed.get("subtotal") is not None and computed.get("tax") is not None:
            if computed["subtotal"] + computed["tax"] != computed["total"]:
                result.error("INTERNAL_TOTAL_ERROR", "total", "subtotal + tax != total")
    else:
        for key in ("subtotal", "tax", "total"):
            if data.get(key) is None:
                issue = result.warn if not is_final else result.error
                issue("UNRESOLVED_PRICE", key, "price cannot be computed while inputs are unresolved")
        if not is_final:
            result.warn(
                "PRICING_NOT_VERIFIED",
                "pricing",
                "pricing was not recomputed because inputs are unresolved",
            )
        if is_final:
            result.error(
                "INCOMPLETE_PRICING",
                "pricing",
                "final estimate cannot be priced with the current unresolved inputs",
            )

    if "notes" in data:
        _string(data.get("notes"), "notes", result)

    # --- confidence ----------------------------------------------------------
    confidence = _object(data.get("confidence"), "confidence", result) or {}
    _string(confidence.get("rationale"), "confidence.rationale", result)
    score = _finite_decimal(confidence.get("score"), "confidence.score", result, nullable=True)
    level = confidence.get("level")
    if level not in ("low", "medium", "high"):
        result.error("INVALID_CONFIDENCE", "confidence.level", "expected low, medium, or high")
    if score is None:
        issue = result.error if is_final else result.warn
        issue("UNRESOLVED_CONFIDENCE", "confidence.score", "confidence score is unresolved")
    if score is not None:
        if not (Decimal(0) <= score <= Decimal(1)):
            result.error("INVALID_CONFIDENCE", "confidence.score", "score must be between 0 and 1")
        if score < Decimal("0.4") and level == "high":
            result.warn(
                "CONFIDENCE_MISMATCH",
                "confidence",
                "high confidence is inconsistent with a score below 0.4",
            )
        if questions and level == "high":
            result.warn(
                "CONFIDENCE_WITH_OPEN_QUESTIONS",
                "confidence",
                "high confidence with unresolved questions",
            )

    # --- final-estimate completeness ----------------------------------------
    if is_final:
        if unresolved_hours:
            result.error("UNRESOLVED_FINAL", "work_items", "final estimate has unresolved hours")
        for requirement_id, requirement in requirements.items():
            if requirement.get("status") == "provisional":
                result.warn(
                    "PROVISIONAL_REQUIREMENT",
                    f"requirements.{requirement_id}",
                    "final estimate still contains a provisional requirement",
                )
        for assumption_id, assumption in assumptions.items():
            if assumption.get("validated") is False:
                result.warn(
                    "UNVALIDATED_ASSUMPTION",
                    f"assumptions.{assumption_id}",
                    "assumption is marked as not validated",
                )

    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_result(result: Result, *, as_json: bool, label: str) -> None:
    if as_json:
        payload = {
            "label": label,
            "ok": result.ok,
            "errors": [issue.as_dict() for issue in result.errors],
            "warnings": [issue.as_dict() for issue in result.warnings],
            "computed": {key: str(value) for key, value in result.computed.items()},
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"{label}: {'OK' if result.ok else 'FAILED'}")
    for issue in result.errors:
        print(f"  ERROR {issue}")
    for issue in result.warnings:
        print(f"  WARN  {issue}")
    if result.computed:
        print("  computed:")
        for key, value in result.computed.items():
            print(f"    {key}: {value}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate software estimation policy and estimate JSON.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    policy_parser = subparsers.add_parser("policy", help="validate an estimation policy")
    policy_parser.add_argument("--policy", required=True, help="policy JSON file")
    policy_parser.add_argument("--draft", action="store_true", help="allow unresolved values as warnings")
    policy_parser.add_argument("--json", action="store_true", help="emit machine-readable output")
    policy_parser.add_argument("--no-schema", action="store_true", help="skip JSON Schema validation")

    estimate_parser = subparsers.add_parser("estimate", help="validate and recompute an estimate")
    estimate_parser.add_argument("--estimate", required=True, help="estimate JSON file")
    estimate_parser.add_argument("--policy", required=True, help="policy JSON file")
    estimate_parser.add_argument("--json", action="store_true", help="emit machine-readable output")
    estimate_parser.add_argument("--no-schema", action="store_true", help="skip JSON Schema validation")

    args = parser.parse_args(argv)
    try:
        if args.command == "policy":
            policy = load_json(args.policy)
            result = validate_policy(
                policy,
                draft=args.draft,
                schema_path=None if args.no_schema else POLICY_SCHEMA_PATH,
            )
            _print_result(result, as_json=args.json, label="policy")
        else:
            estimate = load_json(args.estimate)
            policy = load_json(args.policy)
            result = validate_estimate(
                estimate,
                policy,
                schema_path=None if args.no_schema else ESTIMATE_SCHEMA_PATH,
                policy_schema_path=None if args.no_schema else POLICY_SCHEMA_PATH,
            )
            _print_result(result, as_json=args.json, label="estimate")
    except FileNotFoundError as exc:
        print(f"error: file not found: {exc.filename}", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(
            "error: input is not UTF-8 text; untrusted attachments are never executed",
            file=sys.stderr,
        )
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        return 2
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
