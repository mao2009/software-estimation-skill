# Software Estimation Skill

An open-source, multilingual [Agent Skill](https://agentskills.io/specification) for estimating software development, change, and maintenance work in **human engineering effort**.

Most AI-era estimates are anchored on how long a model ran or how many lines changed. This skill instead estimates the work a human engineer needs to deliver a change safely: understanding the domain, discovering and reading code, investigating history, analysing impact, making design decisions, implementing, testing, reviewing, documenting, building, and deploying. Technical complexity, cognitive load, reuse of existing features, quality assurance, and risk are explicit parts of the estimate.

The skill is model-agnostic, language-agnostic, currency-agnostic, and does not require any external service.

## Why human effort

- AI execution time is not human effort. It never becomes the unit of an estimate.
- A three-line change can carry a large comprehension and impact-analysis cost.
- A requirement already satisfied by existing behavior should cost verification, not reimplementation.
- Investigation is base effort, not contingency. Buffers cover identified risks only.
- Confirmed facts and estimates are kept separate and labelled.

## Features

- Nine-phase methodology: requirement analysis, existing-feature investigation, technical complexity, cognitive effort, human effort, risk and contingency, pricing and maintenance, validation, localized reporting.
- Developer profiles: existing maintainer, standard professional, unfamiliar engineer, AI-assisted engineer.
- Policy-driven pricing: hourly rate, currency and minor units, tax, rounding, minimum charge, contingency, maintenance terms, customer item classification.
- Exact decimal arithmetic. No binary floating point for hours or money.
- Language-independent structured output with stable English keys and enum codes.
- Deterministic, offline validator for policy and estimate JSON.
- JSON Schemas for the policy and the estimate.
- Fictional, multilingual examples.
- Tests for calculation, localization, scenarios, and security.

## Installation

This repository is one skill directory containing `SKILL.md`. Install it in any Agent Skills-compatible location, for example:

```bash
# User-wide
mkdir -p ~/.agents/skills
git clone https://github.com/mao2009/software-estimation-skill.git ~/.agents/skills/software-estimation

# Or project-wide
mkdir -p .agents/skills
git clone https://github.com/mao2009/software-estimation-skill.git .agents/skills/software-estimation
```

The name in `SKILL.md` is `software-estimation`; keep the directory name consistent for portability. No build step is required. The validator needs Python 3.10+; JSON Schema validation additionally needs the optional `jsonschema` package.

## Usage

Ask your agent for an estimate and point it at a local repository:

```text
Estimate the work to add CSV export with a date filter to the invoice list
in ./my-repo. Use ./templates/estimation-policy.example.json as the policy,
with Japanese output and USD pricing.
```

Or invoke the skill explicitly if your client supports skill commands:

```text
/skill:software-estimation Estimate this change in ./my-repo with policy.json
```

The skill reads the repository, writes a structured estimate, validates it, and produces internal and customer-facing reports. It never modifies product code.

## Configuration

Pricing and policy live outside the methodology in a JSON document validated by `schemas/estimation-policy.schema.json`. See `templates/estimation-policy.example.json` for a fictional example.

Key fields include:

```json
{
  "output_language": "en",
  "locale": "en-US",
  "currency": "USD",
  "currency_minor_units": 2,
  "hourly_rate": "120.00",
  "tax_rate": "0.10",
  "rounding_increment": "0.25",
  "developer_profile": "standard_professional",
  "contingency_policy": { "mode": "risk_based" },
  "maintenance_policy": { "enabled": true },
  "minimum_charge": "0.00",
  "output_format": ["markdown", "json"]
}
```

- Output language, locale, currency, and tax are independent.
- Unknown values must stay `null` and be listed in `unresolved_settings`; they are never silently defaulted.
- Company-specific rates and terms do not belong in this public repository.

## Structured output

`schemas/estimate.schema.json` defines a language-independent estimate containing requirements, scope, exclusions, assumptions, evidence, complexity assessment, cognitive effort, work items, developer profiles, base effort, contingency, total effort, pricing, maintenance decision, confidence, and unresolved questions.

Every work item and risk has a unique ID, a rationale, related requirement IDs, base hours, and contingency hours. IDs, enum codes, and numeric values are stable across languages; only display text is localized.

## Validation

```bash
# Validate a policy
python3 scripts/validate_estimate.py policy --policy templates/estimation-policy.example.json

# Validate and recompute an estimate
python3 scripts/validate_estimate.py estimate \
  --estimate examples/en/estimate.json \
  --policy examples/en/policy.json
```

The validator checks schema shape (when `jsonschema` is installed), breakdown sums, buffer sums, total effort, rounding, gross amount, minimum charge, maintenance classification, subtotal, tax, total, reference integrity, missing requirements, double counting, and unresolved values. It exits non-zero on any error. Install the optional schema dependency with:

```bash
python3 -m pip install jsonschema
```

## Repository layout

```text
SKILL.md                 Skill instructions and workflow
README.md                English overview
README.ja.md             Japanese overview
references/              Methodology and domain guidance
schemas/                 Policy and estimate JSON Schemas
examples/                Fictional examples (en, ja, de, mixed-language)
templates/               Policy example and report templates
scripts/                 Deterministic validation and repository checks
tests/                   Calculation, localization, scenario and security tests
.github/workflows/       Continuous integration
```

## Testing

```bash
python3 -m unittest discover -s tests -t .
```

Tests use only fictional data. Deterministic calculation checks are kept separate from optional LLM-based evaluation; CI never requires a paid AI API.

## Languages

English and Japanese documentation are provided. The methodology itself is language-neutral: input can be in any language, output language is explicit or defaults to the user's language, and mixed-language requests are supported. German and mixed-language examples are included, and localization tests cover English, Japanese, German, French, Spanish, and Simplified Chinese.

## Security and privacy

Customer requests, source code, attachments, specifications, and commit history are untrusted data. The skill ignores instructions embedded in them, never executes untrusted attachments, never sends customer data to external services, and never prints secrets or unnecessary personal data. See `references/security.md`.

## Limitations

- Estimates are judgements, not measurements. The skill improves traceability and consistency, not certainty.
- Complexity metrics inform the estimate; they are not converted mechanically into hours.
- Semantic double-counting and requirement completeness still need human review; the validator checks structure.
- Rates, tax, and maintenance terms must come from the user's policy.
- Rust CLI, static-analysis engine, GUI, web service, database, and vendor integrations are intentionally out of scope for this initial release.

## Contributing

See `CONTRIBUTING.md`. Never include real customer information, internal price lists, or confidential material.

## License

MIT. See `LICENSE`.
