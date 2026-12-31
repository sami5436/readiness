# Overview

Start here. This page explains the whole project in plain words. The other files in this folder go deeper on one topic each.

## The problem

A squadron has 40 aircraft and one maintenance officer. The officer needs to know which aircraft can fly today, which parts cause the most lost time, and which failures keep coming back.

The answers exist, but they are spread over five sources that disagree with each other. One system calls an aircraft `RD-117`. Another calls it `117`. A third uses its serial number. One mechanic writes `hyd pump` and another writes `Hydraulic Pmp`, and they mean the same part.

## What the project does

1. It reads every source.
2. It cleans the values, such as dates in five formats.
3. It works out which records talk about the same aircraft or the same part.
4. It stores the result in one database with clear relationships.
5. It reports what it could not match, so nobody trusts a number more than they should.

A web app sits on top of that database. It includes a question box, where a language model writes the database query and Postgres works out the answer.

## How data moves

```mermaid
flowchart LR
    files["5 source files"] --> raw["Raw tables<br/>exact copy"]
    raw --> clean["Clean values<br/>dates, IDs, numbers"]
    clean --> match["Match names<br/>to real aircraft and parts"]
    match --> model["Final tables"]
    match --> queue["Unresolved list<br/>for a human"]
```

## The five sources

| Source | Real or generated | What it holds |
| --- | --- | --- |
| FAA Service Difficulty Reports | Real, public | Part failures reported by US airlines |
| `fleet_roster.csv` | Generated | The 40 aircraft |
| `work_orders.csv` | Generated | Repairs and inspections |
| `parts_inventory.csv` | Generated | Parts on the shelf |
| `flight_log.csv` | Generated | Every flight and its hours |

The squadron is fictional. The FAA reports describe real airline aircraft, so the project never links them to the squadron's aircraft.

## Status

| Milestone | What it adds | State |
| --- | --- | --- |
| M1 | Data pipeline and database | Done |
| M2 | Web app: status board, aircraft pages, downtime, issuing parts | Done |
| M3 | Question box that answers from the data, with a scored test set | Built and scored, not live yet |
| M4 | One-command setup, scored tests in CI, demo video | Not started |

## Read next

- [tools.md](tools.md) explains each technical tool and why it is here.
- [pipeline.md](pipeline.md) explains each pipeline step in order.
- [data-model.md](data-model.md) explains the final tables and how they connect.
- [api.md](api.md) explains how the web app reads and changes data.
- [question-box.md](question-box.md) explains how a question becomes an answer, and what stops a bad query.
- [web-app.md](web-app.md) explains the pages and why they look the way they do.
- [deployment.md](deployment.md) explains how the live site runs.
- [cleaning.md](cleaning.md) explains how messy values become usable ones.
- [matching.md](matching.md) explains how different names are matched to one real part.
- [synthetic-data.md](synthetic-data.md) explains how the fake squadron is made.
