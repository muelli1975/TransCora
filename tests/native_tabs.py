"""Exercise both visible tabs and ordinary close in an unpacked TransCora package."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import numpy as np
from PIL import ImageGrab
import psutil

sys.path.insert(0, str(Path("qa-tools/.github/actions/release-desktop").resolve()))
from unix import windows, mac


def wait_for(probe, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = probe()
        if value:
            return value
        time.sleep(.08)
    raise AssertionError(probe.__name__)


def capture():
    screen = ImageGrab.grab().convert("RGB")
    if mac:
        import Quartz as q
        size = q.CGDisplayBounds(q.CGMainDisplayID()).size
        screen = screen.resize((int(size.width), int(size.height)))
    return np.array(screen, dtype=np.int16)


def selected(frame):
    # Locate the active tab from its gold background, independent of text width.
    r, g, b = frame[:70, :260].transpose(2, 0, 1)
    mask = (r > 115) & (r > g+12) & (g > b+38)
    ys = np.flatnonzero(mask.sum(axis=1) > 34)
    if len(ys) < 10:
        return None
    xs = np.flatnonzero(mask[ys].sum(axis=0) > len(ys)*.45)
    if not len(xs):
        return None
    return int(xs[0]), int(xs[-1]), int(np.median(ys))


def exercise(exe, folder, iteration):
    if mac:
        import Quartz as q
    else:
        from unix import D, root
        from Xlib import X, protocol
        from Xlib.ext import xtest
    proc = subprocess.Popen([str(exe)], cwd=exe.parent, start_new_session=True)
    try:
        def main_window():
            pids = {proc.pid}
            if proc.poll() is None:
                pids.update(child.pid for child in psutil.Process(proc.pid).children(recursive=True))
            return next(((pid, bounds) for pid, title, owner, bounds in windows()
                         if (pid in pids or (not pid and "transcora" in (title+owner).lower()))
                         and bounds[2] > 600 and bounds[3] > 480), None)
        pid, bounds = wait_for(main_window, 40)
        print("MAIN", pid, bounds, flush=True)
        x, y, w, h = bounds
        time.sleep(1)
        if mac:
            assert pid and q.CGPreflightPostEventAccess(), "Desktop does not permit input events"
        else:
            def client():
                for handle in root.get_full_property(D.intern_atom("_NET_CLIENT_LIST"), 0).value:
                    win = D.create_resource_object("window", int(handle))
                    point = root.translate_coords(win, 0, 0)
                    if (point.x, point.y) == (x, y) and win.get_geometry().width == w:
                        return win
            handle = wait_for(client, 2)

        def frame():
            assert main_window() == (pid, bounds)
            image = capture()[y:y+h, x:x+w]
            assert image.shape[:2] == (h,w)
            return image

        def click(dx, dy):
            assert main_window() == (pid, bounds)
            assert 0 <= dx < w and 0 <= dy < h
            if mac:
                # Deliver real pointer motion through the desktop. Posting directly
                # to the PID leaves the system pointer outside the Tk control.
                target = (x+dx, y+dy)
                for kind in (q.kCGEventMouseMoved, q.kCGEventLeftMouseDown, q.kCGEventLeftMouseUp):
                    if kind != q.kCGEventLeftMouseUp:
                        front = next(p for p, _, _, (a,b,c,d) in windows()
                                     if a<=target[0]<a+c and b<=target[1]<b+d)
                        assert front == pid, (pid, front, target)
                    event = q.CGEventCreateMouseEvent(None, kind, target, q.kCGMouseButtonLeft)
                    q.CGEventSetIntegerValueField(event, q.kCGMouseEventClickState, 1)
                    q.CGEventPost(q.kCGHIDEventTap, event)
                    time.sleep(.12)
                    if kind == q.kCGEventMouseMoved:
                        pos = q.CGEventGetLocation(q.CGEventCreate(None))
                        assert abs(pos.x-target[0])<=1 and abs(pos.y-target[1])<=1, (pos,target)
                        print("POINTER", pos.x, pos.y, flush=True)
            else:
                xtest.fake_input(D, X.MotionNotify, x=x+dx, y=y+dy)
                D.sync()
                for state in (X.ButtonPress, X.ButtonRelease):
                    xtest.fake_input(D, state, 1)
                    D.sync()
                    time.sleep(.06)

        before = frame()
        first = selected(before)
        print("VIDEOS", first, flush=True)
        assert first and first[0]<30 and 45<first[1]<150
        left, right, row = first
        click(right+32, row)
        time.sleep(.45)
        images = frame()
        second = selected(images)
        print("IMAGES", second, flush=True)
        assert second and second[0] >= right-5
        click((left+right)//2, row)
        time.sleep(.45)
        restored = frame()
        third = selected(restored)
        assert third and abs(third[0]-left)<=3 and abs(third[1]-right)<=3
        def difference(a,b):
            return int((np.max(abs(a[80:]-b[80:]), axis=2) > 20).sum())
        changed, residual = difference(before, images), difference(before, restored)
        print("CONTENT", changed, residual, flush=True)
        assert changed > 2000 and residual < changed/10
        if mac:
            click(14,14)
        else:
            message = protocol.event.ClientMessage(window=handle, client_type=D.intern_atom("WM_PROTOCOLS"),
                        data=(32, [D.intern_atom("WM_DELETE_WINDOW"), X.CurrentTime, 0, 0, 0]))
            handle.send_event(message)
            D.sync()
        assert proc.wait(12)==0
        assert not main_window()
        saved = json.loads((folder/"settings.json").read_text(encoding="utf-8-sig"))
        assert saved["schema_version"] == 2 and saved["language"] in ("de","en")
        print("CLOSED", iteration, saved["language"], flush=True)
        return saved
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try:
                proc.wait(4)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(4)


if __name__ == "__main__":
    assert __debug__ and not os.getenv("GH_TOKEN")
    folder = Path(sys.argv[1]).resolve()
    exe = folder / ("TransCora.app/Contents/MacOS/TransCora" if mac else "Start.sh")
    if not exe.exists() and not mac:
        exe = folder / "TransCora"
    binary = exe if mac else folder/"TransCora"
    def digest():
        with binary.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    sha = digest()
    print("EXECUTABLE", sha, flush=True)
    initial = exercise(exe, folder, "first")
    assert digest()==sha
    restored = exercise(exe, folder, "restart")
    assert digest()==sha and restored == initial
    print("SESSION STABLE", sha)
