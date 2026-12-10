# Pricing policy

## Separation of concerns

The methodology produces hours. The policy turns hours into money and maintenance decisions. Never hard-code a rate, tax, currency, minimum charge, or maintenance term in the methodology or the skill instructions.

Policy values are supplied by the user and validated by `schemas/estimation-policy.schema.json`.

## Fields

| Field | Meaning |
|---|---|
| `output_language` | Language of display text (BCP 47) |
| `locale` | Number/date formatting locale (BCP 47), independent of language |
| `currency` | ISO 4217 code |
| `currency_minor_units` | Decimal places; `null` uses the built-in table, unknown currencies must be explicit |
| `hourly_rate` | Decimal string per hour |
| `tax_rate` | Fraction, e.g. `0.10` |
| `rounding_increment` | Billable hours are rounded **up** to this increment |
| `developer_profile` | Default profile |
| `developer_profile_multipliers` | Optional, informational |
| `contingency_policy` | Mode, optional rates and severity weights, excluded base categories |
| `maintenance_policy` | Included hours, billing rule, overtime rate, request-kind classification, minimum-charge scope |
| `minimum_charge` | Decimal string; use `0` for no minimum, `null` only when unknown |
| `output_format` | `markdown`, `json`, `email` |
| `customer_item_classification` | Maps internal work categories to customer-facing groups |
| `unresolved_settings` | Names of values that are still unknown |

## Exact arithmetic

- Hours and money are decimal **strings** in JSON.
- The validator uses Python `Decimal`; binary floats are rejected.
- Do not write `0.1 + 0.2` style arithmetic in a spreadsheet or a float-based script and call it exact.
- Quantize money to the currency's minor units with half-up rounding.
- Round hours **up** to the billing increment before multiplying by the rate.
- Compute tax on the rounded subtotal, then add it to the subtotal.

Order:

1. base hours = sum of work items
2. contingency hours = sum of risks
3. total hours = base + contingency
4. rounded hours = ceil(total / increment) * increment
5. gross amount = quantize(rounded hours * hourly rate)
6. maintenance classification -> included and chargeable hours
7. subtotal = quantize(chargeable hours * applicable rate), then apply the minimum charge if applicable
8. tax = quantize(subtotal * tax rate)
9. total = subtotal + tax

## Maintenance classification

The estimate declares a `request_kind`: `maintenance`, `incident`, `enhancement`, or `undetermined`. The policy maps it to a classification:

| Classification | Meaning |
|---|---|
| `included` | Covered by the maintenance agreement up to the included hours |
| `chargeable` | Billable work |
| `undetermined` | Contract or scope unclear; the estimate cannot be finalized |
| `not_applicable` | Maintenance policy disabled |

Billing rules:

- `included_only`: included hours are not billed; no excess is billed.
- `excess_hourly`: hours beyond the included amount are billed at the overtime rate. The overtime rate is required; `null` is an unresolved setting, and a draft computation that falls back to the normal rate emits an explicit warning.
- `all_hourly`: all hours are billed at the normal rate.

Minimum charge:

- `chargeable_only`: apply when the classification is `chargeable`, or when excess hours are billable, or when maintenance does not apply.
- `all`: apply whenever the computed subtotal is below the minimum.

The estimate records classification, included hours, chargeable hours, applicable rate, and a rationale. The validator recomputes all of it.

## Unresolved values

If a value is unknown:

- keep it `null`,
- list it in `unresolved_settings`,
- raise an unresolved question with an owner,
- keep the estimate in `draft`.

Never substitute a plausible rate or tax. Never treat a missing value as zero. A final estimate with unresolved pricing fails validation.

## Currency

- Use the ISO 4217 code.
- Currencies with zero minor units (for example JPY) must not show decimals.
- Currencies with two or three minor units keep their precision.
- Formatting for display uses `locale`, not `output_language`.
- Do not convert currencies unless the user supplies an exchange rate and asks for it. Record the rate and its date if you do.

## Worked example

Policy: USD, 2 minor units, rate 120.00, tax 0.10, increment 0.25, enhancement -> chargeable, minimum 0.00.

Estimate: base 42.00 h, contingency 5.50 h.

- total = 47.50
- rounded = 47.50
- gross = 5700.00
- chargeable = 47.50, rate = 120.00
- subtotal = 5700.00
- tax = 570.00
- total = 6270.00

If the request were covered maintenance with 2 included hours and `excess_hourly` at 150.00:

- included = 2.00
- chargeable = 45.50
- subtotal = 6825.00
- tax = 682.50
- total = 7507.50

## Customer item classification

Internal categories (discovery, comprehension, testing) may not be meaningful to a customer. The policy maps them to groups such as analysis, design, development, quality assurance, documentation, environment, verification. Keep the mapping in the policy; never invent customer-facing labels in the report.
