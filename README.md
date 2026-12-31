# Readiness

A fleet maintenance and readiness platform for a fictional aviation squadron.

**Try it: [readiness-eosin.vercel.app](https://readiness-eosin.vercel.app)**

![A part is issued to a grounded aircraft, the repair is finished, and the count of mission capable aircraft goes from 26 to 27](docs/media/m2-tour.gif)

[Watch it as a video](docs/media/m2-tour.mp4)

## The customer problem

A maintenance officer runs a squadron of 40 aircraft. The data they need lives in
separate systems that do not talk to each other:

- The fleet roster is a spreadsheet.
- Maintenance work orders come from one system, with free-text part names.
- The supply system lists parts under its own numbers.
- Flight hours are logged by a different office, with a different aircraft ID format.
- Industry failure history sits in a public FAA database that nobody has time to read.

So the officer cannot quickly answer basic questions:

1. Which aircraft are mission capable today?
2. Which parts are driving downtime?
3. Which failures keep coming back?

Today, each answer takes hours of copying between spreadsheets, and two people can
reach two different answers. Readiness joins the sources into one model that the
officer can query, and it reports what it could not match instead of hiding it.

## Status

Milestones 1 and 2 of 4 are done and live: the data pipeline, the database, the API and the web app. The question box is built and scored, but not live yet.

## Architecture

```mermaid
flowchart LR
    subgraph sources [Sources]
        faa["FAA reports<br/>real, public"]
        squadron["Roster, work orders,<br/>inventory, flight log<br/>generated"]
    end
    subgraph pipeline [Python pipeline]
        ingest["Ingest<br/>exact copy"] --> clean["Clean<br/>dates, IDs, codes"] --> resolve["Match<br/>aircraft and parts"]
    end
    subgraph postgres [Postgres]
        raw[(raw)]
        ops[(ops)]
        quality[(quality)]
    end
    faa --> ingest
    squadron --> ingest
    ingest --> raw
    raw --> clean
    resolve --> ops
    resolve --> quality
    ops --> api["FastAPI"]
    api <--> app[("app<br/>people's actions")]
    api <--> web["React web app"]
    ops --> ask[("ask<br/>views for the model")]
    ask --> api
    api <-->|"question in, query out"| model["Language model"]
```

## Ontology

The model has five main objects. [docs/data-model.md](docs/data-model.md) lists every table and the rules the database enforces.

```mermaid
erDiagram
    AIRCRAFT ||--o{ WORK_ORDER : "is repaired under"
    AIRCRAFT ||--o{ INSPECTION : undergoes
    WORK_ORDER ||--o| FAILURE : fixes
    WORK_ORDER ||--o| INSPECTION : completes
    WORK_ORDER }o--o{ PART : needs
    PART ||--o{ FAILURE : "fails in"
```

## Data quality

These tables come from the last full run. `make run` rewrites them.

<!-- quality:start -->
| Source | Ingested | Out of scope | Duplicates removed | Quarantined | Loaded |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fleet roster | 43 | 0 | 3 | 0 | 40 |
| Work orders | 815 | 0 | 38 | 37 | 740 |
| Parts inventory | 94 | 0 | 4 | 1 | 89 |
| Flight log | 4,362 | 0 | 93 | 47 | 4,222 |
| FAA reports | 67,655 | 47,057 | 143 | 0 | 20,455 |

| Names matched | Values | Matched | Unresolved | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| FAA reports: part | 20,455 | 7,447 | 13,008 | not measured | not measured |
| Flight log: aircraft | 4,269 | 4,222 | 47 | 100.0% | 98.9% |
| Parts inventory: part | 90 | 89 | 1 | 100.0% | 98.9% |
| Work orders: aircraft | 777 | 749 | 28 | 100.0% | 96.4% |
| Work orders: part | 611 | 539 | 72 | 100.0% | 88.2% |

Known gaps that could make an aircraft look healthier than it is:

- Open work orders with no known aircraft: 1
- Flight hours with no known aircraft: 136.7 (against 13,638.2 loaded)
<!-- quality:end -->

How to read them:

- **Precision** is the share of matches that are right. **Recall** is the share of all values that were matched correctly.
- Precision and recall come from an answer key that the generator writes and the pipeline never reads.
- I wrote both the generated mess and the matcher. Expect lower scores on a real customer's data.
- The FAA data has no answer key, so its accuracy is not measured. Most unresolved FAA names are structural items, such as `ANGLE`, that are not in the 65-part catalog.

## Question box accuracy

The question box turns plain words into a database query. The model never sees the results, so every number comes from Postgres. [docs/question-box.md](docs/question-box.md) explains how it works and how a bad query is stopped.

`make eval` asks 48 questions and compares each answer with a reference query written by hand. Seven of them have no answer in the records, and the only right reply is to decline.

<!-- questions:start -->
Model: `openai/gpt-oss-120b`. Accuracy: **94%**.

| Topic | Correct | Questions |
| --- | ---: | ---: |
| Fleet | 8 | 8 |
| Inspections | 5 | 5 |
| Open work | 6 | 6 |
| Downtime | 6 | 7 |
| Failures | 5 | 6 |
| Flights | 4 | 4 |
| Stock | 2 | 3 |
| Airlines | 2 | 2 |
| Must decline | 7 | 7 |
| **All** | **45** | **48** |
<!-- questions:end -->

## Data sources

| Source | Origin |
| --- | --- |
| FAA Service Difficulty Reports, 2025 | [FAA download page](https://www.faa.gov/av-info/download_SDR), 67,655 reports |
| Roster, work orders, inventory, flight log | Generated by `python -m readiness generate` |

The squadron flies aircraft derived from the 737, so FAA reports on the 737-700, 737-800 and 737-900 are relevant to it. Those reports describe real airline aircraft. A database rule stops them from ever being linked to the squadron's fictional aircraft.

## Run it

You need Python 3.14, Postgres 17, Node 22 and pnpm.

```sh
createdb readiness
createdb readiness_test
make setup
make data    # downloads the FAA file, 33 MB
make run     # builds the database and prints the quality report
make api     # starts the API on port 8000
make web     # starts the web app on port 5173, in a second terminal
make check   # lint, types and tests
make eval    # scores the question box, needs MODEL_API_KEY in .env
```

To use another database, set `DATABASE_URL`.

## Tradeoffs

- **Unresolved beats wrong.** The matcher leaves a name unresolved when two parts are plausible. A wrong match orders the wrong part and nobody notices.
- **Rules and spelling scores, not a language model, for matching.** They are free, give the same answer every time, and can be explained to the customer. The cost is that slang such as `lube pump` needs a person to map it once.
- **Rebuild everything on each run.** It takes a few seconds and cannot drift. It would not suit a source with millions of rows a day.
- **One shared demo, no logins.** Anyone with the link can issue a part, and anyone can reset the demo. The API's database login can read the squadron's records but cannot change them. A real deployment needs accounts and a record of who did what.
- **Vercel Services is in beta.** It deploys the web app and the Python API together at one address. If it changes, each part can move to its own project.
- **One model call per question.** A model that explores the database in steps could handle harder questions, but it would use several times the calls. One call fits a free plan and is easy to check.
- **Generated squadron data.** Real squadron records are not public. Generating them gave me an answer key, but it makes the scores kinder than real life.
- **NTSB data left out.** It covers accidents, not maintenance, so it does not help answer the officer's three questions.

## What I would build next in a real deployment

- A review screen where a mechanic maps an unresolved name once and the matcher remembers it.
- A check of flight log hours against the aircraft hours written on each work order, to find missing flights.
- Scheduled loads from the live systems in place of file exports.

## Documentation

Read [docs/overview.md](docs/overview.md) first. It links to a detailed page for each part of the system.
