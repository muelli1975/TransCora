"""Walk the packaged TransCora controls, using real Tk focus in both directions."""
from pathlib import Path
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback

sys.path.insert(0, str(Path("checks/tests").resolve()))
from wheel_timing import build, dist, exe, load_shipped
from ui_display import info, scale, u


def controls(parent):
    for child in parent.winfo_children():
        if child.winfo_toplevel() is parent.winfo_toplevel() and child.winfo_viewable():
            yield child
            yield from controls(child)


def settle(root, seconds=.025):
    end = time.monotonic()+seconds
    while True:
        root.update()
        if time.monotonic() >= end:
            return
        time.sleep(.003)


def key(root, symbol, shift=False):
    target = root.focus_get()
    assert target is not None
    if symbol == "KP_Enter":
        # Tk's synthetic keysym omits the extended-key bit on Windows.
        # Send the physical keypad Enter scan code to the focused control.
        from ctypes import wintypes as W
        post = u.PostMessageW
        post.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        post.restype = W.BOOL
        assert post(target.winfo_id(), 0x0100, 0x0D, 0x011C0001)
        assert post(target.winfo_id(), 0x0101, 0x0D, 0xC11C0001)
        settle(root,.12)
        return
    target.event_generate("<KeyPress-"+symbol+">", state=int(shift))
    root.update()
    (root.focus_get() or target).event_generate("<KeyRelease-"+symbol+">", state=int(shift))
    settle(root)


