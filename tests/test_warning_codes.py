# SPDX-License-Identifier: MIT
"""FR-43: every warning code the core can raise is documented in SPEC §5.4, and vice versa."""

import os
import re
import unittest

from paths import ROOT

RAISED = re.compile(r'SplitWarning\(\s*"([a-z0-9-]+)"')
DOCUMENTED = re.compile(r"^\| `([a-z0-9-]+)` \|", re.MULTILINE)


def raised_codes():
    codes = set()
    for dirpath, dirs, files in os.walk(os.path.join(ROOT, "puzzlesplit")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            if name.endswith(".py"):
                with open(os.path.join(dirpath, name), encoding="utf-8") as fh:
                    codes.update(RAISED.findall(fh.read()))
    return codes


def documented_codes():
    with open(os.path.join(ROOT, "docs", "SPEC.md"), encoding="utf-8") as fh:
        text = fh.read()
    start = text.index("**Warning codes.**")
    end = text.index("\n### ", start)
    return DOCUMENTED.findall(text[start:end])


class TestWarningCodes(unittest.TestCase):
    def test_fr43_every_warning_code_is_documented(self):
        documented = documented_codes()
        self.assertEqual(len(documented), len(set(documented)), "duplicate rows in SPEC §5.4")
        self.assertGreaterEqual(len(documented), 14)
        self.assertEqual(raised_codes(), set(documented))


if __name__ == "__main__":
    unittest.main()
