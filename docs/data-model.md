# The data model

This page describes the final tables. The word "ontology" means the same thing: the list of real things the system knows about, and how they relate.

```mermaid
erDiagram
    AIRCRAFT ||--o{ FLIGHT : flies
    AIRCRAFT ||--o{ WORK_ORDER : "is repaired under"
    AIRCRAFT ||--o{ INSPECTION : undergoes
    WORK_ORDER ||--o| FAILURE : fixes
    WORK_ORDER ||--o| INSPECTION : completes
    WORK_ORDER ||--o{ WORK_ORDER_PART : needs
    PART ||--o{ WORK_ORDER_PART : "is needed by"
    PART ||--o{ FAILURE : "fails in"
    PART ||--o{ STOCK : "is stored as"
    PART ||--o{ PART_ALIAS : "is also written as"
```

## The objects

| Object | What one row means |
| --- | --- |
| Aircraft | One aircraft on the roster, with its hours on January 1, 2025 |
| Part | One kind of part, such as a hydraulic pump. Not one physical pump. |
| Work order | One job on one aircraft: a repair or an inspection |
| Failure | One part that broke, from our work orders or from the FAA |
| Inspection | One completed 100-hour or 500-hour inspection |
| Flight | One flight and its hours |
| Stock | One storage bin, the part in it, and how many are left |
| Part alias | One spelling that was matched to a part |

## Rules the database enforces

Postgres refuses any row that breaks one of these rules.

- A work order, flight or inspection must belong to an aircraft on the roster.
- An FAA failure can never point at one of our aircraft. A squadron failure must.
- An open work order has no closed date.
- An order cannot close before it opens.
- Stock cannot go below zero.

## Choices worth knowing

**Aircraft hours are calculated, not stored.** `ops.aircraft_hours` adds logged flights to the starting hours. A stored total could disagree with the flights.

**A failure can have no part.** When the part name is unresolved, the failure is still real, so it stays, along with the original text.

**Estimated downtime is marked.** If a closed order has no reported downtime, the pipeline estimates it from the open and close dates and sets `hours_down_is_estimate`. If a date is missing too, the downtime stays missing.

## What happened to each row

Every source row gets exactly one entry in `quality.row_outcome`:

| Outcome | Meaning |
| --- | --- |
| Loaded | It is in the final tables |
| Duplicate | Another row describes the same record, and that row was kept |
| Quarantined | It lacks something essential, such as a known aircraft. The reason is recorded. |
| Out of scope | An FAA report about a different aircraft type |

`quality.unresolved` lists the names nobody could match, most common first.