def visible(widget):
    assert widget.winfo_viewable(), widget
    left, top = widget.winfo_rootx(), widget.winfo_rooty()
    w, h = widget.winfo_width(), widget.winfo_height()
    assert w > 1 and h > 1, widget
    hit = widget.winfo_containing(left+w//2, top+h//2)
    assert hit is widget or str(hit).startswith(str(widget)+"."), (widget,hit,left,top,w,h)
    for parent in widget_parents(widget):
        if parent.winfo_class() == "Canvas":
            start = top-parent.winfo_rooty()
            assert 0 <= start and start+h <= parent.winfo_height(), (widget,start,h,parent.winfo_height())


def widget_parents(widget):
    while widget is not widget.winfo_toplevel():
        widget = widget.master
        yield widget


def cycle(top, first, label):
    first.focus_set()
    settle(top, .12)
    assert top.focus_get() is first, (label,first,top.focus_get())
    path = []
    while True:
        item = top.focus_get()
        assert item is not None and item.winfo_toplevel() is top
        if path and item is first:
            break
        assert item not in path and len(path)<180, (label, item, path)
        assert not hasattr(item,"instate") or not item.instate(["disabled"]), item
        visible(item)
        path.append(item)
        key(top,"Tab")
    assert len(path)>1
    required = []
    for item in controls(top):
        if item.winfo_class() in ("TButton", "TMenubutton", "TCombobox", "TSpinbox",
                                   "TEntry", "TCheckbutton", "TRadiobutton", "Treeview"):
            if not item.instate(["disabled"]) and str(item.cget("takefocus")) != "0":
                required.append(item)
        elif item.winfo_class()=="Label" and str(item.cget("takefocus")) not in ("","0"):
            owner = item.master
            if getattr(owner,"_state","normal") == "normal":
                required.append(item)
    missing = [str(w) for w in required if w not in path]
    assert not missing, (label, "missing", missing)
    for expected in reversed(path):
        key(top,"Tab",True)
        assert top.focus_get() is expected, (label,expected,top.focus_get())
        visible(expected)
    print("TAB CYCLE",label,len(path),len(required),flush=True)
    return path


def check(dpi, lang):
    load_shipped()
    import tkinter as tk
    from transcora.gui import windows_dpi
    from transcora.core.model import app_root
    from transcora.gui.window import Window
    assert app_root()==dist
    (dist/"settings.json").write_text(json.dumps(dict(language=lang,schema_version=2)), encoding="utf-8")
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *e: errors.append("".join(traceback.format_exception(*e)))
    try:
        windows_dpi.sync_dpi(root)
        root.attributes("-alpha", 0.0)
        window = Window(root)
        root.update_idletasks()
        root.deiconify()
        root.update()
        root.attributes("-alpha", 1.0)
        settle(root,.6)
        assert u.GetDpiForWindow(ctypes.c_void_p(root.winfo_id()))==dpi and window.language==lang
        assert root.focus_displayof() is not None, "no initial focus"
        for tab, panel, name in [(window.video_tab,window,"video"),(window.image_tab,window.images,"images")]:
            window.notebook.select(tab)
            settle(root,.3)
            for expanded in (False,True):
                assert bool(panel.advanced_section.winfo_ismapped())==expanded
                path = cycle(root,window.notebook,f"{dpi}-{lang}-{name}-{expanded}")
                assert panel.tree in path and panel.advanced_button in path
                assert window.notebook.select()==str(tab)
                if not expanded:
                    panel.advanced_button.focus_set()
                    settle(root,.1)
                    key(root,"space")
                    settle(root,.15)
            panel.advanced_button.focus_set()
            settle(root,.1)
            key(root,"Return")
            settle(root,.15)
            assert not panel.advanced_section.winfo_ismapped()
        window.notebook.select(window.video_tab)
        settle(root,.25)
        launch = window.format_audio_button
        dialog = window.audio_dialog
        count = []
        dialog.bind("<Map>",lambda event: count.append(1) if event.widget is dialog else None,add="+")
        for index, symbol in enumerate(("Return","KP_Enter","space"),1):
            launch.focus_set()
            settle(root,.15)
            visible(launch)
            key(root,symbol)
            settle(root,.18)
            assert len(count)==index and dialog.winfo_viewable(), (symbol,len(count))
            assert root.focus_get() is window.combos["audio_tracks"]
            cycle(dialog,root.focus_get(),f"{dpi}-{lang}-audio-{symbol}")
            key(root,"Escape")
            assert not dialog.winfo_viewable() and root.focus_get() is launch
        window.set_busy(True)
        settle(root)
        assert launch.instate(["disabled"]) and window.notebook.tab(window.image_tab,"state")=="disabled"
        busy = cycle(root, window.notebook,f"{dpi}-{lang}-busy-video")
        assert launch not in busy and window.abort_button in busy and window.start_button not in busy
        window.set_busy(False)
        settle(root)
        assert not launch.instate(["disabled"]) and not errors, errors
        window.notebook.select(window.image_tab)
        settle(root,.25)
        window.images.set_busy(True)
        settle(root)
        assert window.notebook.tab(window.video_tab,"state")=="disabled"
        busy = cycle(root, window.notebook,f"{dpi}-{lang}-busy-images")
        assert window.images.abort_button in busy and window.images.start_button not in busy
        window.images.set_busy(False)
        settle(root)
        assert window.notebook.tab(window.video_tab,"state")=="normal" and not errors, errors
        print("NAVIGATION OK",dpi,lang,build["exe_sha256"],flush=True)
    finally:
        for callback in root.tk.splitlist(root.tk.call("after","info")):
            root.after_cancel(callback)
        root.destroy()


if __name__ == "__main__":
    assert __debug__ and not os.getenv("GH_TOKEN") and build["mode"]=="regular" and build["app"]=="TransCora"
    with exe.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==build["exe_sha256"]
    if len(sys.argv)==3:
        check(int(sys.argv[1]),sys.argv[2])
    else:
        failed = []
        try:
            for dpi in (96,120,144):
                scale(dpi)
                assert info()[:2] == (1920,1080)
                for lang in ("de","en"):
                    result=subprocess.run([sys.executable,"-B",__file__,str(dpi),lang],timeout=85)
                    if result.returncode:
                        failed.append((dpi,lang))
        finally:
            scale(96)
        assert not failed, failed
