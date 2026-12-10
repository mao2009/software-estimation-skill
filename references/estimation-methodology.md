# Estimation methodology

## Unit

The unit is **one person-hour of human engineering effort** for a competent engineer working safely. It is not AI runtime, token count, changed lines, story points, or calendar time.

AI assistance can change the *developer profile* and therefore the effort for some activities. It never changes the unit.

## Order of work

1. Requirement analysis
2. Existing feature investigation
3. Technical complexity assessment
4. Human cognitive effort assessment
5. Human effort estimation
6. Risk and contingency assessment
7. Pricing and maintenance classification
8. Estimate validation
9. Localized report generation

Each phase feeds the next. Do not price before the scope and reuse findings are stable. Do not compute a total before the work-item breakdown exists.

## Evidence levels

Every non-obvious statement carries one of:

| Level | Meaning | Example |
|---|---|---|
| `measured` | Counted or observed directly | 900 lines in the reporting module; 12 existing tests |
| `estimated` | Reasoned approximation from partial data | "medium dependency risk" from an import graph |
| `qualitative` | Expert judgement without a metric | "the data model is hard to follow" |

Also record whether a finding was **code-confirmed** or **runtime-confirmed**. Reading a guard is not the same as observing a 403. Do not describe unverified behavior as verified.

## Work-item taxonomy

Use only the categories below. They are stable keys in the structured output; display names are localized.

| Category | Include | Do not include |
|---|---|---|
| `environment_setup` | Preparing the build, database, credentials, and tooling needed to work | Long onboarding of an unfamiliar engineer (cap it, record as assumption) |
| `code_discovery` | Finding the relevant modules, callers, tests, and configuration | Reading the code in depth (`code_comprehension`) |
| `code_comprehension` | Understanding control flow, data flow, and invariants of the relevant code | Whole-repository reading |
| `domain_research` | Business rules, terminology, regulations, and customer clarification | General technology learning |
| `history_investigation` | Commit history, past incidents, previous fixes, deprecations | Re-reading the current code |
| `data_model_understanding` | Entities, schemas, migrations, DTOs, and data ownership | Implementing a migration |
| `impact_analysis` | Callers, contracts, permissions, side effects, compatibility | Fixing the impact |
| `design` | Decisions, alternatives, interfaces, and data flow design | Writing the code |
| `implementation` | Production code changes | Tests and docs |
| `code_review` | Reviewing the change, including security review | Re-implementing it |
| `unit_testing` | Writing and running focused tests | Full regression suite |
| `integration_testing` | End-to-end or component integration tests | Manual acceptance by the customer |
| `regression_testing` | Existing suites and manual regression checks | Fixing unrelated pre-existing failures |
| `real_data_validation` | Anonymized production-like data checks | Loading real customer data into an external service |
| `gui_report_validation` | Screen, report, PDF, Excel, and accessibility checks | Visual redesign |
| `documentation` | User, operator, and developer documentation | Marketing copy |
| `build` | Compiling, packaging, and producing artifacts | Deployment |
| `deployment` | Release, migration execution, rollback preparation | Ongoing operations |
| `reuse_verification` | Confirming that existing behavior satisfies a requirement | New implementation for the same requirement |

If a necessary activity does not fit, explain it in the rationale instead of inventing a new category. Category changes require a schema and validator update.

## Existing feature reuse

For every requirement, decide one of:

- already satisfied: create only `reuse_verification`;
- satisfied by configuration or operation: `environment_setup` or a small `implementation` item, no new feature;
- partially reusable: count only the delta plus integration;
- not satisfied: full work items.

Never count both new implementation and reuse verification for the same requirement. The validator rejects an `implementation` work item for a requirement whose scope action is `reuse_no_change`.

## Developer profiles

| Profile | When to use | What changes |
|---|---|---|
| `existing_maintainer` | The engineer already knows the repository and domain | Lower discovery, history, and domain effort |
| `standard_professional` | Default: competent in the technology, new to parts of this codebase | Baseline |
| `unfamiliar_engineer` | New to the technology and the domain | Higher discovery and learning, but **capped**; do not pass a full onboarding to the customer |
| `ai_assisted_engineer` | AI tools are used for implementation and test drafting | Lower boilerplate and test-writing effort; comprehension, impact analysis, and verification stay human |

Multipliers live in the policy, never in this methodology. The estimate records every profile entry it considered with a rationale.

## No double counting

- Investigation and comprehension are base effort, not contingency.
- Contingency risk categories must not repeat base categories listed in `contingency_policy.excluded_categories`.
- A risk that is merely "we might need to understand the code" is not a risk; it is base effort.
- A risk that is "the specification may change" is a risk, but a confirmed new requirement is a new estimate.
- Testing is not a buffer for implementation. Each has its own work item.

## AI assistance

- Never use model wall-clock time as effort.
- AI can reduce drafting, boilerplate, and test generation.
- AI does not reduce the need to understand the domain, verify behavior, review security, or own the change.
- When an AI has already located the change, still estimate human discovery and comprehension unless the evidence shows the engineer genuinely knows the area.

## Unresolved values

Never write `0` for an unknown. Use `null`, give an `unresolved_reason`, raise an unresolved question with an owner and impact, and keep the estimate in `draft` until resolved. A final estimate with blocking questions or null hours must fail validation.

## Convergence

Stop when:

- every requirement is covered, reused, or excluded;
- every work item has a rationale and evidence;
- base and contingency sums match their breakdowns;
- pricing is recomputed exactly;
- the validator exits 0;
- no unresolved item is hidden.

Do not iterate on wording once the estimate is internally consistent. Estimate precision is limited by evidence, not by the number of decimal places.

## Common failure modes

- Anchoring on the diff size.
- Copying AI runtime into the estimate.
- Forgetting domain research and impact analysis.
- Charging implementation for an existing feature.
- Padding contingency to cover ordinary uncertainty.
- Applying a tax or rate that the customer never supplied.
- Treating an unanswered question as zero.
- Producing a customer estimate that hides exclusions or assumptions.
