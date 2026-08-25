# NigraniAI MPLADS — Pilot Scope Note

## Simple purpose
NigraniAI will help authorised MPLADS officers find works that may need attention early. It looks for unusual spending, project delays, similar nearby works, repeated invoice signals and missing asset evidence.

**Important:** NigraniAI does not declare anyone guilty of fraud. It gives officers a risk alert and evidence so that they can verify the work.

---

## 1. Pilot name
**NigraniAI MPLADS Risk Intelligence Pilot**

## 2. Pilot objective
To test whether an explainable AI platform can help MPLADS authorities identify and review high-priority work and fund-utilisation risks faster than manual monitoring alone.

## 3. Proposed pilot area
| Item | Proposed value |
|---|---|
| State | Gujarat |
| Main district | Vadodara |
| Future expansion | One additional Gujarat district after pilot validation |
| Pilot duration | 12 weeks |
| Demonstration portfolio | Up to 1,000 MPLADS works |
| Data period | 1 April 2023 onward, where authorised data is available |

## 4. Data used
For the SIH demonstration, NigraniAI uses **synthetic data only**. No real personal, vendor, payment or MPLADS operational data is used without official approval.

For a real pilot, the platform requests these authorised datasets:
1. Work and sanction register
2. Payment and expenditure register
3. Physical-progress and milestone register
4. Asset/inspection evidence
5. Official MoSPI dashboard portfolio export

## 5. Initial alerts included
| Code | Alert | Simple meaning |
|---|---|---|
| R-01 | Expenditure-progress mismatch | A lot of money is spent, but reported work progress is low. |
| R-02 | Cost outlier | The estimated cost looks unusually high compared with similar works. |
| R-03 | Delay risk | The work may miss its completion date or has not been updated recently. |
| R-04 | Potential duplicate work | A similar work may already exist nearby. |
| R-05 | Repeated invoice/payment signal | The same invoice or payment reference appears more than once. |
| R-06 | Evidence/compliance gap | Required evidence, progress record or asset proof is missing. |

## 6. Who uses it
| User | What they do |
|---|---|
| MoSPI / DIID | See national trends and high-risk concentration. |
| State Nodal Authority | Compare districts and escalate important issues. |
| District Authority | Verify alerts, request evidence and record corrective action. |
| Data Steward | Upload, validate and approve authorised data files. |
| Auditor | Review the evidence and complete audit trail. |
| MP Viewer | See constituency-level work status without sensitive payment details. |

## 7. Risk response time
| Risk level | Score | Expected response |
|---|---:|---|
| Low | 0–29 | Normal monitoring |
| Moderate | 30–59 | Review within 15 working days |
| High | 60–79 | District verification within 7 working days |
| Critical | 80–100 | Triage/escalation within 3 working days |

## 8. How success will be measured
The pilot is successful if it:
- imports at least 95% of intended records correctly;
- keeps mandatory data-field completeness above 90%;
- helps authorities review at least 80% of High/Critical alerts within the agreed time;
- makes alert explanations understandable to reviewers;
- reduces the amount of purely manual checking needed; and
- has no unauthorised access to sensitive data.

## 9. Responsible-AI rule
NigraniAI produces a **risk indicator**, not a fraud conclusion. A human authorised officer must review the evidence before any action is taken.

## 10. What is needed before a real government pilot
1. Approval from the relevant MoSPI/DIID and pilot authorities.
2. Authorised data-sharing arrangement.
3. Official data dictionary.
4. Secure login and hosting environment.
5. Human review of pilot alerts and calibration of the risk rules.
