# SPDX-License-Identifier: MIT
"""Let the GUI layer know about objects without importing it (ADR-0006, ADR-0019).

The feature layer creates splits, pieces and coupons, also while recomputing. The GUI wants to
give them view providers (icons, tree nesting, warning colours) and to tell the user about
warnings after a split recomputed. ``gui`` registers callbacks here; headless, nobody does and
nothing happens.
"""

import FreeCAD as App

_created = []
_recomputed = []


def _add(callbacks, callback):
    if callback not in callbacks:
        callbacks.append(callback)
    return callback


def _call(callbacks, obj, what):
    for callback in list(callbacks):
        try:
            callback(obj)
        except Exception as exc:   # noqa: BLE001 - a GUI problem must not stop the split
            App.Console.PrintWarning(f"PuzzleSplit: {what} of {obj.Name} failed: {exc}\n")


def on_created(callback):
    """Call ``callback(obj)`` for every split, piece and coupon created from now on."""
    return _add(_created, callback)


def on_recomputed(callback):
    """Call ``callback(split)`` every time a split has recomputed successfully."""
    return _add(_recomputed, callback)


def remove(callback):
    for callbacks in (_created, _recomputed):
        if callback in callbacks:
            callbacks.remove(callback)


def created(obj):
    """Tell the callbacks about ``obj``. A failing callback never breaks a recompute."""
    _call(_created, obj, "view setup")


def recomputed(obj):
    """Tell the callbacks that the split ``obj`` has recomputed (its warnings are set)."""
    _call(_recomputed, obj, "notification")
