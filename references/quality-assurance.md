# Quality assurance

## Goal

The estimate must cover the work needed to show that the change is correct, safe, and acceptable - not just the work to write it.

## Map acceptance criteria to checks

Every requirement has acceptance criteria. For each criterion decide how it will be checked:

- automated unit test,
- automated integration test,
- existing regression suite,
- manual GUI/report check,
- data validation,
- security/permission check,
- customer acceptance.

A criterion with no check is a gap. Record it as an unresolved question or add the verification work.

## Test types and when to count them

| Work | Count when | Notes |
|---|---|---|
| Unit testing | Logic, boundaries, formatting, parsing | Prefer fast, deterministic tests |
| Integration testing | Routes, database, permissions, audit, external adapters | Use the smallest realistic environment |
| Regression testing | Shared code, common paths, dependency upgrades | Run existing suites; do not fix unrelated failures silently |
| Real-data validation | Data shape, encoding, volume, edge values | Use anonymized or synthetic data; never send customer data out |
| GUI/report validation | Layout, export, accessibility, Excel/PDF rendering | Include at least the customer's actual format |
| Performance testing | Only when a requirement demands it | Record the target and method |
| Security testing | Authorization, injection, secrets, personal data | Part of review and verification |
| Build/deployment verification | Packaging, migration, rollback | Count when the change affects them |

Do not count a full regression suite for a trivial documentation-only change. Do not omit it for a shared library or permission change.

## Existing tests

- Identify the relevant suites before estimating.
- Check whether they run in the available environment.
- Distinguish "tests exist" from "tests pass". If they cannot be run, record that as an environment limitation and a risk.
- Known failing tests are not your change's fault, but they make verification harder. Record them; do not silently claim green.

## Test data

Incomplete fixtures are a common source of hidden effort. Check:

- are invoice-like records available?
- is the data anonymized?
- are edge cases represented (nulls, unicode, large values, time zones)?
- can the data be generated deterministically?

If fixtures are missing, add the work or the risk explicitly.

## Code review

Review is work. It includes:

- correctness and invariants,
- security and permissions,
- error handling and logging,
- compatibility and migration,
- test adequacy,
- documentation.

High-risk changes deserve more review effort. A reviewer is not a second implementer; do not hide implementation work in the review line.

## Definition of done for the estimate

- Each acceptance criterion maps to a check.
- Each check maps to a work item or an explicit exclusion.
- Test environment limitations are recorded.
- Known failures are recorded.
- Manual checks name the artifact and the environment.
- Verification results are never invented.

## Customer-facing summary

Group quality work into a customer-friendly category (for example "quality assurance and verification") using the policy's `customer_item_classification`. Do not expose internal test names or confidential defects. Do state the assumptions and what the customer must verify.
