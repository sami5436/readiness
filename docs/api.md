# The API

Folder: `api/`. The web app never talks to the database. It asks this API, and the API runs the SQL.

It is built with FastAPI, a Python library that turns a function into a web address. FastAPI also checks every input and writes its own documentation at `/api/docs`.

## Reading

| Address | What it returns |
| --- | --- |
| `GET /api/fleet` | Every aircraft, its status, and the open work that explains it |
| `GET /api/aircraft/RD-126` | One aircraft: open work, history, hours, repeat failures |
| `GET /api/downtime?by=part` | Lost hours ranked by part, condition or base |
| `GET /api/data-gaps` | What the data cannot say |
| `GET /api/work-orders/769/stock` | The bins that hold the part one order needs |
| `POST /api/questions` | An answer to a question in plain words. See [question-box.md](question-box.md). |

## Acting

| Address | What it does |
| --- | --- |
| `POST /api/work-orders/769/parts` | Moves parts from a bin to the order |
| `POST /api/work-orders/769/complete` | Marks the repair as finished |
| `POST /api/demo/reset` | Undoes every action, so a demo can start again |

Issuing a part does not change the aircraft's status. A pump on the workbench has not fixed anything. The status changes when the repair is finished.

## Two problems it has to handle

**Two people want the last pump.** Both could read "1 left" at the same moment and both take it. The API makes changes wait in line with a database lock, so the second person gets a clear refusal. A test sends 8 requests at once and checks that exactly one succeeds.

**Someone clicks twice.** Each attempt carries a random ID. If the same ID arrives again, the API returns the current order and does not take another part.

## One set of types

`models.py` describes every response. The web app's TypeScript types are generated from it. If a field is renamed in Python, the web app stops compiling until it is fixed there too.

## Not built yet

There is no sign in. Anyone who can open the app can issue a part. A real deployment needs accounts and a record of who did what.
