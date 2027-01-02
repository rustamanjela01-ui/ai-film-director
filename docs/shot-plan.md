# Shot-plan format (schema 1)

A plan is one UTF-8 JSON object:

| Field | Type | Meaning |
| --- | --- | --- |
| schema_version | integer | 1 |
| title | string | Nonempty project title |
| fps | integer | 1–120; integer non-drop timecode only |
| target_frames | integer | Expected final length, positive |
| shots | array | Ordered, nonempty picture timeline |

Every shot is an object with unique nonempty string `id`; nonempty strings `scene`, `action`, and `camera`; integer `start_frame` and `end_frame` (exclusive); a `transition` object; and `entry` and `exit` state objects. The first frame is 0. For adjacent shots, the current start equals the preceding exclusive end.

Each state contains these fields, expressed as consistent strings or null for unknown:
- `location`: established space ID.
- `position`: actor(s) or key subject position relative to the fixed geography.
- `costume`: wardrobe ID and temporary state.
- `prop`: ownership, location and condition of important props.
- `movement`: action phase or defined pose.
- `screen_direction`: intended directional relation, not camera position.
- `lighting`: declared lighting setup or state.
- `sound`: intended ambient or relevant sound continuity.

Use a stable label or ID for each state. A missing, blank or "UNKNOWN" value produces a warning instead of a fabricated comparison. Use an explicit label such as "not applicable" only when the field genuinely does not apply. For scenes with many actors, the current text field can carry a consistent summary; per-entity structured state is a future enhancement.

## Transitions

The first shot has `{"type":"start"}`. A continuous edit uses `{"type":"cut"}`. The checker compares the previous exit with the current entry. An intentional time discontinuity or move to a different scene uses `time_jump` or `scene_change` respectively, with a nonempty `reason`; continuity equality is not checked at those boundaries, but image timing is still checked.

When an individual state is deliberately different across a continuous cut (for example, an intentionally motivated screen-direction reversal), use:

```json
{"type":"cut", "exceptions":{"screen_direction":"A neutral shot has already re-established the axis."}}
```

Exceptions must name a supported state field and explain the reason. An accepted difference is still listed in the report as an informational finding. Do not use exceptions to hide unapproved drift.

## CLI results

- 0: no errors (or, with strict mode, no errors or warnings).
- 1: validation errors, or warnings in strict mode.
- 2: an unreadable plan, invalid JSON, or failed export/usage.

Export refuses plans containing errors. It allows warnings, which still require a human review. The exported duration is derived from frame count and rounded for display. Frame indices remain authoritative. CSV export prefixes formula-like strings with an apostrophe as a precaution. Inspect untrusted exports before opening them in spreadsheets.
