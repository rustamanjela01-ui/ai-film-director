# Changelog

## 0.2.0 — Release candidate

- Added a local visual shot planner with a timeline, shot details and live continuity review.
- Added shot creation, deletion, reordering, timeline reflow and previous-exit state copying.
- Added JSON import/download and CSV export using the same Python checks and serializer as the CLI.
- Added local-only HTTP interface, token and Origin checks, and API and UI-logic tests.
- Added contributor field-test guide, issue templates, security guidance and a proposed cross-platform CI workflow.
- Verified the sample workflow, downloads, reordering, reflow and responsive widths in Chrome on Windows. Added a local favicon to remove a cosmetic missing-resource error. Hosted CI and other browsers have not been verified.

## 0.1.0 — Development preview

- Added integer-frame shot planning and timeline validation.
- Added structured entry/exit continuity checks with documented exceptions.
- Added CLI reporting and CSV shot-list export.
- Licensed the public toolkit under MIT.
- Added original clean and deliberately broken examples, a template, documentation and automated tests.

No video-generation service or visual-analysis integration is included.
