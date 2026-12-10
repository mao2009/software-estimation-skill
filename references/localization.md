# Localization

## Three independent settings

| Setting | Controls | Example |
|---|---|---|
| `output_language` | Words: headings, explanations, report prose | `ja` |
| `locale` | Presentation: number grouping, decimal separator, dates | `en-US` |
| `currency` | Money and minor units | `USD` |

They are independent. A Japanese report with `en-US` number formatting and USD pricing is valid. A German locale does not imply EUR. Never derive one from another.

## Input language

- Detect the language of the request, but do not rely on keyword matching alone. Use the whole text, structure, and any explicit statement.
- A mixed-language request is normal. Identify requirements by meaning, not by which language a sentence happens to use.
- Do not reject a language because it is not English or Japanese. If a script cannot be rendered, say so and keep the structured data intact.
- Record `input_language` in the estimate. It may differ from `output_language`.

## Output language

Priority:

1. explicit output language from the user,
2. otherwise the user's language,
3. otherwise the language of the request.

Do not silently switch to English. If the requested language is unavailable for some display element, keep the stable key and explain the limitation.

## What is localized

Localize:

- report headings and prose,
- requirement titles and descriptions supplied by the user,
- work-item titles and rationales,
- customer-facing group labels from the policy,
- questions and email drafts.

Do **not** localize:

- JSON keys,
- IDs (`REQ-001`, `WI-001`, `RISK-001`),
- enum codes (`implementation`, `chargeable`, `measured`),
- decimal strings,
- currency codes,
- profile and category codes,
- file names and schema keys.

The rule: **stable keys in, display text out**.

## Translation invariance

The same case must produce the same:

- requirement IDs and count,
- work-item IDs and hours,
- base, contingency, and total hours,
- rounded hours,
- maintenance classification and hours,
- subtotal, tax, and total.

Translation must not change a number, add a requirement, drop a requirement, or change an enum. If a translation is ambiguous, ask rather than reinterpret.

The localization tests encode this invariant: identical structured inputs with translated display strings must produce identical computed totals.

## Numbers and dates

- Use the `locale` for display only.
- Keep raw decimal strings in the structured output.
- Do not insert thousands separators into JSON values.
- Dates in prose follow the locale; dates in the structured data use ISO 8601.
- Right-to-left languages: keep Markdown structure and IDs intact; text direction is a presentation concern.

## Estimation logic is shared

Do not duplicate the methodology per language. There is one methodology and one set of calculation rules. Localization is a presentation layer over the same structured data.

## Adding a language

1. Keep `SKILL.md` and internal references in English.
2. Add a localized README or example if useful.
3. Add a localization fixture with the same case ID, requirement IDs, and numeric values as the existing fixtures.
4. Translate only display text.
5. Run the localization tests and confirm the totals are unchanged.

## Anti-patterns

- Keyword-only requirement extraction.
- Translating enum values used as keys.
- Formatting money with the wrong minor units.
- Assuming language = country = currency.
- Dropping a requirement because it was written in a different language.
- Recomputing an estimate from a translated report instead of the structured data.
