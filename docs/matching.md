# How names are matched to real things

Folder: `resolve/`. The technical name for this is entity resolution: deciding that two different pieces of text mean the same real thing.

## Aircraft

An aircraft ID matches exactly or not at all. `RD-107` and `RD-108` differ by one digit and are two different aircraft, so "close enough" would be wrong. A serial number is looked up on the roster to find its tail number.

## Parts

Part names are free text, so the matcher tries four kinds of evidence. The most reliable comes first, and it stops at the first success.

1. **Part number.** `2911011` and `29 1101 1` are both `29-1101-1`.
2. **Catalog name.** The name is rewritten in a standard form first. `PUMP, HYD` and `RH hyd pmp assy` both become `HYDRAULIC PUMP`.
3. **Known alias.** `data/part_aliases.csv` lists terms such as `EDP` (engine driven pump). Some aliases only apply within one aircraft system. `pump` means the hydraulic pump in chapter 29 and the fuel boost pump in chapter 28.
4. **Similar spelling.** RapidFuzz scores the name against every catalog part. A match needs a score of at least 88 out of 100 and a lead of at least 5 over the next part.

If none of these works, the name is **unresolved** and goes on a list for a person to decide.

## What an ATA chapter is

Aviation numbers aircraft systems the same way everywhere. Chapter 29 is hydraulics, 32 is landing gear and 53 is the fuselage. The matcher uses the chapter as a second piece of evidence.

## A bug the real data found

On the generated data, the first version made no wrong matches. On the real FAA data, it matched `SLAT TRACK` to `SEAT TRACK`, with a score of 90. Slats are on the wing. Seat tracks are in the cabin floor.

The fix was to require the aircraft system to agree. If a record says chapter 57 and the similar part belongs to chapter 53, the name stays unresolved.

## Precision and recall

The answer key makes two measurements possible.

- **Precision:** of the matches made, how many are right?
- **Recall:** of all the names, how many were matched correctly?

The matcher favors precision. A wrong match orders the wrong part and nobody notices. A missed match lands on a list where someone sees it.

About 4% of generated names are too vague to match, such as `see remarks`, so recall cannot reach 100%. More could be matched by adding an alias for every miss. That would only teach the matcher this one answer key, so it was not done.
