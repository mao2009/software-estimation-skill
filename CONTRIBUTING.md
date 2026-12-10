# Contributing

Thanks for improving the Software Estimation Skill.

## Ground rules

- Never commit real customer requests, source code, price lists, internal documents, personal data, or credentials. Use fictional data only.
- Keep the methodology model-, language-, currency-, and vendor-neutral.
- Keep policy values out of the methodology. If a value is configurable, put it in the policy schema and templates.
- Do not weaken safety rules, validation, or release gates to make a test pass.
- Separate confirmed facts from estimates. Do not document unimplemented or unverified behavior as done.

## Development

Requirements: Python 3.10+ for scripts and tests. `jsonschema` is optional but recommended.

```bash
python3 -m pip install jsonschema
python3 -m unittest discover -s tests -t .
python3 scripts/validate_estimate.py policy --policy templates/estimation-policy.example.json
python3 scripts/validate_estimate.py estimate \
  --estimate examples/en/estimate.json \
  --policy examples/en/policy.json
```

All tests must pass before a pull request is ready. CI runs the same deterministic checks.

## Adding a language

1. Keep `SKILL.md` and internal specifications in English.
2. Add or update the localized documentation (`README.<lang>.md`) without changing numeric policy examples.
3. Add a localization fixture under `tests/localization/cases/` using the same stable case ID, requirement IDs, and numeric values as the other languages.
4. Translate only display text. Never translate IDs, enum codes, JSON keys, or decimal strings.
5. Run the localization tests and confirm that the deterministic totals are unchanged.

Any natural language is welcome. Do not reject a language because it is not English or Japanese.

## Changing the schemas

- Update both the schema and the validator together.
- Keep structured keys in English and stable.
- Keep decimals as strings.
- Add a calculation test for every new numeric rule.
- Document unresolved values instead of defaulting them.

## Adding a scenario

Add a fictional estimate under `tests/scenarios/` with the expected validation result and maintenance classification. State which requirements are covered and which are intentionally unresolved.

## Style

- English documentation in `SKILL.md`, `README.md`, and `references/`.
- Japanese documentation in `README.ja.md`.
- Prefer short, testable statements over marketing language.
- Use IDs such as `REQ-001`, `WI-001`, `RISK-001`, `EV-001`.

## Pull requests

- Work on a branch, never directly on `main`.
- Describe what changed, how it was verified, and which languages or schemas were affected.
- Include test results.
- Do not merge your own pull request; the repository owner decides.

## License

By contributing, you agree that your contribution is licensed under the MIT License.
