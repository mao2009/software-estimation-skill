# Cognitive effort

## Why it is separate

A change can be tiny and still require a large amount of knowledge: a one-line permission check may need the whole authorization model, the data lifecycle, and the audit contract to be understood before it is safe. Conversely, a large mechanical rename may need little judgement.

The estimate therefore records the **human cognitive work** explicitly, even when an AI has already found the edit location.

## Activities

| Activity | Question it answers | Typical drivers |
|---|---|---|
| `code_discovery` | Where is the behavior implemented and used? | Module size, naming quality, number of entry points, generated code |
| `code_comprehension` | How does it work and what invariants hold? | Control flow, indirection, state, concurrency, metaprogramming |
| `domain_understanding` | What do the business terms and rules mean? | Missing specs, regulated domain, many stakeholders, legacy terminology |
| `historical_investigation` | Why is it like this? What broke before? | Churn, incidents, deprecated paths, undocumented workarounds |
| `data_model_understanding` | What data exists, who owns it, how does it flow? | Schemas, migrations, denormalization, PII, multiple stores |
| `impact_analysis` | What else can break? | Fan-out, shared libraries, permissions, external contracts, side effects |
| `design_decision_making` | Which approach is safe and maintainable? | Alternatives, compatibility constraints, reversibility |
| `debugging` | Why does it not behave as expected? | Flaky tests, environment drift, unclear logs, race conditions |
| `verification` | How do we know it is correct and safe? | Test gaps, manual checks, data quality, acceptance criteria |

## Recording

For each activity record:

- ID, activity kind, and hours (exact decimal string);
- a driver (the concrete cause, not a label);
- a rationale;
- evidence IDs;
- related requirement IDs.

Total cognitive hours must equal the sum of the activities. Cognitive effort informs the work-item breakdown; it is not automatically additive to it. If a cognitive activity is also a work item, use the same hours and explain the mapping instead of counting twice.

## Anti-underestimation rules

1. **Do not price only the diff.** Estimate the knowledge needed to make the diff safe.
2. **Do not assume perfect documentation.** Outdated docs are evidence of research effort, not proof that none is needed.
3. **Do not assume the AI's context is the human's context.** A human still needs to review, verify, and own the change.
4. **Do not assume the domain is obvious.** Financial, medical, legal, safety, and billing rules carry real research cost.
5. **Do not hide discovery in contingency.** It is base effort.
6. **Cap onboarding.** For an unfamiliar engineer, estimate the learning needed for *this* change, not a full course in the technology.
7. **Use ranges when evidence is weak.** Prefer "3 to 5 hours, 4 used, because ..." over a false single number.
8. **Record what was not checked.** Unchecked scope is a residual risk, not zero.

## Small diff, wide impact - worked example

Requirement: "Add `finance` to the list of roles allowed to export invoices."

A naive estimate: 0.25 hours.

Actual cognitive work:

- discovery: find the route, guard, tests, and audit call (1.5 h);
- comprehension: understand role inheritance and the difference between direct and delegated roles (2 h);
- domain: confirm which financial data is exposed and who may see it (1.5 h);
- impact: check the audit log, the UI, cached permissions, and the API contract (2 h);
- design: choose guard extension versus policy change (1 h);
- implementation and tests: 3 h;
- verification: 403/200 matrix and audit entry (2 h).

The estimate is about 13 hours, not 0.25. The *diff* is small; the *knowledge* is not.

## Evidence expectations

- Discovery and comprehension claims should cite code evidence.
- Domain claims should cite a document, an interview, or an explicit "not documented" finding.
- Impact claims should cite callers, tests, or runtime evidence.
- Verification claims should distinguish "tests exist" from "tests were run".

## What not to do

- Do not inflate cognitive effort for an engineer who already knows the area; use `existing_maintainer`.
- Do not charge a customer for a newcomer's entire onboarding.
- Do not apply a fixed multiplier to the diff size.
- Do not treat cognitive effort as a buffer. It is expected work.
