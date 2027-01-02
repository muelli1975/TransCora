"""Extra tests on the same extracted EXE. Restrict interaction to known safe controls."""
import ctypes as c
from ctypes import wintypes as W
import time,os
import ui_opening
from PIL import ImageGrab,ImageChops
u=c.windll.user32
def box(h):
    r=W.RECT()
    if c.windll.dwmapi.DwmGetWindowAttribute(h,9,c.byref(r),c.sizeof(r)):
        u.GetWindowRect(h,c.byref(r))
    return [r.left,r.top,r.right,r.bottom]
def check(h,result,windows,proc,out,name,press,app):
    p=result.get('probe',{})
    work=W.RECT()
    assert u.SystemParametersInfoW(48,0,c.byref(work),0)
    L,T,R,B=result['work']=[work.left,work.top,work.right,work.bottom]
    result['frame']=box(h)
    if not p.get('root'):return
    cr=W.RECT()
    u.GetClientRect(h,c.byref(cr))
    pt=W.POINT()
    u.ClientToScreen(h,c.byref(pt))
    x0,y0,w0,h0=p['root']
    sx,sy=cr.right/w0,cr.bottom/h0
    result['client']=[pt.x,pt.y,cr.right,cr.bottom]
    def rect(b):
        x,y,w,t=b
        left=pt.x+round(sx*(x-x0))
        top=pt.y+round(sy*(y-y0))
        return (left,top,left+round(sx*w),top+round(sy*t))
    def seen(b):
        x,y,r,b=rect(b)
        return x>=max(L,pt.x) and y>=max(T,pt.y) and r<=min(R,pt.x+cr.right) and b<=min(B,pt.y+cr.bottom)
    def snap(tag):
        time.sleep(.28)
        a=ImageGrab.grab()
        if tag:a.save(out/(name+'-'+tag+'.png'))
        return a
    def move(b,right=False):
        x,y,r,t=rect(b)
        u.SetCursorPos(r-max(9,round(10*sx)) if right else (x+r)//2,(y+t)//2)
        time.sleep(.13)
    def click(b,right=False,settle=True):
        if not seen(b) or u.GetForegroundWindow()!=h:return False
        move(b,right)
        u.mouse_event(2,0,0,0,0)
        time.sleep(.07)
        u.mouse_event(4,0,0,0,0)
        if settle:time.sleep(.3)
        return True
    def esc():
        u.keybd_event(27,0,0,0)
        time.sleep(.05)
        u.keybd_event(27,0,2,0)
        time.sleep(.2)
    from ui_actions import HOVER, required_dialogs
    from ui_ready import sample
    import json
    from pathlib import Path
    live = p.get('live_positions') is True
    if not live and not os.getenv('REVIEW_SHA'):
        raise AssertionError('missing current position probe')
    def positions():
        if not live:
            return dict(buttons={i[0]:[i[2],True] for i in p['buttons']},mapped=[])
        root=Path(proc.args[0]).parent
        marker=str(time.monotonic_ns())
        token=root/'ui-position.request'
        reply=root/'ui-position.json'
        reply.unlink(missing_ok=True)
        temp=token.with_suffix('.tmp')
        temp.write_text(marker,encoding='ascii')
        temp.replace(token)
        until=time.monotonic()+3
        while time.monotonic()<until:
            if reply.is_file():
                current=json.loads(reply.read_text(encoding='utf-8'))
                if current['marker']==marker:
                    return current
            time.sleep(.025)
        raise TimeoutError('no live control positions')
    def focus(hwnd):
        status=sample(hwnd,time.monotonic())
        return all(status[k] for k in ('foreground','focus','enabled','responded','active'))
    def visible_buttons():
        current=positions()['buttons']
        return [(path,label,current[path][0],disabled) for path,label,_,disabled in p['buttons']
                if path in current and not disabled and current[path][1] and seen(current[path][0])]
    def single_dialog():
        views=[w for w in windows(proc.pid) if w[0]!=h and w[1]]
        if len(views)>1:
            raise AssertionError(f'multiple dialogs: {views}')
        return views[0] if views else None
    if not focus(h):
        raise AssertionError('main window inactive before navigation')
    u.SetCursorPos(2,2)
    keys=[]
    for j in range(3):
        keys.append(press(h,9))
        if j==0:a=snap('focus')
    u.keybd_event(16,0,0,0)
    try:keys.append(press(h,9))
    finally:u.keybd_event(16,0,2,0)
    b=snap('back')
    # Compare only the application client. Desktop and taskbar changes are unrelated.
    window = (pt.x, pt.y, pt.x + cr.right, pt.y + cr.bottom)
    changed = ImageChops.difference(a.crop(window), b.crop(window)).getbbox()
    if changed:
        x1, y1, x2, y2 = changed
        changed = (x1 + pt.x, y1 + pt.y, x2 + pt.x, y2 + pt.y)
    result['nav'] = [keys, changed]
    lang=result['lang']
    target=HOVER[app][('de','en').index(lang)]
    buttons=visible_buttons()
    if app in ('StereoFine','AnaChroma','Freeda'):
        # The focused entry may have scrolled the first button out of view.
        first=next(i for i in p['buttons'] if i[1]==target)
        move(first[2])
        u.mouse_event(0x800,0,0,120*48,0)
        time.sleep(.45)
        u.SetCursorPos(2,2)
        time.sleep(.3)
        buttons=visible_buttons()
    result['outside']=[i[1] for i in p['buttons'] if not seen(i[2])]
    btn=next((i for i in buttons if i[1]==target),None)
    if not btn:
        raise AssertionError(f'no visible target for {target}')
    region=rect(btn[2])
    base=snap('base')
    move(btn[2])
    hot=snap('hot')
    location=positions()['buttons'].get(btn[0])
    result['hit']=bool(location and location[1] and rect(location[0])==region)
    u.SetCursorPos(2,2)
    cold=snap('cold')
    def delta(img):
        return ImageChops.difference(img.crop(region),base.crop(region)).getbbox()
    result['hover']=[btn[1],region,delta(hot),delta(cold)]
    result['desktop_changes']=[ImageChops.difference(base,frame).getbbox() for frame in (hot,cold)]
    for path, label, coords, disabled in buttons:
        if label not in ("F1 · Bedienhilfe", "F1 · Controls"):
            continue
        result["help_button"] = [label, rect(coords)]
        move(coords)
        snap("help-hover")
        if click(coords,settle=False):
            deadline=time.monotonic()+4
            while not (dlg:=single_dialog()):
                if time.monotonic()>deadline:
                    raise TimeoutError('no help after click')
                time.sleep(.005)
            dh,caption,_=dlg
            result['help_opening']=ui_opening.watch(dh,out,name+'-help-click',static=True)
            result["help_click"]=[caption,box(dh)]
            if not focus(dh):raise AssertionError("help not active")
            esc()
            time.sleep(.35)
            result["help_focus"]=focus(h)
            result["help_return"] = not u.IsWindowVisible(dh) and u.GetForegroundWindow()==h
        u.SetCursorPos(2,2)
        break
    def preset_popup():
        hwnd = 0
        while True:
            hwnd = u.FindWindowExW(None, hwnd, '#32768', None)
            if not hwnd:
                return None
            pid = W.DWORD()
            u.GetWindowThreadProcessId(hwnd,c.byref(pid))
            if pid.value == proc.pid and u.IsWindowVisible(hwnd):
                return box(hwnd)

    def visible_field(path):
        for _ in range(25):
            item = positions()['fields'][path]
            if item['hit'] and seen(item['rect']):
                return item
            if 'settings_scroll' not in p or not focus(h):
                break
            ax,ay,top,bottom = p['settings_scroll']
            x,y,w,height = item['rect']
            if y >= top and y+height <= bottom:
                break
            # Wheel events over gaps in the settings body can be ignored.
            # Use the measured scrollbar arrow and re-read the hit test.
            arrow=top+(bottom-ay)-1 if y<top else ay
            u.SetCursorPos(pt.x+round((ax-x0)*sx),pt.y+round((arrow-y0)*sy))
            u.mouse_event(2,0,0,0,0)
            time.sleep(.06)
            u.mouse_event(4,0,0,0,0)
            time.sleep(.12)
        raise AssertionError(f'no safe pointer target for {path}: {item}')

    def choose_mode(path,key):
        item=visible_field(path)
        if not click(item['rect'],True) or not positions()['fields'][path]['shown']:
            raise AssertionError('frame-rate mode did not open')
        for code in (key,13):
            u.keybd_event(code,0,0,0)
            time.sleep(.04)
            u.keybd_event(code,0,2,0)
            time.sleep(.12)

    fields=p['fields']
    if not live or len(fields)!=10 or fields[1][1]!='Menubutton':
        raise AssertionError('expected a live probe and ten TransCora selectors')
    mode=fields[6][0]
    rate=fields[7][0]
    initial=positions()['fields']
    expected=['Quelle beibehalten','Zielbildrate wählen'] if lang=='de' else ['Keep source','Choose frame rate']
    if initial[mode]['options']!=expected or initial[mode]['value']!=expected[0] or initial[rate]['enabled']:
        raise AssertionError('unexpected initial frame-rate controls')
    result['expected_menus']=len(fields)
    result['menus']=[]
    for n,(path,kind,*_) in enumerate(fields):
        if path==rate:
            choose_mode(mode,40)  # Down, Return in disposable test settings.
            if positions()['fields'][mode]['value']!=expected[1]:
                raise AssertionError('custom frame rate not selected')
        item=visible_field(path)
        if not item['enabled'] or not focus(h) or not click(item['rect'],True):
            raise AssertionError(f'inactive selector {path}')
        try:
            snap('field'+str(n))
            if kind=='Menubutton':
                popup=preset_popup()
                shown=None
            else:
                shown=positions()['fields'][path]['shown']
                popup=next((box(win) for win,_,_ in windows(proc.pid) if win!=h),None)
        finally:
            esc()
        after=positions()['fields'][path]
        if kind=='Menubutton':
            shown=after['options'] if popup else []
            item['options']=['Laden','Speichern unter …','Löschen'] if lang=='de' else ['Load','Save as …','Delete']
        result['menus'].append(dict(index=n,path=path,hit=item['hit'],bounds=rect(item['rect']),
            options=item['options'],value=item['value'],shown=shown,popup=popup,focus=focus(h),
            closed=not preset_popup() and not after.get('shown') and not any(w[0]!=h for w in windows(proc.pid)),
            unchanged=item['value']==after['value']))
        if not result['menus'][-1]['closed'] or not result['menus'][-1]['focus']:
            raise AssertionError(f'menu stayed open or lost focus: {path}')
        if path==rate:
            choose_mode(mode,38)  # Restore the original mode with Up, Return.
            final=positions()['fields']
            result['rate_restored']=final[mode]['value']==expected[0] and not final[rate]['enabled']
    result['dialogs']=[]
    result['dialog_checks']={}

    def dialog_button(label):
        # Selecting the last menu can already have revealed the audio button.
        # Stop as soon as it is wholly visible, before it scrolls past the top.
        matches=[i for i in p['buttons'] if i[1]==label and not i[3]]
        if len(matches)!=1:
            raise AssertionError(f'expected one enabled {label}, got {len(matches)}')
        path=matches[0][0]
        bar=p.get('settings_scroll') if live else None
        for step in range(26):
            state=positions()['buttons'].get(path)
            if not state or not focus(h):
                break
            bounds,hit=state
            _,y,_,height=bounds
            if not bar or bar[2]<=y and y+height<=bar[3]:
                if not hit or not seen(bounds):
                    break
                move(bounds)
                snap('dialog-target')
                current=positions()
                if current['buttons'].get(path)!=[bounds,True] or not focus(h):
                    raise AssertionError(f'button moved or lost focus before {label}')
                result.setdefault('dialog_targets',{})[label]=dict(bounds=rect(bounds),steps=step)
                return current['mapped']
            if step==25:
                break
            ax,ay,top,bottom=bar
            arrow=top+(bottom-ay)-1 if y<top else ay
            u.SetCursorPos(pt.x+round((ax-x0)*sx),pt.y+round((arrow-y0)*sy))
            u.mouse_event(2,0,0,0,0)
            time.sleep(.06)
            u.mouse_event(4,0,0,0,0)
            time.sleep(.12)
        raise AssertionError(f'no safe pointer target for {label}: {state}')

    for label in required_dialogs(app,lang):
        before=dialog_button(label)
        started=time.monotonic()
        u.mouse_event(2,0,0,0,0)
        time.sleep(.07)
        u.mouse_event(4,0,0,0,0)
        while not (dlg:=single_dialog()):
            if time.monotonic()-started>2:
                raise TimeoutError(f'no dialog after first click: {label}')
            time.sleep(.005)
        elapsed=time.monotonic()-started
        dh,caption,_=dlg
        series=ui_opening.watch(dh,out,name+'-dialog-'+str(len(result['dialogs'])))
        result.setdefault('dialog_openings',[]).append(series)
        bounds=box(dh)
        snap('dlg'+str(len(result['dialogs'])))
        if not single_dialog() or not focus(dh):
            raise AssertionError(f'dialog lost focus: {caption}')
        esc()
        time.sleep(.35)
        after=positions()['mapped']
        # A frame from an older replay cannot prove a single map event.
        count=len(set(after[len(before):])) if live else None
        closed=not u.IsWindowVisible(dh)
        result['dialogs'].append([label,caption,bounds,closed])
        result['dialog_checks'][label]=dict(opens=count,focus=focus(h),seconds=round(elapsed,3))
        if not closed or single_dialog():
            raise AssertionError(f'dialog still visible: {caption}')
    if u.GetForegroundWindow()==h:
        u.ShowWindow(h,3)
        snap('max')
        result['max']=box(h)
        u.ShowWindow(h,9)
        time.sleep(.45)
        result['restored']=box(h)
