# SPDX-License-Identifier: MIT
"""Shared paths for tests. Test output goes to build/ inside the repo, never /tmp (ADR-0011)."""

import os

TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)
PACKAGE = os.path.join(ROOT, "puzzlesplit")
BUILD = os.path.join(ROOT, "build")


def build_dir(*parts):
    """Create and return a directory below build/."""
    path = os.path.join(BUILD, *parts)
    os.makedirs(path, exist_ok=True)
    return path
