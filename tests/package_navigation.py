"""Walk the packaged TransCora controls, using real Tk focus in both directions."""
import ctypes
import hashlib
import json
import os
import subprocess
import sys
import traceback
import time

sys.path.insert(0, os.environ["NAVIGATION_SUPPORT"])
from wheel_timing import build, dist, exe, load_shipped
from ui_display import info, scale, u
from keyboard_navigation import cycle, key, settle, visible


def check(dpi, lang):
    load_shipped()
    import tkinter as tk
    from control_states import check_states
    from transcora.gui import windows_dpi, theme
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
            if name == "video":
                boxes = {"swap": window.swap_control, "folders": window.recursive_control}
            else:
                folders, = [control for control, _ in panel.controls
                            if isinstance(control, type(window.swap_control))
                            and control.cget("variable") is panel.recursive]
                boxes = {"swap": panel.combos["swap"], "folders": folders}
            for label, box in boxes.items():
                # Let the shipped focus handler expose rows below the fold.
                box._text_label.focus_set()
                settle(root, .18)
                check_states(box, box._text_label, f"TransCora-{dpi}-{lang}-{name}-{label}", 2,
                             configure=theme.set_control_state, neutral=panel.advanced_button)
            for expanded in (False,True):
                assert bool(panel.advanced_section.winfo_ismapped())==expanded
                if name == "images" and expanded:
                    box = panel.combos["metadata"]
                    # Let the shipped focus handler expose rows below the fold.
                    box._text_label.focus_set()
                    settle(root, .18)
                    check_states(box, box._text_label, f"TransCora-{dpi}-{lang}-images-metadata", 2,
                                 configure=theme.set_control_state, neutral=panel.advanced_button)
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
            returned = []
            listener = launch.bind("<FocusIn>", lambda event: returned.append(time.perf_counter()), add="+")
            try:
                start = time.perf_counter()
                key(root,"Escape")
                assert not dialog.winfo_viewable() and root.focus_get() is launch
                assert returned, (dpi, lang, symbol, "missing FocusIn")
                print("FOCUS RETURN MS", f"{dpi}-{lang}-audio-{symbol}",
                      round((returned[0]-start)*1000, 3), flush=True)
            finally:
                launch.unbind("<FocusIn>", listener)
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
