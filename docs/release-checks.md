# Local release checks (2027-01-02)

- Python 3.12.16, Windows 11: 24 unit/API tests passed.
- Node editor logic smoke test passed.
- Chrome 159.0.8154.113 (Windows, isolated headless browser): actual clean sample 0 errors/0 warnings; deliberately broken sample 3 errors/1 warning; repaired using controls to 0/0.
- Added a shot, exported JSON and CSV, opened the saved JSON, reordered and deleted shots, reflowed the timeline and fit the target.
- Verified widths 1440, 1024 and 390px with no document-level horizontal overflow. At 390px long state values are clipped within single-line inputs and require scrolling within those fields; desktop remains recommended.
- Keyboard Tab from New plan to Open JSON worked. No page or resource errors in the final smoke test after adding a local icon.

This is a maintainer test using a synthetic example, not a testimonial or independent field test. Other browsers, hosted CI, and independent filmmaker feedback remain to be checked.
