# Five-minute field test

This early-stage toolkit checks the *declared shot plan*, not rendered images. You do not need an AI video subscription, private footage, or a model API.

## Try it

1. Download the source archive or clone the public repository. Open its directory.
2. Start the editor using `python -m film_director editor` (Python 3.10+).
3. Open **Continuity errors**. Expected result: three errors and one warning.
4. Select S02, set its start frame to 72, and choose **Use previous exit**. Select S03 and choose **Use previous exit**. Expected result: no remaining errors or warnings.
5. Save JSON and export CSV. Open the CSV in a spreadsheet or text editor; it should contain three shots totaling 192 frames at 24 fps.
6. Optionally, create a new plan for a small, original scene of your own. Avoid uploading confidential information.

## Share what happened

Open a [field-test issue](https://github.com/rustamanjela01-ui/ai-film-director/issues/new?template=field_test.md) if you want to share your experience. Report failures and friction as well as successes. Do not post client materials, proprietary prompts, or personal data.

Useful feedback includes whether you could start the editor, fix a declared continuity mismatch, export an editable shot list, and whether the checks would help before spending time generating footage. We welcome concrete counterexamples and suggestions. A star, a repository visit, or a download by itself does not establish use.
