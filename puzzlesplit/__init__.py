# SPDX-License-Identifier: MIT
"""PuzzleSplit: split plate-like solids into interlocking puzzle pieces.

Package layout (ADR-0006), imports only go downwards:
    core    -> pure geometry, no document side effects, no GUI
    feature -> parametric FeaturePython objects, no GUI
    gui     -> commands, task panels, view providers
"""

__version__ = "0.0.1"
