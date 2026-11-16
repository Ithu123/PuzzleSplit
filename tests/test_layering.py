# SPDX-License-Identifier: MIT
"""NFR-03 / ADR-0006: core and feature must not import GUI modules."""

import ast
import os
import unittest

from paths import PACKAGE

FORBIDDEN_TOP = {"FreeCADGui", "PySide", "PySide2", "PySide6", "shiboken2", "shiboken6"}

# layer -> package names it must not import (absolute, within puzzlesplit)
FORBIDDEN_INTERNAL = {
    "core": {"puzzlesplit.feature", "puzzlesplit.gui"},
    "feature": {"puzzlesplit.gui"},
}


def _resolve(module, level, file_package):
    """Absolute module name of an import inside ``file_package`` (e.g. puzzlesplit.core)."""
    if level == 0:
        return module or ""
    base = file_package.split(".")
    base = base[: len(base) - (level - 1)]
    return ".".join(base + ([module] if module else []))


def violations(source, layer, file_package):
    """Return a list of forbidden imports in ``source`` for the given layer."""
    found = []
    forbidden_internal = FORBIDDEN_INTERNAL[layer]
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            mod = _resolve(node.module, node.level, file_package)
            names = [mod] + [f"{mod}.{alias.name}" for alias in node.names]
        for name in names:
            if name.split(".")[0] in FORBIDDEN_TOP:
                found.append(name)
            elif any(name == f or name.startswith(f + ".") for f in forbidden_internal):
                found.append(name)
    return sorted(set(found))


def _layer_files(layer):
    root = os.path.join(PACKAGE, layer)
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            if f.endswith(".py"):
                path = os.path.join(dirpath, f)
                rel = os.path.relpath(dirpath, os.path.dirname(PACKAGE))
                yield path, rel.replace(os.sep, ".")


class TestLayering(unittest.TestCase):
    def test_nfr03_core_and_feature_have_no_gui_imports(self):
        problems = []
        for layer in FORBIDDEN_INTERNAL:
            for path, pkg in _layer_files(layer):
                with open(path, encoding="utf-8") as fh:
                    bad = violations(fh.read(), layer, pkg)
                if bad:
                    problems.append(f"{os.path.relpath(path, PACKAGE)}: {', '.join(bad)}")
        self.assertEqual(problems, [], "layering violations (ADR-0006)")

    def test_nfr03_checker_detects_violations(self):
        """Guard against a checker that silently passes everything."""
        cases = [
            ("import FreeCADGui", "core", "puzzlesplit.core"),
            ("from PySide import QtGui", "feature", "puzzlesplit.feature"),
            ("from puzzlesplit.gui import commands", "feature", "puzzlesplit.feature"),
            ("from ..gui import commands", "core", "puzzlesplit.core"),
            ("from .. import gui", "core", "puzzlesplit.core"),
            ("from ..feature import split", "core", "puzzlesplit.core"),
        ]
        for source, layer, pkg in cases:
            with self.subTest(source=source):
                self.assertTrue(violations(source, layer, pkg))

    def test_nfr03_checker_allows_downward_imports(self):
        cases = [
            ("import FreeCAD, Part", "core", "puzzlesplit.core"),
            ("from ..core import partition", "feature", "puzzlesplit.feature"),
            ("from . import joints", "core", "puzzlesplit.core"),
        ]
        for source, layer, pkg in cases:
            with self.subTest(source=source):
                self.assertEqual(violations(source, layer, pkg), [])


if __name__ == "__main__":
    unittest.main()
