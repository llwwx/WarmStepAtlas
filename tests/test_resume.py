"""Regression cases for resume."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import warmstepatlas as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="resume"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class ResumeTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("resume.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "resume.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_restart_signature(self):
        result = check()
        self.assertTrue(result["summary"]["matches_restart_only"])
        self.assertEqual([row["expected"] for row in result["details"]["trace"]], [0.75, 0.5, 0.25])
        self.assertEqual(result, check(records=load()["records"][::-1]))

    def test_resume_matches_global_schedule(self):
        local = check(records=[{"step": i, "lr": v} for i, v in enumerate([0.75, 0.5, 0.25])])
        self.assertTrue(local["ok"])
        self.assertEqual(local["summary"]["restart_mismatches"], 2)
        self.assertEqual([r["step"] for r in local["details"]["trace"]], [3, 4, 5])

    def test_ambiguous_constant_rate(self):
        result = check(decay="constant", warmup=0, records=[{"step": 0, "lr": 1}])
        self.assertTrue(result["ok"])
        self.assertFalse(result["summary"]["matches_restart_only"])

    def test_resume_bounds(self):
        for step in (True, 5, -1, 7):
            with self.assertRaises(ValueError):
                check(resume_step=step)
        self.assertTrue(check(resume_step=6, records=[{"step": 0, "lr": 0}])["ok"])
