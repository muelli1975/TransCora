"""Use the Windows display DPI before Tk measures fonts and window geometry."""
import ctypes
import sys


def enable_dpi():
    if sys.platform != 'win32':
        return
    user = ctypes.windll.user32
    # Per-monitor v2 must be requested before creating the first Tk window.
    set_context = getattr(user, 'SetProcessDpiAwarenessContext', None)
    if not set_context or not set_context(ctypes.c_void_p(-4)):
        ctypes.windll.shcore.SetProcessDpiAwareness(2)


def sync_dpi(root):
    if sys.platform == 'win32':
        user = ctypes.windll.user32
        dpi = user.GetDpiForWindow(ctypes.c_void_p(root.winfo_id()))
        if dpi:
            root.tk.call('tk', 'scaling', dpi / 72)
            root._display_dpi = dpi


def pixels(widget):
    """Scale only fixed layout distances. Tk scales point fonts itself."""
    dpi = getattr(widget._root(), '_display_dpi', 96)
    return lambda value: round(value * dpi / 96)


def scale_controls(root):
    px = pixels(root)
    if px(96) == 96:
        return
    from tkinter import ttk
    style = ttk.Style(root)
    for name in ('TCombobox', 'TScrollbar', 'TSpinbox'):
        style.configure(name, arrowsize=px(15))
    for name in ('TButton', 'TMenubutton'):
        style.configure(name, padding=(px(9), px(5)))
    style.configure('Treeview', rowheight=px(25))
    style.configure('Horizontal.TProgressbar', thickness=px(12))
