# SPDX-License-Identifier: MIT
"""Let the GUI layer know about new objects without importing it (ADR-0006, ADR-0019).

The feature layer creates splits, pieces and coupons, also while recomputing. The GUI wants to
give them view providers (icons, tree nesting, warning colours). ``gui`` registers a callback
here; headless, nobody does and nothing happens.
"""

import FreeCAD as App

_callbacks = []


def on_created(callback):
    """Call ``callback(obj)`` for every split, piece and coupon created from now on."""
    if callback not in _callbacks:
        _callbacks.append(callback)
    return callback


def remove(callback):
    if callback in _callbacks:
        _callbacks.remove(callback)


def created(obj):
    """Tell the callbacks about ``obj``. A failing callback never breaks a recompute."""
    for callback in list(_callbacks):
        try:
            callback(obj)
        except Exception as exc:   # noqa: BLE001 - a GUI problem must not stop the split
            App.Console.PrintWarning(f"PuzzleSplit: view setup of {obj.Name} failed: {exc}\n")
