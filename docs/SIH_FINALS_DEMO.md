# NigraniAI MPLADS — SIH Finals Demonstration

**Duration:** 3 minutes 30 seconds  
**Rule:** Never call an alert “fraud”. Say “risk indicator requiring authorised verification”.

## 1. Opening — 0:00 to 0:25
“Across MPLADS, authorities must monitor sanctions, estimates, payments, physical delivery and assets at scale. NigraniAI connects these records, identifies early risk signals and gives the authorised officer an explainable action path.”

## 2. Command Centre — 0:25 to 0:55
Open National Command Centre. Point to portfolio KPIs, fund flow, priority queue and risk map.

**Say:** “This is not a chart-only product. Every priority signal is connected to a work, evidence records and an auditable workflow.”

## 3. Ingest a source — 0:55 to 1:25
Open **Data Control Centre**. Select **Work and Sanction Register**, upload `data/sih_demo/work_register.csv`.

**Say:** “Data is staged, validated and approved before it influences a risk score. The system preserves batch history, accepted/rejected counts and the acting officer.”

## 4. AI detection — 1:25 to 2:15
Open Risk Workbench and review **Community Road Ward 12**.

**Say:** “The model sees 92 percent expenditure with 35 percent physical progress. It also finds a related road 130 metres away using location plus title similarity. This is not an accusation; it is a high-priority field-verification case.”

Then review **Drinking Water Pipeline**.

**Say:** “The payment graph signals a repeated invoice reference. The officer can see the evidence, request records, assign verification or escalate.”

## 5. Governance — 2:15 to 2:50
Open AI Governance. Change the demo role to District Authority.

**Say:** “NigraniAI applies geography and role scope. The district team sees its assigned review space, while MoSPI can view national intelligence. Human review remains mandatory.”

## 6. Close — 2:50 to 3:30
“NigraniAI converts fragmented scheme records into timely, explainable and accountable action. It supports early intervention, reduces manual monitoring effort and improves confidence that MPLADS funds translate into verified community assets.”

## Seeded demo scenarios
| Scenario | Input dataset | Evidence | Expected output |
|---|---|---|---|
| Financial-progress mismatch | work register | 92% expenditure; 35% physical progress | High/critical priority alert |
| Potential duplicate work | asset inspection + work register | 130m distance; similar road title | Duplicate candidate for field verification |
| Repeated invoice | financial payments | `INV-44902` appears twice | Payment pattern alert |
| Incomplete evidence | asset/inspection | absent or pending evidence | Evidence-gap signal |
