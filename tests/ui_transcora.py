"""Black-box Explorer and input checks on an isolated Windows desktop."""
from pathlib import Path
import json
import subprocess
import sys
import time
import traceback
import ctypes as c
from ctypes import wintypes as W

import psutil
import win32gui
import win32com.client
from PIL import ImageChops, ImageGrab
from ui_windows import exe, sha, windows, scale, u, out, archive, APP, VERSION
from ui_evidence import checked, digest
from ui_ready import ThreadInfo, sample
from ui_review import box
from PIL import Image
import shutil


def wait_for(get, seconds=12):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        result = get()
        if result:
            return result
        time.sleep(.025)
    raise TimeoutError(get.__name__)


def enter_filename(dlg, path):
    """Wait for the real file-name edit, not just the native dialog frame."""
    def focused_edit():
        if u.GetForegroundWindow() != dlg:
            return None
        state = ThreadInfo()
        state.size = c.sizeof(state)
        if not u.GetGUIThreadInfo(u.GetWindowThreadProcessId(dlg, None), c.byref(state)):
            raise c.WinError()
        edit = state.focus
        if not edit or not u.IsChild(dlg, edit) or win32gui.GetClassName(edit) != 'Edit':
            return None
        # The file-name field is an Edit in a ComboBox (or edt1 on
        # classic Windows dialogs). Exclude the search and address boxes.
        parent = win32gui.GetParent(edit)
        if win32gui.GetDlgCtrlID(edit) != 0x480 and win32gui.GetClassName(parent) != 'ComboBox':
            return None
        return edit if u.IsWindowVisible(edit) and u.IsWindowEnabled(edit) else None

    edit = wait_for(focused_edit)
    value = str(path)
    buf = c.create_unicode_buffer(len(value) + 2)
    result = c.c_size_t()
    def send(message, length):
        if not u.SendMessageTimeoutW(W.HWND(edit), message, length, c.byref(buf), 2, 1000, c.byref(result)):
            raise c.WinError()
    buf.value = value
    send(0x000C, 0)  # WM_SETTEXT
    def filename_ready():
        if focused_edit() != edit:
            return False
        buf.value = ''
        send(0x000D, len(buf))  # WM_GETTEXT, including across threads
        return buf.value == value
    wait_for(filename_ready)
    print('VERIFIED FILE NAME', path.name, flush=True)
    key(13)


def key(code, ctrl=False):
    if ctrl:
        u.keybd_event(17, 0, 0, 0)
    u.keybd_event(code, 0, 0, 0)
    time.sleep(.035)
    u.keybd_event(code, 0, 2, 0)
    if ctrl:
        u.keybd_event(17, 0, 2, 0)


def explorer_launch():
    shell = win32com.client.Dispatch("Shell.Application")
    subprocess.Popen(['explorer.exe', '/select,', str(exe)])

    def selected():
        for window in shell.Windows():
            try:
                if Path(window.Document.Folder.Self.Path) == exe.parent:
                    item = window.Document.Folder.ParseName(exe.name)
                    window.Document.SelectItem(item, 29)
                    if Path(window.Document.SelectedItems().Item(0).Path) == exe:
                        return int(window.HWND)
            except Exception:
                continue

    parent = wait_for(selected)
    if parent != u.GetForegroundWindow():
        # Activate only the verified Explorer window before opening the EXE.
        # Windows may keep the previous directory active on a reused desktop.
        u.ShowWindow(parent, 9)
        u.SetWindowPos(parent, -1, 150, 120, 950, 690, 0x10)
        time.sleep(.25)
        click(400,135)
        u.SetWindowPos(parent, -2, 0, 0, 0, 0, 0x13)
    wait_for(lambda: parent == u.GetForegroundWindow())
    time.sleep(.35)
    start = time.monotonic()
    key(13)
    def launched():
        for p in psutil.process_iter(['name']):
            if p.info['name'] == exe.name and Path(p.exe()) == exe:
                return p
    return wait_for(launched), start, parent


