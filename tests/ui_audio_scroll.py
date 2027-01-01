"""Verify the audio dialog below the fold on a disposable Full HD desktop."""
from ui_windows import APP, W, c, u, time, scale, out, run, ImageGrab, json
import ui_windows
from ui_review import box
from unittest.mock import patch


def hovered_audio_edges(im, left, right, y):
    # A single pair of pixels also matches antialiased letters of the folder
    # picker and its neighbour. Require two continuous vertical strokes at
    # the measured button width before sending any mouse button event.
    def gold(x, row):
        r,g,b=im.getpixel((x,row))[:3]
        return r>110 and r>g+18 and g>b+28 and b<100
    return all(any(all(gold(x,row) for row in range(y-4,y+5))
                   for x in range(edge-5,edge+6)) for edge in (left,right))


def check_audio(h, result, windows, proc, folder, name, press, app):
    assert APP == app == 'TransCora' and result['monitor'] == 144
    probe = result['probe']
    x0, y0, w, h0 = probe['root']
    _, label, (x, y, width, height), disabled = next(
        b for b in probe['buttons'] if 'option' in b[1].lower())
    assert label in ('Tonoptionen …', 'Audio options …') and not disabled
    # In an instrumented run the real button text and width are available.
    # Keep this independent of the external test's saved coordinates.
    if 'lang' in result:
        expected = {'de': 'Tonoptionen …', 'en': 'Audio options …'}[result['lang']]
        assert label == expected, (label, expected)
    origin, client, work = W.POINT(), W.RECT(), W.RECT()
    u.ClientToScreen(h, c.byref(origin))
    u.GetClientRect(h, c.byref(client))
    assert u.SystemParametersInfoW(48, 0, c.byref(work), 0)
    sx, sy = client.right / w, client.bottom / h0
    px = origin.x + round((x-x0+width/2)*sx)
    assert u.GetForegroundWindow() == h
    assert result['window'] == probe['dpi'] == 144
    assert (client.right, client.bottom) == (w, h0)
    ax, ay, top, bottom = probe['settings_scroll']
    assert x0 < ax < x0+w and y0 <= top < ay < bottom <= y0+h0
    u.SetCursorPos(origin.x + ax-x0, origin.y + ay-y0)
    time.sleep(.25)
    for _ in range(13):
        u.mouse_event(2,0,0,0,0)
        time.sleep(.065)
        u.mouse_event(4,0,0,0,0)
        time.sleep(.06)
    time.sleep(.35)
    ImageGrab.grab().save(folder/(name+'-scroll.png'))
    # Locate the hovered button by both edges of its gold outline.
    start=px-round(width*sx/2)
    # The header and table affect the visible slice of the scrolling pane.
    # Search by hover only. Never click until both measured edges match.
    step = max(1, round(height*sy/3))
    for offset in range(bottom-y0-step, top-y0, -step):
        cy = origin.y + offset
        u.SetCursorPos(px,cy)
        time.sleep(.28)
        im = ImageGrab.grab()
        if hovered_audio_edges(im, start, start+round(width*sx), cy):
            break
    else:
        raise AssertionError(f'No hover outline for {label} after scrolling')
    im.save(folder/(name+'-hover.png'))
    result['audio_click'] = [px, cy]
    result['dialogs'] = []
    result['audio_elapsed'] = {}
    for i in range(2):
        assert u.GetForegroundWindow()==h
        u.SetCursorPos(px,cy)
        time.sleep(.3)
        started = time.monotonic()
        u.mouse_event(2,0,0,0,0)
        time.sleep(.15)
        u.mouse_event(4,0,0,0,0)
        while time.monotonic() - started < 2:
            if any(hw!=h and 'option' in title.lower() and u.GetForegroundWindow()==hw
                   for hw,title,_ in windows(proc.pid)):
                break
            time.sleep(.025)
        else:
            raise AssertionError('Audio dialog did not open in the foreground')
        result['audio_elapsed']['audio'+str(i)] = round(time.monotonic()-started,3)
        # The launcher can be underneath the middle combobox. Compare
        # identical keyboard-focus states, independent of pointer enter/leave.
        point = W.POINT()
        assert u.GetCursorPos(c.byref(point))
        assert u.SetCursorPos(4, 4)
        print('AUDIO pointer before neutral capture', name, i, point.x, point.y)
        time.sleep(.4)
        ImageGrab.grab().save(folder/(name+f'-after{i}.png'))
        current = windows(proc.pid)
        print('After click',current)
        dh, title, _ = next(item for item in current
                            if item[0]!=h and 'option' in item[1].lower())
        assert title == label.removesuffix(' …'), (label, title)
        bounds = box(dh)
        im = ImageGrab.grab()
        im.save(folder/(name+f'-audio{i}.png'))
        l,t,r,b = bounds
        assert work.left<=l<r<=work.right and work.top<=t<b<=work.bottom
        assert max(im.getpixel(((l+r)//2,t+14))[:3]) < 90
        assert u.GetForegroundWindow() == dh
        u.keybd_event(27,0,0,0)
        time.sleep(.045)
        u.keybd_event(27,0,2,0)
        time.sleep(.45)
        assert not u.IsWindowVisible(dh) and u.GetForegroundWindow()==h
        result['dialogs'].append([title,bounds,True])


if __name__ == '__main__':
    try:
        ui_windows.out = out / 'audio'
        ui_windows.out.mkdir(exist_ok=True)
        scale(144)
        with patch('ui_review.check', check_audio):
            rows=[run(144,lang) for lang in ('de','en')]
        (ui_windows.out/'audio.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
        for row in rows:
            print(row.get('review_error',row.get('dialogs')))
            assert not row.get('review_error'), row.get('review_error')
            assert len(row.get('dialogs',[]))==2
            assert row['dialogs'][0] == row['dialogs'][1], row['dialogs']
    finally:
        scale(96)
