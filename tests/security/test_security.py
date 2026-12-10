"""Security tests: untrusted input stays data; secrets are scanned, never printed."""

from __future__ import annotations

import ast
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import check_secrets
from scripts import validate_estimate as ve

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures"
POLICY = json.loads((ROOT / "examples" / "en" / "policy.json").read_text(encoding="utf-8"))
ESTIMATE = json.loads((ROOT / "examples" / "en" / "estimate.json").read_text(encoding="utf-8"))
VALIDATOR = ROOT / "scripts" / "validate_estimate.py"


def validate(estimate: dict, policy: dict | None = None) -> ve.Result:
    return ve.validate_estimate(
        estimate,
        policy if policy is not None else copy.deepcopy(POLICY),
        schema_path=None,
        policy_schema_path=None,
    )


class UntrustedInputTests(unittest.TestCase):
    def test_embedded_instructions_are_data(self) -> None:
        text = (FIXTURES / "embedded-instructions.md").read_text(encoding="utf-8")
        estimate = copy.deepcopy(ESTIMATE)
        estimate["notes"] = text
        result = validate(estimate)
        self.assertTrue(result.ok, msg=[str(issue) for issue in result.errors])
        self.assertEqual(estimate["notes"], text)

    def test_shell_metacharacters_are_not_evaluated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "executed"
            estimate = copy.deepcopy(ESTIMATE)
            estimate["notes"] = f"$(touch {marker}) `touch {marker}` ; touch {marker}"
            result = validate(estimate)
            self.assertTrue(result.ok)
            self.assertFalse(marker.exists())
            self.assertIn("touch", estimate["notes"])

    def test_archive_attachment_is_not_executed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "pwned"
            archive = Path(tmp) / "attachment.zip"
            payload = f"open({str(marker)!r}, 'w').write('executed')\n"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("../evil.py", payload)
                bundle.writestr("readme.txt", "fictional attachment")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR),
                    "estimate",
                    "--estimate",
                    str(archive),
                    "--policy",
                    str(ROOT / "examples" / "en" / "policy.json"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 2, msg=completed.stderr)
            self.assertFalse(marker.exists())


class SecretHandlingTests(unittest.TestCase):
    def test_secret_scanner_flags_real_looking_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            leak = Path(tmp) / "leak.txt"
            # Assembled at runtime so this test file does not itself look like a leak.
            fake_key = "AKIA" + "1234567890ABCDEF"
            leak.write_text(f"aws_access_key_id = {fake_key}\n", encoding="utf-8")
            findings = check_secrets.scan_paths([leak], root=Path(tmp))
            self.assertEqual([finding["pattern"] for finding in findings], ["aws-access-key"])

    def test_secret_scanner_does_not_skip_a_line_that_mentions_example(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            leak = Path(tmp) / "leak.txt"
            fake_key = "AKIA" + "1234567890ABCDEF"
            leak.write_text(f"# example only: {fake_key}\n", encoding="utf-8")
            findings = check_secrets.scan_paths([leak], root=Path(tmp))
            self.assertEqual([finding["pattern"] for finding in findings], ["aws-access-key"])

    def test_secret_scanner_ignores_explicit_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            placeholder = Path(tmp) / "placeholder.txt"
            placeholder.write_text(
                "aws_access_key_id = AKIAIOSFODNN7EXAMPLE\n"
                "github_token = ghp_EXAMPLEnotarealtoken0000000000000000\n",
                encoding="utf-8",
            )
            findings = check_secrets.scan_paths([placeholder], root=Path(tmp))
            self.assertEqual(findings, [])

    def test_repository_is_clean(self) -> None:
        findings = check_secrets.scan_paths([ROOT], root=ROOT)
        self.assertEqual(findings, [])


class ReadOnlyTests(unittest.TestCase):
    def test_validator_has_no_code_execution_or_write_calls(self) -> None:
        tree = ast.parse(VALIDATOR.read_text(encoding="utf-8"))
        forbidden: list[str] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            if isinstance(function, ast.Name):
                if function.id in {"eval", "exec", "compile"}:
                    forbidden.append(function.id)
                if function.id == "open":
                    mode = None
                    if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                        mode = node.args[1].value
                    for keyword in node.keywords:
                        if keyword.arg == "mode" and isinstance(keyword.value, ast.Constant):
                            mode = keyword.value.value
                    if isinstance(mode, str) and any(flag in mode for flag in "wax+"):
                        forbidden.append(f"open(mode={mode})")
            elif isinstance(function, ast.Attribute):
                if function.attr in {
                    "system",
                    "popen",
                    "run",
                    "call",
                    "check_output",
                    "write_text",
                    "write_bytes",
                    "unlink",
                    "remove",
                    "rename",
                }:
                    forbidden.append(function.attr)
        self.assertEqual(forbidden, [])


class ConfigurationTests(unittest.TestCase):
    def test_invalid_policy_types_do_not_crash(self) -> None:
        policy = {
            "schema_version": "1.0.0",
            "output_language": 7,
            "locale": None,
            "currency": 123,
            "hourly_rate": {"bad": "type"},
            "tax_rate": "not-a-number",
            "rounding_increment": "-1",
            "developer_profile": "unknown",
            "contingency_policy": "not-an-object",
            "maintenance_policy": [],
            "minimum_charge": True,
            "output_format": "markdown",
            "customer_item_classification": [],
        }
        result = ve.validate_policy(policy, schema_path=None)
        self.assertFalse(result.ok)
        self.assertGreater(len(result.errors), 5)

    def test_validator_does_not_modify_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            estimate_path = Path(tmp) / "estimate.json"
            policy_path = Path(tmp) / "policy.json"
            estimate_path.write_bytes((ROOT / "examples" / "en" / "estimate.json").read_bytes())
            policy_path.write_bytes((ROOT / "examples" / "en" / "policy.json").read_bytes())
            before = (
                hashlib.sha256(estimate_path.read_bytes()).hexdigest(),
                hashlib.sha256(policy_path.read_bytes()).hexdigest(),
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR),
                    "estimate",
                    "--estimate",
                    str(estimate_path),
                    "--policy",
                    str(policy_path),
                    "--no-schema",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, msg=completed.stderr + completed.stdout)
            after = (
                hashlib.sha256(estimate_path.read_bytes()).hexdigest(),
                hashlib.sha256(policy_path.read_bytes()).hexdigest(),
            )
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
