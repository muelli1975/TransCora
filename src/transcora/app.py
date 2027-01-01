"""Desktop entry point; no network operations or package installation."""
import tkinter as tk
from transcora import app_dialogs as messagebox
import json
from pathlib import Path
import sys


def main():
    if len(sys.argv) == 4 and sys.argv[1] in {'--self-test-heif','--self-test-dual'}:
        try:
            if sys.argv[1]=='--self-test-heif':
                from transcora.core.heif_check import check
            else:
                from transcora.core.dual_check import check
            report = check(Path(sys.argv[3]))
        except Exception as error:
            import traceback
            traceback.print_exc()
            report = {'ok': False, 'error': str(error)}
        Path(sys.argv[2]).write_text(json.dumps(report, indent=2), encoding='utf-8')
        raise SystemExit(0 if report['ok'] else 1)
    from transcora.gui import windows_dpi, ui_standard as ui
    windows_dpi.enable_dpi()
    root = tk.Tk()
    windows_dpi.sync_dpi(root)
    # Measure mapped controls while the client is still transparent.
    if sys.platform.startswith("linux"):
        root.withdraw()
        root.update_idletasks()
    root.attributes("-alpha", 0.0)
    self_test = len(sys.argv) == 3 and sys.argv[1] == "--self-test"
    try:
        from transcora.gui.window import Window
        window = Window(root)
        root.update_idletasks()
        root.deiconify()
        root.update()
        if sys.platform.startswith("linux"):
            if not root.winfo_viewable():
                root.wait_visibility()
            painted = tk.BooleanVar(master=root)
            root.after_idle(lambda: root.after(32, painted.set, True))
            root.wait_variable(painted)
            root.update_idletasks()
        if root.tk.call("info", "commands", str(root)):
            root.update_idletasks()
            ui.fit_initial_position(root)
            root.attributes("-alpha", 1.0)
        if self_test:
            from transcora.core.model import app_root
            from transcora.core.toolchain import Toolchain
            root.update()
            capabilities = Toolchain.find().inspect()
            from transcora.core.bd3d_export import BdTools
            bd = BdTools.find() if sys.platform == 'win32' else None
            from transcora.core.multiview import decoder
            mvc_decoder = decoder() if sys.platform == 'win32' or (app_root()/'tools/mvc/TransCoraMVC').is_file() else None
            from transcora.core.images import exiftool
            from transcora.core.engine import capture
            image_tools = bool(capture(exiftool()+['-ver']).strip())
            from PIL import Image, features
            Image.init()
            if not features.check('avif') or 'AVIF' not in Image.SAVE:
                raise ValueError('AVIF encoder is missing')
            from transcora.core.cielab import verify_tool
            cielab_tool = verify_tool()
            from transcora.core.heif import response
            heif_reader = response(['--version'])
            if not (app_root() / "assets" / "ready.wav").is_file():
                raise ValueError("Completion sound is missing")
            Path(sys.argv[2]).write_text(json.dumps({"ok": True, "methods": len(window.catalog),
                "root": str(app_root()), "ffmpeg": capabilities["version"], "mvc": bool(mvc_decoder and mvc_decoder.is_file()),
                "bd3d": bool(bd and bd.encoder.is_file() and bd.muxer.is_file()), "images": image_tools,
                "cielab": cielab_tool.is_file(), "heif": heif_reader}), encoding="utf-8")
            root.destroy()
            return
        root.mainloop()
    except Exception as error:
        if self_test:
            import traceback
            traceback.print_exc()
            Path(sys.argv[2]).write_text(json.dumps({"ok": False, "error": str(error)}), encoding="utf-8")
            root.destroy()
            raise SystemExit(1)
        messagebox.showerror("TransCora", str(error), parent=root)
        root.destroy()
        raise SystemExit(1)


if __name__ == "__main__":
    main()
