"""R39-R1 modal adapter; LA05 launcher integration requires its native acceptance."""
import tkinter as tk
from dwell_reference_gui import DwellApp


def open_dwell(workbench):
    """Open the active recording as target; restore the previous local grab."""
    if workbench.worker or workbench.index is None:
        return
    parent=workbench.window
    previous=parent.grab_current()
    child=tk.Toplevel(parent)
    child.transient(parent)
    try:
        DwellApp(child,'TR' if workbench.tr else 'EN',str(workbench.index.path))
        child.grab_set()
        parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()