def click(x, y):
    u.SetCursorPos(x, y)
    time.sleep(.12)
    start = time.monotonic()
    u.mouse_event(2, 0, 0, 0, 0)
    time.sleep(.045)
    u.mouse_event(4, 0, 0, 0, 0)
    return start


def load_center(frame, scale):
    """Measure all five toolbar buttons. Their widths depend on the language."""
    from itertools import groupby
    for y in range(round(72*scale),round(92*scale)):
        runs=[]
        x=0
        for color,pixels in groupby(frame.getpixel((x,y)) for x in range(round(650*scale))):
            width=sum(1 for _ in pixels)
            if color[:3]==(24,24,24) and width>=60*scale:
                runs.append((x,x+width))
            x+=width
        if (len(runs)==5 and runs[0][0]<24*scale and
                all(0<b[0]-a[1]<=12*scale for a,b in zip(runs,runs[1:]))):
            return sum(runs[3])//2
    raise AssertionError('Could not locate five toolbar controls')


def exercise(h, proc, row, name):
    """Measure until pixels in the relevant area change, with no synthetic focus."""
    work = W.RECT()
    assert u.SystemParametersInfoW(48, 0, c.byref(work), 0)
    x, y, right, bottom = row['system_frame'] = box(h)
    dx = max(work.left - x, min(0, work.right - right))
    dy = max(work.top - y, min(0, work.bottom - bottom))
    if dx or dy:
        # Keep the Explorer launch above untouched. Move this interaction
        # window into the capture area, without changing focus or size.
        native = W.RECT()
        assert u.GetWindowRect(h, c.byref(native))
        assert u.SetWindowPos(h, 0, native.left + dx, native.top + dy, 0, 0, 0x15)
        wait_for(lambda: box(h) == [x + dx, y + dy, right + dx, bottom + dy])
    pt, rect = W.POINT(), W.RECT()
    u.ClientToScreen(h, c.byref(pt))
    u.GetClientRect(h, c.byref(rect))
    s = u.GetDpiForWindow(h) / 96
    assert row['dpi'] == round(s*96)
    def point(x, y):
        return pt.x+round(x*s), pt.y+round(y*s)
    def grab():
        return ImageGrab.grab(bbox=(pt.x, pt.y, pt.x+rect.right, pt.y+rect.bottom))
    def shot(label):
        grab().save(out / f'{name}-{label}.png')
    def require_focus():
        assert u.GetForegroundWindow() == h, windows(proc.pid)
    def measured(label, action, region):
        require_focus()
        bbox = tuple(round(v*s) for v in region)
        before = grab().crop(bbox)
        start = action()
        def changed():
            return ImageChops.difference(before, grab().crop(bbox)).getbbox()
        wait_for(changed, 7)
        times[label] = round(time.monotonic()-start, 3)
        time.sleep(.38)
        require_focus()
        print('INPUT', name, label, times[label], flush=True)

    def switch(tab, label):
        measured(label, lambda: click(*point(120 if tab else 50, 16)), (12, 45, 815, 300))
    def load(tab):
        path = (out / f'{name}-{tab}.json').resolve()
        kind = 'png' if tab else 'mp4'
        folder = out.parent / 'test media'
        folder.mkdir(exist_ok=True)
        seed = folder / ('sample.'+kind)
        if not seed.exists():
            if tab:
                Image.new('RGB',(128,64),(84,103,54)).save(seed)
            else:
                ffmpeg = next((exe.parent/'tools').rglob('ffmpeg.exe'))
                subprocess.run([str(ffmpeg),'-nostdin','-v','error','-f','lavfi','-i',
                                'color=blue:s=128x64:d=0.2','-c:v','mpeg4',str(seed)],
                               check=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW)
        jobs = []
        for i in range(40):
            file = folder / f'Prüfung {i}_full_sbs.{kind}'
            if not file.exists():
                shutil.copyfile(seed,file)
            jobs.append({'source':str(file)})
        data = dict(schema_version=1, kind='transcora-images' if tab else 'video',jobs=jobs)
        path.write_text(json.dumps(data), encoding='utf-8')
        require_focus()
        u.SetCursorPos(4,4)
        time.sleep(.2)
        click(pt.x+load_center(grab(),s),point(0,96)[1])
        def dialog():
            return next((w[0] for w in windows(proc.pid)
                         if w[0] != h and u.GetForegroundWindow() == w[0]), None)
        dlg = wait_for(dialog)
        allowed = ('Open','Öffnen') if tab else ('Load job list','Jobliste laden')
        def expected_title():
            return next((title for hw,title,_ in windows(proc.pid)
                         if hw == dlg and title in allowed), None)
        try:
            wait_for(expected_title)
            enter_filename(dlg, path)
            wait_for(lambda: not u.IsWindowVisible(dlg) and u.GetForegroundWindow() == h)
        except Exception:
            print('FILE DIALOG FAILURE', name, tab, windows(proc.pid), u.GetForegroundWindow(), flush=True)
            raise
        time.sleep(1.7)
        shot('loaded'+str(tab))
    def wheel():
        start = time.monotonic()
        u.mouse_event(0x0800, 0, 0, -360, 0)
        return start
    def resize(delta):
        start = time.monotonic()
        r = W.RECT()
        u.GetWindowRect(h, c.byref(r))
        assert u.SetWindowPos(h, 0, 0, 0, r.right-r.left+delta, r.bottom-r.top, 0x16)
        return start

    def multi_selection(tab):
        # The previous check leaves the list sorted in descending order.
        # Pick the first and third actual files, reverse, then restore order.
        u.SetCursorPos(*point(72, 165))
        u.mouse_event(0x0800, 0, 0, 120*48, 0)
        time.sleep(.5)
        # Aim at row centres, not the boundary between two selectable files.
        first, middle, third = {96: (160,185,210), 120: (156,181,206),
                                144: (153,178,203)}[row['dpi']]
        click(*point(65,first))
        time.sleep(.25)
        u.keybd_event(17,0,0,0)
        try:
            click(*point(65,third))
        finally:
            u.keybd_event(17,0,2,0)
        def selected_files():
            require_focus()
            u.SetCursorPos(4,4)
            time.sleep(.4)
            frame=grab()
            # Sample between the filenames and the first column separator.
            flags=[frame.getpixel((round(160*s),round(y*s)))[:3]==(198,169,94)
                   for y in (first,middle,third)]
            return flags,frame.crop(tuple(round(v*s) for v in (22,first-10,156,third+10)))
        flags,original=selected_files()
        assert flags==[True,False,True], flags
        for direction in ('forward','back'):
            click(*point(85,130))
            flags,files=selected_files()
            shot(f'multi-{tab}-{direction}')
            assert flags==([False]*3 if direction=='forward' else [True,False,True]), flags
        assert ImageChops.difference(original,files).getbbox() is None
        row.setdefault('selection_roundtrip',[]).append(tab)

    times = row['input'] = {}
    shot('initial')
    switch(1, 'empty-images')
    switch(0, 'empty-videos')
    for tab in [0, 1]:
        if tab:
            switch(1, 'to-images')
        load(tab)
        prefix = 'images-' if tab else 'videos-'
        rows = (25, 150, 750, 215)
        measured(prefix+'select', lambda: click(*point(65, 160)), rows)
        measured(prefix+'wheel', wheel, rows)
        measured(prefix+'sort', lambda: click(*point(85, 128)), (32, 113, 250, 146))
        measured(prefix+'reverse', lambda: click(*point(85, 128)), rows)
        measured(prefix+'resize', lambda: resize(90), (145, 114, 835, 218))
        resize(-90)
        time.sleep(.85)
        shot('sorted'+str(tab))
        multi_selection(tab)
    switch(0, 'filled-videos')
    switch(1, 'filled-images')
    switch(0, 'return-videos')
    if row['dpi'] == 144:
        # The audio button is below the fold. Use the same measured scroll
        # and outline check as the instrumented build, without changing the app.
        from ui_audio_scroll import check_audio
        from ui_windows import press
        # Measured in the regular 150% packages after scrolling. English
        # needs 12 additional device pixels. Still require both gold edges.
        label, width = {'de': ('Tonoptionen …', 152), 'en': ('Audio options …', 164)}[row['lang']]
        # Identify the settings scrollbar down arrow in the client image.
        frame = grab()
        points = [(x,y) for y in range(580,658) for x in range(1253,1267)
                  if frame.getpixel((x,y))[:3] == (198,169,94)]
        assert points, 'Settings scrollbar arrow missing'
        arrow = sum(y for x,y in points)//len(points)
        result = dict(monitor=144, window=144,
                      probe=dict(root=[0,0,1290,956], dpi=144,
                                 buttons=[['',label,[875,628,width,45],False]],
                                 settings_scroll=[1259,arrow,425,arrow+12]))
        check_audio(h,result,windows,proc,out,name,press,APP)
        assert len(result['dialogs']) == 2
        times.update(result['audio_elapsed'])
        row['audio'] = result['dialogs']
    else:
        row['audio'] = []
        for i in range(2):
            require_focus()
            start = click(*point(640, 528 if row['dpi']==96 else 484))
            dh = wait_for(lambda: next((w[0] for w in windows(proc.pid)
                          if w[0] != h and 'option' in w[1].lower() and u.GetForegroundWindow() == w[0]), None))
            times['audio'+str(i)] = round(time.monotonic()-start, 3)
            assert u.SetCursorPos(4, 4)
            time.sleep(.35)
            title = next(title for hw,title,_ in windows(proc.pid) if hw==dh)
            bounds = box(dh)
            ImageGrab.grab().save(out / f'{name}-audio{i}.png')
            assert u.GetForegroundWindow()==dh
            key(27)
            wait_for(lambda: not u.IsWindowVisible(dh) and u.GetForegroundWindow() == h)
            row['audio'].append([title,bounds,True])
            time.sleep(.35)
    caption = 'Audio options' if row['lang']=='en' else 'Tonoptionen'
    work = W.RECT()
    assert u.SystemParametersInfoW(48,0,c.byref(work),0)
    assert len(row['audio'])==2
    for title,(left,top,right,bottom),closed in row['audio']:
        assert title==caption and closed, (caption,row['audio'])
        assert work.left<=left<right<=work.right and work.top<=top<bottom<=work.bottom
    assert row['audio'][0][1] == row['audio'][1][1]
    with Image.open(out/f'{name}-audio0.png') as a, Image.open(out/f'{name}-audio1.png') as b:
        region=row['audio'][0][1]
        changed = ImageChops.difference(a.crop(region),b.crop(region)).getbbox()
        if changed:
            from collections import Counter
            first, second = a.crop(region).crop(changed), b.crop(region).crop(changed)
            pairs = ((first.getpixel((x, y)), second.getpixel((x, y)))
                     for y in range(first.height) for x in range(first.width))
            print('AUDIO differing colors', Counter((x, y) for x, y in pairs if x != y).most_common(6))
        assert changed is None, (region, changed)
    require_focus()
    # No click or simulated focus adjustment before this key.
    u.SetCursorPos(4,4)
    start = time.monotonic()
    key(32)
    dh = wait_for(lambda: next((hw for hw,title,_ in windows(proc.pid)
                               if title==caption and u.GetForegroundWindow()==hw),None),2)
    row['keyboard_reopen'] = round(time.monotonic()-start,3)
    assert row['keyboard_reopen'] <= .75
    key(27)
    wait_for(lambda: not u.IsWindowVisible(dh) and u.GetForegroundWindow()==h)


