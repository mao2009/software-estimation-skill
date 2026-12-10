# Estimate - {{case_title}}

| Field | Value |
|---|---|
| Estimate | {{estimate_id}} |
| Date | {{date}} |
| Currency | {{currency}} |
| Validity | {{validity_period}} |

## 1. Scope

{{scope_summary}}

| ID | Requested item | Included |
|---|---|---|
| {{REQ_ID}} | {{title}} | {{yes/partial}} |

## 2. Not included

| ID | Item | Reason |
|---|---|---|
| {{EX_ID}} | {{description}} | {{rationale}} |

## 3. Assumptions

| ID | Assumption | Impact if it does not hold |
|---|---|---|
| {{ASM_ID}} | {{description}} | {{impact_if_false}} |

## 4. Effort summary

| Group | Hours |
|---|---|
| {{customer_group}} | {{hours}} |
| **Total effort** | **{{total_hours}}** |

Work is quoted in person-hours of engineering effort, rounded up to {{rounding_increment}} hours.

## 5. Price

| Item | Amount |
|---|---|
| Hourly rate | {{hourly_rate}} {{currency}} |
| Billing hours | {{rounded_hours}} |
| Subtotal | {{subtotal}} {{currency}} |
| Tax ({{tax_rate}}) | {{tax}} {{currency}} |
| **Total** | **{{total}} {{currency}}** |

## 6. Maintenance classification

{{maintenance_rationale}}

| Item | Value |
|---|---|
| Request kind | {{request_kind}} |
| Classification | {{classification}} |
| Included hours | {{included_hours}} |
| Chargeable hours | {{chargeable_hours}} |

## 7. Items for your confirmation

| ID | Question | Effect on the estimate |
|---|---|---|
| {{Q_ID}} | {{question}} | {{impact}} |

## 8. Notes

- The estimate covers the work described above under the stated assumptions.
- New requirements or major scope changes are estimated separately.
- Unresolved items are marked as such and are not priced as zero.

---

## Email draft

Subject: Estimate {{estimate_id}} - {{case_title}}

Dear {{customer_contact}},

Thank you for your request. Please find our estimate for {{case_title}} below.

- Scope: {{scope_summary_short}}
- Total effort: {{total_hours}} person-hours
- Subtotal: {{subtotal}} {{currency}}
- Tax: {{tax}} {{currency}}
- Total: {{total}} {{currency}}

The estimate is based on the assumptions and exclusions in the attached document. We would appreciate your confirmation of {{open_items_short}}.

Best regards,
{{sender_name}}
