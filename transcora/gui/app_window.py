"""Apply TransCora's native icon before a program window becomes visible."""
import tkinter as tk

from transcora.core.model import app_root


def set_dialog_icon(window):
    if window.tk.call("tk", "windowingsystem") == "win32":
        window.iconbitmap(str(app_root() / "assets/transcora.ico"))


class AppWindow(tk.Toplevel):
    def __init__(self, master, **options):
        super().__init__(master, **options)
        set_dialog_icon(self)
