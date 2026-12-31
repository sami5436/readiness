# The web app

Folder: `web/`. Start it with `make api` and `make web`, then open `http://localhost:5173`.

## The pages

| Page | The question it answers |
| --- | --- |
| Status board | Which aircraft can fly today, and why not the others? |
| Aircraft | What has happened to this one, and what is due next? |
| Downtime | Which parts and failure types cost the most time? |
| Ask | Anything else the records can answer |
| Data gaps | What is missing from the other pages? |

## Fixing an aircraft

1. On the status board, press **Issue part** next to a repair.
2. Pick the bin to take it from. The stock goes down by that amount.
3. The repair now says it is ready to install. The aircraft is still grounded.
4. Press **Finish repair**. The aircraft becomes mission capable, and the count at the top goes up.

**Reset demo data**, at the bottom, undoes everything.

## Why it looks this way

The design comes from aircraft maintenance paperwork, because that is what the officer already reads.

- **The marks.** On US military maintenance forms, a red cross means the aircraft may not fly, and a diagonal line means it flies with a known defect. The board uses the same marks. Each one also has a text label, so nobody has to rely on color.
- **The green** is the color of the primer painted inside aircraft.
- **The typeface** is B612, which Airbus commissioned for cockpit screens.
- **Ruled lines, no cards.** The officer compares rows, and lines make rows easy to compare.

## Being honest on screen

- If an open work order cannot be tied to an aircraft, the status board says so above the list.
- "Part not identified" is the largest group on the downtime page. It has a hatched bar, because it is a gap in the data and not a real part.
- Estimated downtime says "About".

## How the code is arranged

| Folder | What is in it |
| --- | --- |
| `src/pages/` | One file per page |
| `src/components/` | Pieces that pages share |
| `src/api/` | The only code that talks to the API, and the generated types |
| `src/format.ts` | Turns codes and dates into words |
| `src/styles.css` | All of the styling |
