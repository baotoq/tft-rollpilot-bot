# CLI contract

```text
rollpilot inspect IMAGE [--json]
rollpilot recommend IMAGE --target NAME [--target NAME ...] [--json]
```

Each invocation processes one local screenshot. Quote names containing spaces. Validate command syntax, then recommendation targets, then the image. Reject target flags on inspection. A missing target list on recommend is a target validation error.

Default output is English. Print the source path and dimensions followed by five numbered lines showing each original pixel box and its champion name, Confirmed empty or Unknown. For recommend, append a decision and explanation. The positions in the explanation refer to the numbered lines.

| Specification label | English output | JSON outcome |
|---|---|---|
| Dừng | Stop | `stop` |
| Roll tiếp | Reroll | `reroll` |
| Chưa đủ thông tin | Insufficient information | `insufficient_information` |

On success exit 0 and write only to stdout. With `--json`, emit one UTF-8 object. Inspection omits `targets` and `recommendation`. Recommendation includes normalized canonical targets and all fields below. Coordinates and names are illustrative, independent of the eventual profile.

```json
{
  "image": "shop.png",
  "width": 1280,
  "height": 720,
  "profile_id": "example-en",
  "slots": [
    {"index": 1, "box": [160, 540, 180, 140], "state": "champion", "name": "Example A"},
    {"index": 2, "box": [350, 540, 180, 140], "state": "unknown", "name": null},
    {"index": 3, "box": [540, 540, 180, 140], "state": "empty", "name": null},
    {"index": 4, "box": [730, 540, 180, 140], "state": "champion", "name": "Example A"},
    {"index": 5, "box": [920, 540, 180, 140], "state": "champion", "name": "Example B"}
  ],
  "targets": ["Example A"],
  "recommendation": {"outcome": "stop", "reason": "Target found in slots 1 and 4.", "related_slots": [1, 4]}
}
```

For a no-match request, explain either “Check slots 2 and 5 again” with all actual unknown indices or “Checked all five slots and found no target”. Follow the [decision table](../data-model.md).

## Failures

Exit 2 for invalid requests, leave stdout empty and write one English diagnostic to stderr. JSON mode emits an error object on stderr, for example `{"error":{"code":"invalid_targets","message":"Unsupported target.","invalid_names":["Example X"]}}`. Never return a recommendation on failure.

| Code | Trigger and detail |
|---|---|
| `invalid_arguments` | Missing image argument or unsupported option |
| `invalid_targets` | Missing or empty list, blank entry or unsupported name. Include all offending raw entries in `invalid_names` and the text diagnostic. Use an empty array for no entries |
| `unreadable_image` | File absent, inaccessible or undecodable. Identify the path |
| `wrong_resolution` | Report actual width and height and required 1280 × 720 |
| `shop_not_found` | Shop frame or five-slot geometry could not be verified |

A missing or corrupt installed profile is a setup failure. Exit 1 with `profile_error` on stderr, following the same output rules.
