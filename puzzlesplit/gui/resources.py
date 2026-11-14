# SPDX-License-Identifier: MIT
"""Paths to bundled GUI resources."""

import os

_ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", "icons")


def icon_path(name):
    """Absolute path of an icon file in ``gui/resources/icons``."""
    return os.path.join(_ICON_DIR, name)
