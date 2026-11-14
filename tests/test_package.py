# SPDX-License-Identifier: MIT
"""NFR-09: addon metadata and entry points are consistent."""

import ast
import os
import unittest
import xml.etree.ElementTree as ET

from paths import ROOT

import puzzlesplit

NS = {"p": "https://wiki.freecad.org/Package_Metadata"}


class TestPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml = ET.parse(os.path.join(ROOT, "package.xml")).getroot()

    def _text(self, path):
        node = self.xml.find(path, NS)
        self.assertIsNotNone(node, path)
        return node.text.strip()

    def test_nfr09_version_matches_package(self):
        self.assertEqual(self._text("p:version"), puzzlesplit.__version__)

    def test_nfr09_icon_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(ROOT, self._text("p:icon"))))

    def test_nfr01_requires_freecad_1_1(self):
        version = self._text("p:content/p:workbench/p:freecadmin")
        self.assertGreaterEqual(tuple(int(x) for x in version.split(".")), (1, 1))

    def test_nfr09_workbench_class_defined_in_initgui(self):
        classname = self._text("p:content/p:workbench/p:classname")
        with open(os.path.join(ROOT, "InitGui.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        classes = {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
        self.assertIn(classname, classes)

    def test_entry_points_compile(self):
        for name in ("Init.py", "InitGui.py"):
            with self.subTest(name=name):
                with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
                    compile(fh.read(), name, "exec")


if __name__ == "__main__":
    unittest.main()
