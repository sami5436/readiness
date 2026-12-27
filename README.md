# Readiness

A fleet maintenance and readiness platform for a fictional aviation squadron.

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

## Documentation

Read [docs/overview.md](docs/overview.md) first. It links to a detailed page for each part of the system.
