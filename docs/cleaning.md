# How values are cleaned

Folder: `clean/`. These are small functions that take text and return a typed value. They never touch the database, so they are easy to test.

One rule covers all of them: **text that cannot be read becomes "missing", never a guess.**

## Dates

Four styles can only be read one way, such as `2026-03-04` and `04-Mar-26`.

Slash dates are the hard case. `03/04/2026` is March 4 in the maintenance system and 3 April in the flight log. Nothing in that one value tells you which.

The rest of the file does. `03/25/2026` must be month first, because there is no month 25. `infer_slash_order` looks through a whole source for dates like that:

- If all the proof points one way, the source uses that order.
- If there is proof of both orders, or none, every slash date in the source becomes missing.

## Aircraft IDs

`parse_aircraft_id` turns `rd 107`, `107`, `#107` and `RD-1O7` (typed with the letter O) into `RD-107`. It also recognizes serial numbers such as `S/N 33817`.

`RD-10?` stays unread. It could be any of ten aircraft.

This step only standardizes the text. Whether `RD-917` is a real aircraft is decided in the matching step.

## Codes and numbers

| Column | Raw examples | Clean value |
| --- | --- | --- |
| Impact | `NMC`, `nmc`, `N` | `NMC` |
| Work type | `100 HR INSP`, `INSP 100H` | `100HR` |
| Condition | `LEAK`, `leaks fluid` | `LEAKING` |
| Money | `$33,330.85` | `33330.85` |

NMC means "not mission capable": the aircraft cannot fly. PMC means "partially mission capable": it can fly some missions.

Hours and money use Python's `Decimal` type, not floating point. Adding 0.1 ten times in floating point does not give exactly 1, and flight hours get added thousands of times.

## Duplicates

The same record is often typed twice with different spelling, so comparing whole rows would miss it. `remove_duplicates` compares a key instead:

| Source | Two rows are the same record when they share |
| --- | --- |
| Roster | Tail number |
| Work orders | Work order number |
| Inventory | Bin |
| Flight log | Aircraft, date and departure time |
| FAA reports | All 76 columns except the report number and filing date |

It keeps the row with the fewest missing values. On a tie, it keeps the first.

### A bug the real data found

The first version compared FAA reports on date, system, model, part and description. It removed 256 reports. Comparing every column finds only 143. The other 113 were real failures: airlines often file one report per part and paste the same description into each one.

## FAA model codes

The FAA file covers every aircraft type. The pipeline keeps reports for the 737-700, 737-800 and 737-900, the family the squadron flies. The FAA writes a 737-8H4 as `7378H4`. A bare `7378` is a newer 737 MAX, so it is left out.
