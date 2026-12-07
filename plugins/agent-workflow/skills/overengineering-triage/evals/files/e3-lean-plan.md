# Plan: add a `--json` flag to `report`

## Request

"Add a `--json` option to our internal `report` command so the CI job can parse the output. Keep the table output as the default." The tool is used by our team of five. `CONTRIBUTING.md` says every new option needs a test.

## Steps

1. In `cli.py`, add a `--json` flag to the `report` subparser.
2. When the flag is set, print `json.dumps(result, indent=2)` instead of calling `render_table(result)`. `result` is already a list of plain dicts.
3. In `tests/test_report.py`, add one test that runs `report --json` on the existing fixture and checks that the output parses and has the expected keys. The existing table test stays as it is.
4. Add the flag to the `report` section of `README.md`.
