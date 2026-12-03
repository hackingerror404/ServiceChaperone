"""Tests for the check-config command."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from service_chaperone.cli import main


def run_cli(*args):
    """Call main() and capture what it prints."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class CheckConfigTests(unittest.TestCase):
    def test_valid_config_prints_ok_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "good.toml"
            cfg.write_text(
                '[[monitor]]\nname = "Site"\ntype = "website"\n'
                'url = "https://example.com"\n'
            )
            code, out, err = run_cli("check-config", "--config", str(cfg))

        self.assertEqual(code, 0)
        self.assertIn("OK: 1 monitors", out)
        self.assertEqual(err, "")

    def test_missing_file_returns_one_and_explains(self):
        code, out, err = run_cli("check-config", "--config", "definitely-not-here.toml")

        self.assertEqual(code, 1)
        self.assertIn("config file not found", err)

    def test_invalid_config_returns_one_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "bad.toml"
            cfg.write_text(
                '[[monitor]]\nname = "Site"\ntype = "website"\n'
                'url = "https://example.com"\ninterval = 0\n'
            )
            code, out, err = run_cli("check-config", "--config", str(cfg))

        self.assertEqual(code, 1)
        self.assertIn("interval", err)
        self.assertNotIn("Traceback", err)        
