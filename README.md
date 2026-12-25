# WarmStepAtlas

**Catch scheduler off-by-one and restart errors.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Interactive local demo

Open [demo/index.html](demo/index.html) directly in your browser, edit the telemetry JSON, and run the analysis offline (up to 20,000 events).

![Actual browser demo](assets/browser.png)

## Why

Compare each logged optimizer-update index with an explicit linear warmup and cosine/linear/constant decay. Differentiate a systematic one-update shift from individual discrepancies.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
warmstepatlas examples/clean.json
warmstepatlas examples/flagged.json --json
```

Or run without installing: `python warmstepatlas.py examples/clean.json`.

## Input contract

peak, floor, warmup, total; decay=cosine/linear/constant; records: unique global optimizer step (zero-based) and lr; tolerance optional absolute. Warmup starts at zero and reaches peak at step warmup; decay reaches floor at total-1. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from warmstepatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
observations: 7
mismatches: 0
max_abs_error: 4.336808689942018e-19
best_offset: 0
exit: 0
```
### Flagged fixture

```text
observations: 6
mismatches: 6
max_abs_error: 0.005
best_offset: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Logs must use the LR actually applied before each optimizer update. Does not assume any framework's scheduler ordering; constant decay ignores floor.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Related API

[PyTorch optimizer and scheduler documentation](https://docs.pytorch.org/docs/stable/optim.html). A scheduler produces rates; this package checks the applied-rate trace against an explicitly selected reference.
