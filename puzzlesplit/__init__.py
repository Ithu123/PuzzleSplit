# SPDX-License-Identifier: MIT
"""PuzzleSplit: split plate-like solids into interlocking puzzle pieces.

Package layout (ADR-0006), imports only go downwards:
    core    -> pure geometry, no document side effects, no GUI
    feature -> parametric FeaturePython objects, no GUI
    gui     -> commands, task panels, view providers
"""

__version__ = "0.0.1"


def make_split(base, seams, **kwargs):
    """Create a parametric split (FR-70). See ``puzzlesplit.feature.split.make_split``."""
    from .feature import make_split as _make_split  # imported lazily: needs FreeCAD

    return _make_split(base, seams, **kwargs)


def make_coupon(doc=None, **kwargs):
    """Create a parametric clearance coupon (FR-60). See ``puzzlesplit.feature.coupon``."""
    from .feature import make_coupon as _make_coupon  # imported lazily: needs FreeCAD

    return _make_coupon(doc, **kwargs)
