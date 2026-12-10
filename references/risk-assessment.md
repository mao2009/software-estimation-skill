# Risk and contingency

## Principle

Contingency covers **identified risks**, not ordinary uncertainty and not work that is already in base effort.

If a risk materializes into a confirmed new requirement, estimate it separately. Do not absorb it into the buffer.

## Risk categories

Risk categories describe *why* the estimate may be wrong. They are not work-item categories. Typical values:

- `specification_uncertainty`
- `legacy_dependency`
- `technical_debt`
- `data_exception`
- `external_system`
- `test_environment`
- `build_environment`
- `operational_constraint`
- `rework`
- `dependency_availability`

The policy's `contingency_policy.excluded_categories` lists base-effort activities that must never appear as contingency. The validator rejects a risk whose category is in that list.

## For each risk record

- ID (`RISK-001`), description, category, severity (`low`, `medium`, `high`, `critical`);
- additional hours as an exact decimal string;
- rationale explaining the probability and impact;
- related requirement IDs;
- related work-item IDs, if any;
- an `overlap_justification` when it overlaps base work.

## Sizing the buffer

There is no universal percentage. Reason from:

- how uncertain the requirement is,
- how much of the system is affected,
- how poor the tests, data, or environment are,
- how costly a wrong assumption would be,
- whether the customer can answer questions before work starts.

Guidance:

- A well-understood change in a well-tested area may need little or no buffer.
- A provisional requirement with external dependencies may need a substantial buffer.
- Keep the buffer proportional to identified risks. Record the total and the per-risk breakdown.
- Respect the policy's `min_rate` and `max_rate` when they are set. The validator reports `CONTINGENCY_RATE_EXCEEDED` above `max_rate` and warns below `min_rate`; exceeding the range needs an explicit note, not silent rounding.

The buffer is not a place to hide:

- discovery or comprehension (base effort),
- missing test data (a test-environment risk is acceptable, but ordinary fixture work is base effort),
- a vague specification that should be resolved before estimating,
- a developer's learning curve,
- unrelated technical debt.

## Severity

| Severity | Meaning |
|---|---|
| `low` | Unlikely or small impact; monitor |
| `medium` | Plausible; affects a few work items |
| `high` | Likely or expensive; affects scope, safety, or delivery |
| `critical` | Could invalidate the estimate or block delivery |

Severity informs review attention. It does not multiply hours automatically; the policy may define severity weights for reporting, but the estimate records explicit additional hours. In `fixed_rate` mode the risk-factor total must equal `default_rate` times base effort, rounded to two decimal places; severity weights remain informational.

## Double-counting checks

- Is the risk already covered by a base work item? If yes, justify the overlap or remove it.
- Is the category an excluded base category? If yes, remove it.
- Is the same risk listed twice under different names? Merge it.
- Is the "risk" actually an unresolved requirement? Move it to `unresolved_questions`.

## Validation

`contingency.hours` must equal the sum of `additional_hours` across risk factors. The validator also:

- rejects excluded categories,
- warns about overlapping work items without justification,
- checks requirement and work-item references,
- checks severity values.

## Customer communication

Show the buffer as part of the effort summary and explain the main risks. Do not hide it. Do not present it as a discount or a fixed percentage that was applied blindly.

## When there is no buffer

A zero buffer is valid when:

- the requirement is settled,
- the code is understood and tested,
- the environment is available,
- there are no external dependencies,
- the policy allows zero.

Write `0` explicitly with a rationale. Do not omit the section.
