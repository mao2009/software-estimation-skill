# Estimate - Invoice CSV export

| Field | Value |
|---|---|
| Estimate | EST-2026-001 |
| Date | 2026-12-10 |
| Currency | USD |
| Validity | 30 days |

## 1. Scope

CSV export of the filtered invoice list, an inclusive date-range filter, Excel-compatible encoding, and verification of the existing finance-role protection.

| ID | Requested item | Included |
|---|---|---|
| REQ-001 | CSV export of the filtered invoice list | Yes |
| REQ-002 | Inclusive from/to date filter | Yes |
| REQ-003 | Excel-compatible encoding | Yes, subject to confirmation |
| REQ-004 | Finance-role permission and audit | Yes - existing behavior verified, no new implementation |

## 2. Not included

| ID | Item | Reason |
|---|---|---|
| EX-001 | Native XLSX export with formatting and formulas | The request asks for CSV; XLSX is a separate feature |
| EX-002 | Scheduled or emailed exports | Not requested |

## 3. Assumptions

| ID | Assumption | Impact if it does not hold |
|---|---|---|
| ASM-001 | The existing CSV writer can be reused | About 4 additional hours |
| ASM-002 | Invoice test fixtures exist | About 3 additional hours for fixture creation |
| ASM-003 | The finance-role guard already covers the invoice route | About 2 additional hours |

## 4. Effort summary

| Group | Hours |
|---|---|
| Analysis and design | 18.50 |
| Development | 10.00 |
| Quality assurance and verification | 17.00 |
| Documentation and environment | 2.00 |
| **Total effort** | **47.50** |

Work is quoted in person-hours of engineering effort, rounded up to 0.25 hours. The effort summary includes 5.50 hours of contingency for the identified risks.

## 5. Price

| Item | Amount |
|---|---|
| Hourly rate | 120.00 USD |
| Billing hours | 47.50 |
| Subtotal | 5,700.00 USD |
| Tax (10%) | 570.00 USD |
| **Total** | **6,270.00 USD** |

## 6. Maintenance classification

This request adds new behavior, so it is classified as a chargeable enhancement rather than work covered by a maintenance agreement.

| Item | Value |
|---|---|
| Request kind | Enhancement |
| Classification | Chargeable |
| Included hours | 0.00 |
| Chargeable hours | 47.50 |

## 7. Items for your confirmation

| ID | Question | Effect on the estimate |
|---|---|---|
| Q-001 | Which Excel version do you use, and is CSV with a UTF-8 BOM sufficient? | May change REQ-003 by up to 4 hours, or move the work to XLSX |
| Q-002 | Which delegated finance roles may export invoice data? | May change the permission matrix and tests |

## 8. Notes

- The estimate covers the work described above under the stated assumptions.
- New requirements or major scope changes are estimated separately.
- Unresolved items are marked as such and are not priced as zero.

---

## Email draft

Subject: Estimate EST-2026-001 - Invoice CSV export

Dear Customer,

Thank you for your request. Please find our estimate for the invoice CSV export below.

- Scope: CSV export, inclusive date filter, Excel-compatible encoding, existing permission check verified
- Total effort: 47.50 person-hours
- Subtotal: 5,700.00 USD
- Tax: 570.00 USD
- Total: 6,270.00 USD

The estimate is based on the assumptions and exclusions in the attached document. We would appreciate your confirmation of the Excel version and the permitted finance roles.

Best regards,
Example Consulting
