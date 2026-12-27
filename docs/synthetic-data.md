# How the synthetic squadron is made

No public source has a squadron's roster, work orders, stock and flight log. `python -m readiness generate` creates them in two steps.

## Step 1: simulate a clean squadron

`generate/simulate.py` walks through each aircraft's life one day at a time, from January 1, 2025 to January 15, 2026.

On each day:

1. If the aircraft is down, nothing happens.
2. If it is close to an inspection limit, an inspection opens and the aircraft goes down.
3. Otherwise it may fly, which adds hours.
4. Each flight has a 14% chance of a failure, which opens a repair order.

This keeps the sources consistent. The flight log never shows a flight by an aircraft that was down that day.

Three aircraft have a part that keeps failing, so the "recurring failures" question has real answers to find.

## Step 2: make it messy

`generate/mess.py` damages one value at a time.

| Mess | Example |
| --- | --- |
| Part names | `HYDRAULIC PUMP` becomes `hyd pump`, `PUMP, HYD` or `EDP` |
| Typos | One letter dropped, doubled or swapped |
| Vague names | `pump`, `see remarks` |
| Aircraft IDs | `RD-117`, `rd 117`, `117`, or the serial number |
| Dates | `2025-03-14`, `03/14/2025`, `14-Mar-25`, `20250314` |
| Conflicting date order | Maintenance writes month first. Flight operations writes day first. |
| Missing values | Blank dates, blank system codes |
| Duplicates | The same record typed twice, with different mess each time |

## The answer key

`answer_key.csv` records the truth for every messy row: the real aircraft, the real part, the real date, and whether the row is a duplicate.

The pipeline never reads it. Only the tests and the quality report do. That makes it possible to say how often the matcher is right, not only how often it found a match.

## Two fixed choices

- **The random seed is fixed.** Running the generator again gives the same files, byte for byte.
- **"Today" is fixed at January 15, 2026.** A question such as "what is due this week?" keeps one correct answer.

## A limit to know about

The same project wrote the mess and the matcher, so match scores here are kinder than they would be on a real customer's data.
