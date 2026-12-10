# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Hardened the deterministic validator against malformed policy and estimate input, extreme decimal magnitudes, negative cognitive hours, and unresolved aggregate values.
- Enforced fixed-rate contingency and overtime-rate policy settings, and aligned the estimate schema with nullable draft aggregates.
- Expanded calculation, localization, scenario, and security regression tests.

## [0.1.0] - 2026-12-10

### Added

- Agent Skill entry point (`SKILL.md`) with a nine-phase estimation workflow.
- Methodology references: estimation, cognitive effort, complexity, risk, quality assurance, pricing, localization, and security.
- JSON Schemas for the estimation policy and the structured estimate.
- Deterministic offline validator with exact decimal arithmetic, maintenance classification, and cross-checks.
- Fictional policy template and internal/customer report templates.
- Multilingual examples (English, Japanese, German, mixed-language).
- Calculation, localization, scenario, and security tests.
- GitHub Actions continuous integration.
- English and Japanese documentation.
