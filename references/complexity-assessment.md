# Complexity assessment

## Purpose

Complexity assessment explains *why* the effort is what it is. It is not a formula that turns a metric into hours.

Record only the factors that matter for the request. Absence of a factor is not a zero score; it means it was not relevant or not checked.

## Factors

| Factor | What to inspect | Possible evidence |
|---|---|---|
| Codebase size | Files, lines, modules, languages, generated code share | Repository metrics, build output |
| Related code size | The modules actually touched or read | `git ls-files`, line counts, import graph |
| Architecture | Layers, boundaries, coupling, runtime model | Design docs, directory structure |
| Module dependencies | Fan-in and fan-out, cycles, shared state | Import graph, build files |
| Cyclomatic complexity | Branch count in the touched paths | Linter output, manual count |
| Cognitive complexity | Nesting, breaks in flow, ambiguous names | Linter output, expert judgement |
| Conditional branching | Business rules, feature flags, role checks | Code, tests |
| Nesting | Depth of control flow and callbacks | Code |
| Data structures | Trees, graphs, denormalized records, caches | Schema, code |
| Data transformation | Parsing, serialization, encoding, currency, dates, units | Code, sample data |
| State management | Mutable state, sessions, concurrency, transactions | Code, runtime evidence |
| External libraries | Version constraints, deprecations, licenses, behavior changes | Lock files, changelogs |
| Side effects | I/O, network, filesystem, audit, notifications | Code, call graph |
| Testability | Seams, fixtures, determinism, environment needs | Test layout, runtime evidence |
| Documentation | Freshness, completeness, language | Docs, commit history |
| Build and runtime environment | Reproducibility, missing services, access | Build logs, local run |

## Evidence levels

Use the estimate's `kind` field:

- `measured`: a number or observation obtained from the actual repository or runtime.
- `estimated`: derived from partial data or a sample.
- `qualitative`: expert judgement.

A `measured` claim must cite verified evidence. An unverified document is not a measurement. A runtime claim requires an actual run, not a reading of the code.

## Metric interpretation

- **Cyclomatic complexity** estimates the number of independent paths. High values suggest more test cases and more impact analysis, not automatically more implementation hours.
- **Cognitive complexity** better reflects reading difficulty because it penalizes nesting and flow breaks. Use it to justify comprehension and review effort.
- **Lines of code** are a weak proxy. Use them to size discovery, not to price the change.
- **Dependency count** matters when versions, licenses, or behavior are uncertain.
- **Coverage** is not quality by itself. Missing tests in a high-risk path justify verification effort.

Never write "complexity 12, therefore 6 hours". Write "complexity 12 in the invoice query path, so the filter change needs boundary tests and a regression pass (evidence)".

## Data transformation

Pay special attention when data crosses boundaries:

- encoding (UTF-8, BOM, legacy code pages),
- date and time zones,
- currency and minor units,
- decimal versus binary floating point,
- units and rounding,
- null, empty, and missing values,
- personal or financial data classification.

These are common sources of defects and deserve explicit test effort.

## Testability

Assess:

- can the behavior be exercised without production data?
- are fixtures available and anonymized?
- is the environment deterministic?
- are external systems mockable?
- are there known failing tests?

If the environment is unavailable, record that fact. Do not assume tests passed.

## Output

For each factor record: ID, factor code, value, unit (optional), kind, evidence IDs, and a rationale. Keep keys in English and stable; localize only display text.

## Anti-patterns

- Assigning a numeric complexity score and multiplying it by a rate.
- Claiming "measured" for an estimate.
- Listing every factor mechanically when only three matter.
- Treating a large codebase as a large change without checking the related code.
- Ignoring documentation gaps because the code is readable.
- Ignoring encoding, time zone, or currency because the change "looks small".
