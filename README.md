# AI Film Director

An open-source, model-independent toolkit for planning and reviewing AI-generated film sequences. The current development release focuses on a recurrent production problem: separately generated shots can look convincing in isolation yet contradict one another when edited together.

![Local editor showing the included deliberately broken example](docs/editor-preview.png)

## What works today

- **Local visual shot planner**: create and edit shots, change the timeline, compare entry and exit states, repair continuity errors, open and save JSON plans, and export CSV. Runs in your browser with no external services.
- **Shot continuity checker**: compare declared entry and exit states across cuts, flag inconsistent locations, positions, wardrobe, props, movement, screen direction, lighting and sound.
- **Timeline validation**: detect missing frames, overlapping shots, invalid durations, duplicate shot identifiers and mismatches with the intended runtime.
- **Editable shot-list export**: create a CSV with timecodes, shot duration, action, camera and transition for use in a spreadsheet or editorial planning.
- **Model-neutral planning template**: describe shots before deciding which video-generation or 3D tool to use.

The tools run locally with Python 3.10 or newer and have no third-party software dependencies. They do not require an API key, upload creative assets, inspect footage, generate videos or charge generation credits.

## Quick start

Download the repository ZIP or clone it with `git clone https://github.com/rustamanjela01-ui/ai-film-director.git`. Open the extracted repository folder. Windows users may substitute `py -3` for `python`.

From the repository directory, launch the local editor:

```bash
python -m film_director editor
```

Your browser opens on a private loopback address. Stop the local server with Ctrl+C. See [editor guide](docs/editor.md). The existing command-line workflow remains available:

```bash
python -m film_director check examples/doorway.json
python -m film_director export examples/doorway.json shot-list.csv
python -m unittest discover -s tests -v
```

On systems where the Python executable is called `python3`, use it in place of `python`.

The working example is an original three-shot, eight-second sequence. A second example intentionally contains mistakes:

```bash
python -m film_director check examples/doorway_broken.json
```

The checker reports errors and warnings with the shot ID. Fix the source plan rather than silently suppressing an issue. A motivated difference across a cut can be documented with a field-level exception.

Optional flags: `--json` for machine-readable findings; `--strict` to treat unknown-state warnings as failures.

## Try a five-minute field test

Start with the [sample workflow](docs/field-test.md). Report an actual success, failure or confusing step using the field-test issue template; no private footage or account is required to use the tool. See the [roadmap](docs/roadmap.md) for proposed improvements, not promised features.

## Workflow

1. Define the dramatic purpose and intended runtime.
2. Select a master location, character identity, wardrobe and prop states.
3. Plan shots using fixed IDs and exclusive frame ranges.
4. Record the intended entry and exit state of each shot.
5. Run the checker, correct contradictions and export a shot list.
6. Generate or capture footage using your chosen tools.
7. Review the actual clips and edit by eye and ear; update the plan to reflect approved takes.

See [the JSON format](docs/shot-plan.md), [planning workflow](workflows/continuity-review.md), and [starter template](templates/shot_plan.json).

## Scope and limitations

The checker compares text labels exactly after trimming whitespace. It cannot infer whether two differently worded labels describe the same state; reviewers should use stable vocabulary. It also cannot detect actual continuity defects in generated clips, understand cinematographic intent, validate physical blocking, or prove an edit will work.

A clean report means only that the supplied metadata passes the implemented rules. It is not a certification of the footage. Integer, non-drop frame rates and a single contiguous picture timeline are currently supported.

## Development status

**0.2.0 release candidate.** The public toolkit is deliberately narrower than a complete AI-directing system. Future ideas include approved reference registries, blocking interchange, image thumbnails and asset manifest checks. These are not yet implemented.

The editor currently works with textual shot states and timing rather than image thumbnails or actual footage. The Windows Chrome browser and local API checks have passed the sample workflow, including real JSON/CSV downloads. Cross-browser and independent filmmaker testing are still pending. Hosted CI has not yet run.

Feedback, reproducible examples and suggested improvements are welcome. See [contribution guidelines](CONTRIBUTING.md).

## License

The software and documentation distributed in this repository are licensed under the [MIT License](LICENSE). This license applies to the published toolkit only; it does not grant rights to unpublished materials or third-party assets.
