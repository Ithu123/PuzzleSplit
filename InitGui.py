# SPDX-License-Identifier: MIT
# PuzzleSplit: GUI initialisation. Executed (not imported) by FreeCAD at GUI startup.

import FreeCADGui as Gui


class PuzzleSplitWorkbench(Gui.Workbench):
    """Split plate-like solids into interlocking puzzle pieces."""

    MenuText = "PuzzleSplit"
    ToolTip = "Split plate-like solids into interlocking puzzle pieces"

    def __init__(self):
        from puzzlesplit.gui import resources

        self.__class__.Icon = resources.icon_path("PuzzleSplit.svg")

    def Initialize(self):
        from puzzlesplit.gui import commands

        commands.register()
        if commands.TOOLBAR:
            self.appendToolbar("PuzzleSplit", commands.TOOLBAR)
        if commands.MENU:
            self.appendMenu("PuzzleSplit", commands.MENU)

    def Activated(self):
        pass

    def Deactivated(self):
        pass

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(PuzzleSplitWorkbench())


def _install_view_providers():
    """Give splits, pieces and coupons their view providers even before the workbench is
    activated (e.g. ``make_split`` typed into the Python console). See ADR-0019."""
    try:
        from puzzlesplit.gui import viewproviders

        viewproviders.install()
    except Exception as exc:   # noqa: BLE001 - never break FreeCAD's startup
        import FreeCAD

        FreeCAD.Console.PrintWarning(f"PuzzleSplit: view providers not installed: {exc}\n")


_install_view_providers()
