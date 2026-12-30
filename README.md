<div align="center">

<img src="assets/banner.svg" alt="WarmStepAtlas · Catch scheduler off-by-one and restart errors." width="100%">

**Distinguish a resumed learning-rate schedule from a warmup that restarted at zero.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/WarmStepAtlas/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

**One-minute check** · Python 3.11+ · Run from the checkout · Standard library only

Training resumes at global step 3. The next three rates should be 0.75, 0.5 and 0.25. The log instead contains 0, 0.5 and 1, exactly the original warmup sequence.

```bash
python warmstepatlas.py examples/resume.json --json
```

[Input](examples/resume.json) → [Full report](examples/resume.report.json) · `REVIEW` · exit `1`.

Input

```json
{"peak":1,"floor":0,"warmup":2,"total":7,"decay":"linear","resume_step":3,"records":[{"step":0,"lr":0},{"step":1,"lr":0.5},{"step":2,"lr":1}]}
```

Reported `summary`

```json
{
  "observations": 3,
  "mismatches": 2,
  "max_abs_error": 0.75,
  "best_offset": "0",
  "resume_step": 3,
  "restart_mismatches": 0,
  "matches_restart_only": true
}
```

## How to interpret a restart match

Set `resume_step` to the global optimizer step of the first local update. Each record uses a zero-based local step. The global step is `resume_step + step` and must be below the original `total`. Keep the original peak, warmup, floor and decay. The trace includes both local and global step numbers.

`matches_restart_only` is true when all logged rates fit a schedule starting at zero but at least one misses the resumed schedule. Constant or sparse logs may fit both and cannot diagnose a restart. The decision always tests the intended global schedule. Omit the option for logs already using global steps.

Open the [interactive demo](demo/index.html) locally and select **Resume** to edit and rerun this case.

## Why WarmStepAtlas?

- Warmup starts one update early.
- A resumed run shifts the schedule.
- The logged rate belongs to the next step.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · mismatches" width="100%">

## Quick start

[Watch the walkthrough](assets/walkthrough.mp4) · 13.5 seconds, silent with English captions.

Open [demo/index.html](demo/index.html) locally in your browser. Select either fixture or edit the input.

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python warmstepatlas.py examples/clean.json
python -m pip install .
warmstepatlas examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
warmstepatlas examples/flagged.json
```

<img src="assets/demo.svg" alt="WarmStepAtlas terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Compare each logged optimizer-update index with an explicit linear warmup and cosine/linear/constant decay. Differentiate a systematic one-update shift from individual discrepancies.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from warmstepatlas import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["records"][1]["lr"] = 0.01
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "observations": 7,
  "mismatches": 1,
  "max_abs_error": 0.005,
  "best_offset": "0"
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
warmstepatlas examples/clean.json --json > report.json
```

## Input and output

peak, floor, warmup, total; decay=cosine/linear/constant; records: unique optimizer step (global by default, local with `resume_step`) and lr; tolerance optional absolute. With positive warmup, the rate starts at zero and reaches `peak` at step `warmup`. Cosine and linear decay reach `floor` at `total - 1`.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `peak` | `0.01` | `0.01` |
| `floor` | `0` | `0` |
| `warmup` | `2` | `2` |
| `total` | `7` | `7` |
| `decay` | `linear` | `linear` |
| `records` | array (7) | array (6) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `observations` | `7` | `6` |
| `mismatches` | `0` | `6` |
| `max_abs_error` | `4.336808689942018e-19` | `0.005` |
| `best_offset` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
warmstepatlas [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Logs must use the LR actually applied before each optimizer update. Does not assume any framework's scheduler ordering; constant decay ignores floor.

## Related API

[PyTorch optimizer and scheduler documentation](https://docs.pytorch.org/docs/stable/optim.html). A scheduler produces rates; this package checks the applied-rate trace against an explicitly selected reference.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
