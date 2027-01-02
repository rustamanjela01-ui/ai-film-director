# Local visual editor

## Start

Install Python 3.10 or later. No additional Python packages or API keys are required.

From the repository root:

```bash
python -m film_director editor
```

On Windows, if needed, use `py -3 -m film_director editor`. On macOS or Linux, use `python3` if `python` is unavailable. If a browser does not open, copy the displayed loopback URL into a browser on the same computer. Stop the terminal process with Ctrl+C.

Optional flags: `--port 8765` selects a particular local port; `--no-browser` prints the URL without opening a browser.

## Work with shots

1. Open the included clean or deliberately broken sample, create a new plan, or open a schema-1 JSON plan.
2. Set project title, integer frame rate and target runtime in frames.
3. Select a shot from the timeline or list. Edit its ID, scene, frame range, action, camera, transition and entry/exit states.
4. **Use previous exit** copies all eight declared previous exit values into the selected shot entry. Review each value, since intended state changes are an editorial decision.
5. **Add shot** appends a two-second shot at the prior end, copying the exit state. When the old target exactly matches the previous end, it also extends the target; otherwise it preserves the stated target.
6. Move shots with the arrow buttons. Reordering reflows the frame ranges, preserving individual lengths, and updates the required positional Start transition. Review other transition intentions after moving shots.
7. Delete removes the shot but does not silently close the gap. **Reflow cuts** rebuilds contiguous frame ranges while preserving lengths. **Fit target to timeline** explicitly matches the target to the latest declared end.
8. Check the review panel for errors and warnings. Select an issue to navigate to its shot. Use an exception only for a deliberately motivated state difference at a cut.
9. **Save JSON** downloads your editable plan; **Export CSV** downloads the shot list when no errors remain. Unknown states still require review even if export is enabled.

The editor does not overwrite your source file. Opening a new plan with unsaved changes prompts for confirmation. Use Save JSON frequently; closing the local process does not persist unsaved plans.

## Boundaries

- This is a textual shot-metadata editor with a visual timeline, not a video editor or image storyboard canvas. There is no clip upload, shot-thumbnail attachment, video generation, automatic visual recognition or physical blocking analysis.
- Uses the same validation engine and CSV serialization as the command line. Integer non-drop frame rates are supported.
- The editor accepts schema 1 plans with up to 1,000 shots and a 2 MiB JSON limit. The normal CLI has its own input constraints.
- The HTTP server listens only on 127.0.0.1. It serves fixed local assets and samples, processes supplied plans in memory and does not expose general filesystem reads or writes. Do not expose it to the network through a proxy or port forwarding.
- A plan that passes the checker still needs visual and audio review against actual footage.

## Development checks

```bash
python -m unittest discover -s tests -v
node tests/ui_logic.test.cjs
```

The second command is optional and requires Node 18+ and an available Python executable (set the PYTHON environment variable if necessary). It checks editor logic in a simulated DOM connected to the real local HTTP API, **not** the rendered browser interface.

Before release, open the browser editor and review:
- At a normal desktop width and at a narrow window, ensure all labels and controls are readable.
- The clean example should report 0 errors and 0 warnings; the broken example should report 3 errors and 1 warning.
- Select S02 in the broken example, change its start frame to 72, and use previous exit. Then select S03 and use previous exit. The report should become clean.
- Save the plan as JSON, reopen it, and export CSV; inspect the downloaded files.
- Add a shot, complete its action and camera, check the duration and test moving and deleting shots.
- Confirm that no text overflows and controls are accessible via keyboard.

