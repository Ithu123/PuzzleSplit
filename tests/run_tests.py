# SPDX-License-Identifier: MIT
"""Run the PuzzleSplit test suite headless (ADR-0011).

    flatpak run --command=FreeCADCmd org.freecad.FreeCAD tests/run_tests.py

Only run a subset (glob on file names), e.g. only the layering tests:

    flatpak run --env=PS_TESTS='test_layering*' --command=FreeCADCmd \
        org.freecad.FreeCAD tests/run_tests.py

Do not pass extra command-line arguments: FreeCADCmd treats them as files to open.
Exit code: 0 = all passed, 1 = failures/errors.
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for path in (ROOT, HERE):
    if path not in sys.path:
        sys.path.insert(0, path)


def main():
    pattern = os.environ.get("PS_TESTS", "test_*.py")
    if not pattern.endswith(".py"):
        pattern += ".py"
    suite = unittest.defaultTestLoader.discover(HERE, pattern=pattern, top_level_dir=HERE)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    sys.stdout.flush()
    sys.stderr.flush()
    # FreeCADCmd would otherwise keep running / swallow the status; leave hard.
    os._exit(0 if result.wasSuccessful() and result.testsRun > 0 else 1)


main()
