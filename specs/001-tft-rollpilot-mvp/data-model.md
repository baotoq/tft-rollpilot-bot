# Data model — TFT RollPilot MVP

## Recognition profile

One immutable profile groups `profile_id`, TFT Mobile `release`, `set`, `locale` (English), `width` (1280), `height` (720), `catalog`, anchor references and search bounds, five reference boxes, visibility regions and calibrated score, margin and geometry limits. Each catalog entry links a unique canonical display name to one or more reference crops. The profile also links confirmed empty references. Validate template dimensions, nonzero variance, catalog uniqueness after normalization and reference coverage before freezing the profile.

## Screenshot and shop

A screenshot has a local `image` path and decoded pixel dimensions. An unreadable file ends the request before dimension checks. A size mismatch ends it before localization. Missing anchors, inconsistent offsets or invalid box geometry yield a shop localization error. Never resize, pad or infer a sixth slot. A located shop owns exactly five slot results.

| Slot field | Constraint |
|---|---|
| `index` | Integer 1 through 5, once each in increasing screen order |
| `box` | Integer array [x, y, width, height] in original pixels, top-left origin, right and bottom exclusive. Positive extents inside the raster. Each right edge is at or before the next left edge |
| `state` | Exactly one of `champion`, `empty`, `unknown` |
| `name` | Canonical catalog name for champion, JSON null otherwise |

Confirmed empty counts as known. Obscured, blurred, unfamiliar and ambiguous content remains unknown even when other slots are readable.

## Target list

Preserve raw input for error reporting. Apply `strip().casefold()` to each supplied name and catalog key. Keep internal spaces, punctuation and accents. Reject missing lists, blank entries and every name outside the catalog. A mixed valid and invalid list fails as a whole. Resolve to canonical names and deduplicate in first-seen order. Inspection bypasses this step.

## Recommendation

The pure function `decide(slots, targets)` receives a valid five-slot sequence and a nonempty canonical target collection. Compute M as all matching slot indices and U as all unknown indices, both in screen order. Return one outcome with a reason and related indices.

| Priority | Condition | Outcome | Related slots | Reason |
|---|---|---|---|---|
| 1 | M nonempty, regardless of U | `stop` | M | All observed target positions, including repeated champions |
| 2 | M empty and U nonempty | `insufficient_information` | U | Every slot requiring another look |
| 3 | Both empty | `reroll` | 1–5 | All five checked with no match |

A failed request returns only an error. Successful inspection ends after classification. Successful recommendation includes the same five slots and one decision. No outcome triggers a device action.
