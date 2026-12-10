# Internal estimate - {{estimate_id}}

> Internal document. Do not send to the customer unchanged.

## Metadata

| Field | Value |
|---|---|
| Case | {{case_id}} |
| Status | {{status}} |
| Input language | {{input_language}} |
| Output language | {{output_language}} |
| Locale | {{locale}} |
| Developer profile | {{developer_profile}} |
| Currency | {{currency}} ({{currency_minor_units}} minor units) |
| Policy | {{policy_reference}} |
| Estimate SHA | {{estimate_sha}} |
| Base SHA | {{base_sha}} |

## 1. Requirement summary

| ID | Requirement | Status | Scope action | Acceptance criteria |
|---|---|---|---|---|
| {{REQ_ID}} | {{title}} | {{confirmed/provisional/unresolved}} | {{action}} | {{criteria}} |

## 2. Existing feature investigation

| Requirement | Finding | Evidence | Code-confirmed | Runtime-confirmed | New implementation needed |
|---|---|---|---|---|---|
| {{REQ_ID}} | {{finding}} | {{EV_ID}} | {{yes/no}} | {{yes/no}} | {{yes/no}} |

Reused requirements: {{list}}. No implementation hours are counted for them; only reuse verification.

## 3. Technical complexity

| Factor | Value | Evidence level | Evidence | Interpretation |
|---|---|---|---|---|
| {{factor}} | {{value}} | measured / estimated / qualitative | {{EV_ID}} | {{rationale}} |

Complexity metrics are interpreted, not converted mechanically into hours.

## 4. Cognitive effort

| Activity | Hours | Driver | Rationale | Related requirements |
|---|---|---|---|---|
| {{activity}} | {{hours}} | {{driver}} | {{rationale}} | {{REQ_ID}} |
| **Total** | **{{cognitive_total}}** | | | |

## 5. Work items

| ID | Category | Title | Requirements | Base h | Buffer h | Rationale |
|---|---|---|---|---|---|---|
| {{WI_ID}} | {{category}} | {{title}} | {{REQ_ID}} | {{base}} | {{contingency}} | {{rationale}} |
| **Total** | | | | **{{base_total}}** | **{{contingency_total}}** | |

## 6. Effort summary

| Item | Hours |
|---|---|
| Base effort | {{base_hours}} |
| Contingency | {{contingency_hours}} |
| **Total effort** | **{{total_hours}}** |
| Rounding increment | {{rounding_increment}} |
| Rounded billing hours | {{rounded_hours}} |

### Risk factors

| ID | Risk | Category | Severity | Additional h | Why not already in base |
|---|---|---|---|---|---|
| {{RISK_ID}} | {{risk}} | {{category}} | {{severity}} | {{hours}} | {{rationale}} |

## 7. Pricing and maintenance

| Item | Value |
|---|---|
| Hourly rate | {{hourly_rate}} {{currency}} |
| Gross amount (rounded hours x rate) | {{gross_amount}} {{currency}} |
| Request kind | {{request_kind}} |
| Maintenance classification | {{classification}} |
| Included hours | {{included_hours}} |
| Chargeable hours | {{chargeable_hours}} |
| Applicable rate | {{applicable_rate}} {{currency}} |
| Minimum charge applied | {{yes/no}} |
| Subtotal | {{subtotal}} {{currency}} |
| Tax rate | {{tax_rate}} |
| Tax | {{tax}} {{currency}} |
| **Total** | **{{total}} {{currency}}** |

## 8. Validation

- [ ] Base effort equals the work-item sum.
- [ ] Contingency equals the risk-factor sum.
- [ ] Total effort equals base plus contingency.
- [ ] Rounded hours, gross amount, subtotal, tax, and total were recomputed with exact decimals.
- [ ] Maintenance classification matches the policy.
- [ ] Every requirement is covered, reused, or explicitly excluded.
- [ ] No item is counted twice.
- [ ] Unresolved values are explicit and not zero.
- [ ] `scripts/validate_estimate.py` exits 0.

Validator output: {{validator_output}}

## 9. Confidence and open questions

Confidence: {{confidence_level}} ({{confidence_score}}). {{confidence_rationale}}

| ID | Question | Owner | Impact | Blocking |
|---|---|---|---|---|
| {{Q_ID}} | {{question}} | {{owner}} | {{impact}} | {{yes/no}} |

## 10. Assumptions

| ID | Assumption | Impact if false | Validated |
|---|---|---|---|
| {{ASM_ID}} | {{description}} | {{impact}} | {{yes/no}} |

## 11. Evidence index

| ID | Kind | Reference | Verified | Summary |
|---|---|---|---|---|
| {{EV_ID}} | {{kind}} | {{reference}} | {{yes/no}} | {{summary}} |

## 12. Customer-facing consistency check

- Customer estimate subtotal equals this subtotal: {{yes/no}}
- Customer estimate tax and total equal this tax and total: {{yes/no}}
- Assumptions and exclusions appear in the customer estimate: {{yes/no}}
- Internal AI usage or confidential findings excluded from the customer estimate: {{yes/no}}
