"""Catch scheduler off-by-one and restart errors."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "WarmStepAtlas"
TAGLINE = "Catch scheduler off-by-one and restart errors."


def analyze(data, base_dir):
    peak = num(data["peak"])
    floor = num(data["floor"])
    total = integer(data["total"], 2, 10**9)
    warm = integer(data["warmup"], 0, total - 2)
    decay = data["decay"]
    tol = num(data.get("tolerance", 1e-9))
    if (
        not 0 <= floor <= peak
        or peak <= 0
        or tol < 0
        or decay not in ("linear", "cosine", "constant")
    ):
        raise ValueError("invalid schedule")

    def expected(s):
        if warm and s < warm:
            return peak * s / warm
        a = (s - warm) / (total - 1 - warm)
        if decay == "constant":
            return peak
        if decay == "cosine":
            a = (1 - math.cos(math.pi * a)) / 2
        return peak - (peak - floor) * a

    resume = integer(data.get("resume_step", 0), 0, total - 1)
    restart_mismatches = 0
    seen = set()
    trace = []
    shift = {-1: [], 0: [], 1: []}
    for r in rows(data, "records"):
        local = integer(r["step"], 0, total - 1 - resume)
        s = local + resume
        lr = num(r["lr"])
        if s in seen or lr < 0:
            raise ValueError("invalid or repeated step")
        seen.add(s)
        e = expected(s)
        trace.append(
            {"step": s, "observed": lr, "expected": e, "error": lr - e, "pass": abs(lr - e) <= tol}
        )
        if "resume_step" in data:
            restarted = expected(local)
            trace[-1].update(local_step=local, restart_expected=restarted)
            restart_mismatches += abs(lr - restarted) > tol
        if 0 < s < total - 1:
            for k in shift:
                shift[k].append(abs(lr - expected(s + k)))
    if not trace:
        raise ValueError("need records")
    trace.sort(key=lambda r: r["step"])
    bad = sum(not r["pass"] for r in trace)
    # Keep offset scores stable across record order and Python versions.
    means = {str(k): math.fsum(v) / len(v) for k, v in shift.items() if v}
    best = min(means, key=lambda k: (means[k], abs(int(k)))) if means else None
    result = report(
        not bad,
        {
            "observations": len(trace),
            "mismatches": bad,
            "max_abs_error": max(abs(r["error"]) for r in trace),
            "best_offset": best,
        },
        {"trace": trace, "interior_mae_by_offset": means},
    )
    if "resume_step" in data:
        result["summary"].update(
            resume_step=resume,
            restart_mismatches=restart_mismatches,
            matches_restart_only=bool(bad and not restart_mismatches),
        )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
