"""Measure the rendered perimeter independently of the application's color constants."""
import os
import tkinter as tk
from tkinter import ttk
from importlib import import_module

FIELD = (51, 51, 51)
MENU = (85, 85, 85)


def check_edge(test, root, widget, color, scale):
    from PIL import ImageGrab
    root.update()
    name = str(widget)
    x, y, w, h = (int(root.tk.call("winfo", key, name))
                  for key in ("rootx", "rooty", "width", "height"))
    test.assertGreater(min(w, h), 8)
    options = {}
    if root.tk.call("tk", "windowingsystem") == "x11":
        options["xdisplay"] = os.environ["DISPLAY"]
    elif root.tk.call("tk", "windowingsystem") == "win32":
        import ctypes
        ctypes.windll.dwmapi.DwmFlush()
        options["include_layered_windows"] = True
    image = ImageGrab.grab((x, y, x + w, y + h), **options).convert("RGB")
    # Sample each side away from corners, including the arrow/scrollbar side.
    for u, v, dx, dy in ((0, h//2, 1, 0), (w-1, h//2, -1, 0),
                         (w//2, 0, 0, 1), (w//2, h-1, 0, -1)):
        edge = image.getpixel((u, v))
        inner = image.getpixel((u+dx, v+dy))
        detail = (name, scale, u, v, edge, inner)
        test.assertEqual(edge, color, detail)
        test.assertNotEqual(inner, color, detail)


def check_cascade(test, root, scale):
    if root.tk.call("tk", "windowingsystem") != "x11":
        return  # Tk delegates the outer edge to Windows and macOS.
    parent = tk.Menu(root, tearoff=False, background="#181818")
    child = tk.Menu(parent, tearoff=False, background="#181818", borderwidth=0)
    child.add_command(label="Voreinstellung")
    parent.add_cascade(label="Preset", menu=child)
    try:
        for _ in range(2):
            parent.post(50, 50)
            check_edge(test, root, parent, MENU, scale)
            parent.activate(0)
            root.tk.call(parent, "postcascade", 0)
            check_edge(test, root, child, MENU, scale)
            parent.unpost()
            root.update()
    finally:
        parent.destroy()


def run(test, root, package):
    compact = package in ("scalerina", "transcora")
    root.geometry("520x320+20+20")
    root.lift()
    root.update()
    if package == "diadoris":
        import_module("diadoris.widgets").theme(root)
    elif package == "transcora":
        import_module("transcora.gui.theme").apply_theme(root)
    else:
        import_module("theme").apply_theme(root)
    test.addCleanup(root.tk.call, "tk", "scaling", root.tk.call("tk", "scaling"))
    for scale in (1, 1.25, 1.5):
        root.tk.call("tk", "scaling", scale * 96 / 72)
        test.ui.field_metrics(root, compact=compact, input_menus=package in ("dreamhild", "restorenate"))
        with test.subTest(scale=scale):
            button = ttk.Menubutton(root, text="Voreinstellungen")
            button.pack(pady=4)
            check_edge(test, root, button, FIELD, scale)
            button.destroy()
            for count in (2, 14):
                values = ("Deutsch", "English") + tuple(map(str, range(2, count)))
                field = ttk.Combobox(root, state="readonly", values=values, height=5)
                field.pack(pady=4)
                for selected in (None, 0, 1):
                    if selected is not None:
                        field.current(selected)
                    check_edge(test, root, field, FIELD, scale)
                    root.tk.call("ttk::combobox::Post", field)
                    try:
                        popup = str(field) + ".popdown"
                        check_edge(test, root, popup, MENU, scale)
                        row = root.tk.call(popup + ".f.l", "get", 0)
                        test.assertEqual(row.startswith("✓"), selected == 0)
                    finally:
                        root.tk.call("ttk::combobox::Unpost", field)
                        root.update()
                    test.assertEqual(field.get(), "" if selected is None else values[selected])
                field.destroy()
            check_cascade(test, root, scale)
    test.assertEqual(test.errors, [])