def deliberate_switch(h, parent, start, row):
    """Send an ordinary Alt+Tab only after capturing passive startup state."""
    assert u.GetForegroundWindow()==h and u.IsWindowVisible(parent)
    row["explorer_before"]=parent
    row["switch_at"]=round(time.monotonic()-start,3)
    u.keybd_event(18,0,0,0)
    try:
        key(9)
    finally:
        u.keybd_event(18,0,2,0)
    wait_for(lambda:u.GetForegroundWindow()==parent,3)
    row["explorer_active_at"]=round(time.monotonic()-start,3)
    until=time.monotonic()+2.5
    readings=[]
    row["passive_after_alt_tab"]=readings
    while True:
        active=u.GetForegroundWindow()
        readings.append([round(time.monotonic()-start,3),active])
        if active!=parent:
            raise AssertionError(("Lost foreground after explicit switch",active,parent,h))
        if time.monotonic()>=until:
            break
        time.sleep(.025)
    row["after_switch"]=sample(h,start)
    assert u.GetForegroundWindow()==parent and not row["after_switch"]["foreground"]
    assert row["after_switch"]["responded"] and row["after_switch"]["enabled"]


def run(dpi, name, lang, switch_away=False):
    scale(dpi)
    row = dict(dpi=dpi, lang=lang, exe=sha, build=build)
    (exe.parent/'settings.json').write_text(json.dumps(dict(schema_version=2,language=lang)), encoding='utf-8')
    proc = None
    try:
        proc, start, parent = explorer_launch()
        h, title, _ = wait_for(lambda: next((w for w in windows(proc.pid) if 'TransCora' in w[1]), None), 40)
        row.update(visible=round(time.monotonic()-start, 3), title=title, first=sample(h, start))
        if switch_away:
            state=row["first"]
            assert all(state[k] for k in ("foreground","focus","active","enabled","responded")),state
            assert row["visible"]<=3.5 and state["delay"]<=.35
            deliberate_switch(h,parent,start,row)
            assert checked(archive,APP,VERSION,digest(exe))==build
            return row
        time.sleep(.55)
        row['settled'] = sample(h, start)
        print('EXPLORER', row, flush=True)
        for state in (row['first'],row['settled']):
            if not all(state[key] for key in ('foreground','focus','active','enabled','responded')):
                raise ValueError(f'Background or unresponsive start: {state}')
            if state['delay'] > .35:
                raise ValueError('Blocked UI thread')
        if row['visible'] > 3.5:
            raise ValueError('Slow Explorer launch')
        exercise(h, proc, row, name)
        if len(row['input'])!=18 or max(row['input'].values()) > .75:
            raise ValueError('Missing or slow input response')
        if checked(archive,APP,VERSION,digest(exe))!=build:
            raise ValueError('Package changed during Explorer test')
    except Exception:
        row['error'] = traceback.format_exc()
        print(row['error'], flush=True)
        ImageGrab.grab().save(out/f'{name}-error.png')
    finally:
        if proc:
            for hw, _, _ in windows(proc.pid):
                u.PostMessageW(hw, 16, 0, 0)
            try:
                row['exit'] = proc.wait(6)
            except psutil.TimeoutExpired:
                proc.kill()
                proc.wait()
            u.PostMessageW(parent, 16, 0, 0)
            time.sleep(.6)
        print('RESULT', name, json.dumps(row), flush=True)
        (out/f'{name}.json').write_text(json.dumps(row, indent=2), encoding='utf-8')
    return row


if __name__ == '__main__':
    build = checked(archive,APP,VERSION,digest(exe))
    if build['mode']!='regular' or sys.argv[4:]!=['96','120','144']:
        raise SystemExit('Regular package and all three scales required')
    try:
        results = []
        for lang, order in [('de',sys.argv[4:]),('en',sys.argv[4:][::-1])]:
            for d in order:
                results.append(run(int(d),f'{sys.argv[3]}-{lang}-{d}',lang))
        for dpi in (144,96,120):
            results.append(run(dpi,f'alt-tab-{dpi}',"de",switch_away=True))
    finally:
        scale(96)
    if len(results)!=9 or any('error' in r or r.get('exit') != 0 for r in results):
        raise SystemExit('Incomplete Explorer checks')
