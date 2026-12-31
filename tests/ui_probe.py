"""Diagnostics embedded only in the Windows test bundle. No production entry point."""
def _ui04_probe(root):
    import ctypes as c
    import json
    from pathlib import Path
    from tkinter import ttk, font
    import tkinter as tk
    user=c.windll.user32
    output=Path('ui04.json')
    data={'frames':[], 'problems':[], 'fields':[], 'buttons':[]}
    def record():
        output.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    def walk(w):
        for x in w.winfo_children():
            if isinstance(x,tk.Toplevel) or not x.winfo_ismapped():continue
            yield x
            yield from walk(x)
    def rect(w):
        return [w.winfo_rootx(),w.winfo_rooty(),w.winfo_width(),w.winfo_height()]
    def measure(f,t):
        return int(root.tk.call('font','measure',f,str(t)))
    def label_width(w):
        return w.winfo_width()-2*int(w.cget('padx') or 0)
    # Re-read physical positions after keyboard navigation or scrolling.
    # Never invoke a control or evaluate commands from the observer.
    request = Path('ui-position.request')
    response = Path('ui-position.json')
    mapped = []
    def on_map(event):
        if isinstance(event.widget, tk.Toplevel):
            mapped.append(str(event.widget))
    def field_state(w):
        path = str(w)
        x,y,width,height = rect(w)
        hit = all(str(root.tk.call('winfo','containing',x+width-10,yy)) == path
                  for yy in (y+1,y+height//2,y+height-2))
        state = dict(rect=rect(w), hit=hit, enabled=not w.instate(['disabled']))
        if isinstance(w,ttk.Combobox):
            lb = path + '.popdown.f.l'
            opened = root.tk.call('winfo','exists',lb) and root.tk.call('winfo','ismapped',lb)
            state.update(value=w.get(), options=list(map(str,w.cget('values'))),
                         shown=list(map(str,root.tk.call(lb,'get',0,'end'))) if opened else [])
        else:
            menu = root.nametowidget(str(w.cget('menu')))
            last = menu.index('end')
            state.update(value=str(w.cget('text')), options=[] if last is None else
                         [str(menu.entrycget(i,'label')) for i in range(last+1)
                          if menu.type(i) not in ('separator','tearoff')])
        return state
    def positions():
        if request.is_file():
            marker = request.read_text(encoding='ascii')
            request.unlink()
            visible, fields = {}, {}
            for widget in walk(root):
                if isinstance(widget, (ttk.Menubutton, ttk.Combobox)):
                    fields[str(widget)] = field_state(widget)
                    continue
                if not (isinstance(widget,ttk.Button) or hasattr(widget,'role')):
                    continue
                x,y,w,h = rect(widget)
                target = root.tk.call("winfo","containing",x+w//2,y+h//2)
                hit = str(target) == str(widget) or str(target).startswith(str(widget)+'.')
                visible[str(widget)] = [rect(widget),hit]
            current = dict(marker=marker,buttons=visible,mapped=mapped,fields=fields)
            temp = response.with_suffix('.tmp')
            temp.write_text(json.dumps(current),encoding='utf-8')
            temp.replace(response)
        root.after(60,positions)
    root.bind_all('<Map>',on_map,add='+')
    data['live_positions']=True
    root.after(60,positions)
    def audit():
        old=data['frames'][0]['items']
        now=data['frames'][-1]['items']
        data['moved']=[key for key in old.keys()|now.keys() if old.get(key)!=now.get(key)]
        data['tk']=float(root.tk.call('tk','scaling'))
        data['ctk']=root._get_widget_scaling() if hasattr(root,'_get_widget_scaling') else None
        data['title']=root.title()
        hwnd=user.GetAncestor(root.winfo_id(),2)
        data['dpi']=user.GetDpiForWindow(hwnd)
        data['root']=rect(root)
        style=ttk.Style(root)
        # Record effective fonts, including inner CTk labels, before moving focus.
        data['typography'] = []
        for widget in walk(root):
            if not isinstance(widget, (tk.Label, ttk.Label, ttk.Button, ttk.Menubutton,
                                       ttk.Entry, ttk.Treeview, ttk.Checkbutton)):
                continue
            spec = widget.cget('font') if 'font' in widget.keys() else None
            if not spec:
                spec = style.lookup(widget.cget('style') or widget.winfo_class(), 'font') or 'TkDefaultFont'
            face = font.Font(root=root, font=spec)
            text = str(widget.cget('text')) if 'text' in widget.keys() else ''
            data['typography'].append([str(widget), text[:65], rect(widget), str(spec),
                                       face.actual('family'), face.actual('weight'), face.metrics('linespace')])
        choices=[]
        for w in walk(root):
            try:
                cls=type(w).__name__
                if isinstance(w,ttk.Combobox):
                    vals=list(w.cget('values') or [w.get()])
                    f=w.cget('font')
                    arrow=next((i for i in range(w.winfo_width()) if 'arrow' in w.identify(i,w.winfo_height()//2)),w.winfo_width()-18)
                    space=arrow-5
                elif isinstance(w,ttk.Menubutton):
                    vals=[w.cget('text')]
                    f=style.lookup(w.cget('style') or 'TMenubutton','font') or 'TkDefaultFont'
                    space=w.winfo_width()-18
                    menu=w.cget('menu')
                    if menu:
                        need=int(root.tk.call('winfo','reqwidth',menu))
                        data.setdefault('popup_requests',[]).append([str(w),need])
                elif hasattr(w,'_values') and getattr(w,'_text_label',None):
                    lab=w._text_label
                    f=lab.cget('font')
                    vals=list(w.cget('values') or [w.get()])
                    space=label_width(lab)
                    if lab.winfo_pixels(lab.cget('wraplength') or 0)>0:
                        sample=tk.Label(root,font=f,wraplength=lab.cget('wraplength'),padx=0,pady=0,borderwidth=0)
                        for val in vals:
                            sample.configure(text=val)
                            if sample.winfo_reqheight()>lab.winfo_height()+1:
                                data['problems'].append(['wrap',str(w),val,sample.winfo_reqheight(),lab.winfo_height()])
                        sample.destroy()
                        space=None
                else:
                    if isinstance(w,ttk.Button) or hasattr(w,'role'):
                        disabled=w.instate(['disabled']) if isinstance(w,ttk.Button) else w.cget('state')=='disabled'
                        data['buttons'].append([str(w),str(w.cget('text')),rect(w),disabled])
                        if not disabled and w.winfo_rooty()>=root.winfo_rooty() and w.winfo_rooty()+w.winfo_height()<=root.winfo_rooty()+root.winfo_height():
                            choices.append(w)
                    continue
                txt=max(vals,key=lambda v:measure(f,v))
                used=measure(f,txt)
                data['fields'].append([str(w),cls,txt,used,space,rect(w)])
                if space is not None and used>space:
                    data['problems'].append(['width',str(w),txt,used,space])
            except Exception as e:
                data['problems'].append(['inspect',str(w),str(e)])
        data['frames']=[f['rect'] for f in data['frames']]
        if choices:
            button=choices[0]
            before=rect(button)
            tk.Misc.focus_force(button)
            root.update_idletasks()
            target=getattr(button,'_canvas',button)
            def state():
                if isinstance(button,ttk.Button):
                    return list(button.state())
                return [button._canvas.itemcget('standard04','outline'),button._canvas.itemcget('standard04','dash')]
            data['probe']=[str(button),state()]
            for seq in ('<Enter>','<Leave>'):
                target.event_generate(seq,x=5,y=5)
                root.update_idletasks()
                data['probe'].append(state())
                if before!=rect(button):data['problems'].append(['hover movement',str(button)])
            tk.Misc.focus_force(root)
        # Read the active theme in the extracted EXE. Never substitute a test palette.
        def inks(name, option):
            return [str(style.lookup(name, option, state)) for state in
                    ((), ('active',), ('disabled', 'active'))]
        palette = data['control_colors'] = {}
        for name in ('Vertical.TScrollbar', 'Horizontal.TScrollbar', 'Dialog.Vertical.TScrollbar'):
            palette[name] = inks(name, 'background')
        palette['arrows'] = {name: inks(name, 'arrowcolor') for name in ('TCombobox', 'TMenubutton')}
        for name in ('Vertical.TScrollbar', 'Horizontal.TScrollbar'):
            palette['arrows'][name] = inks(name, 'arrowcolor')
            pressed = [style.lookup(name, key, ('pressed',)) for key in ('arrowcolor', 'background')]
            if (palette['arrows'][name] != ['#c6a95e', '#c6a95e', '#727272'] or
                    palette[name] != ['#555555', '#737373', '#282828'] or
                    pressed != ['#c6a95e', '#808080']):
                data['problems'].append(['scrollbar', name, pressed])
        palette['visible'] = []
        for widget in walk(root):
            kind = type(widget).__name__
            if kind in ('CTkScrollbar', 'CTkSlider'):
                prefix = 'scrollbar' if kind == 'CTkScrollbar' else 'button'
                palette['visible'].append([kind, str(widget.cget(prefix + '_color')),
                                           str(widget.cget(prefix + '_hover_color')), rect(widget)])
            elif kind in ('CTkComboBox', 'CTkOptionMenu'):
                palette['visible'].append([kind, widget._canvas.itemcget('dropdown_arrow', 'fill'),
                                           str(widget.cget('state')), rect(widget)])
            elif isinstance(widget, ttk.Button) and len(str(widget.cget('text'))) == 1:
                role = widget.cget('style') or 'TButton'
                palette['visible'].append(['symbol', str(widget.cget('text')), style.layout(role)[0][0]])
        # Measure the actual settings viewport and arrow in this DPI mode.
        for bar in walk(root):
            if not isinstance(bar, ttk.Scrollbar):
                continue
            if not any(isinstance(c, tk.Canvas) for c in bar.master.winfo_children()):
                continue
            x, y, w, h = rect(bar)
            arrow = [i for i in range(h) if 'downarrow' in bar.identify(w//2, i)]
            if arrow:
                data['settings_scroll'] = [x+w//2, y+arrow[len(arrow)//2], y, y+h]
                break
        # Measure actual label and selector bounds in the extracted EXE. Use
        # physical Tk dimensions even if the Python window is a CTk wrapper.
        headings = data['headings'] = {}
        def heading_sample(key):
            root.update_idletasks()
            root.update()
            left, top, width, _ = rect(root)
            items = []
            for item in walk(root):
                if not isinstance(item, (tk.Label, ttk.Label, ttk.Menubutton, ttk.Combobox)):
                    continue
                x, y, w, h = rect(item)
                if y - top > 100 * data['dpi'] / 96:
                    continue
                text = item.get() if isinstance(item, ttk.Combobox) else str(item.cget('text'))
                items.append([text, x-left, y-top, w, h, item.winfo_reqwidth()])
            samples = data.setdefault('picker_width', {})[key] = []
            for field in walk(root):
                if not isinstance(field, ttk.Button) or field.cget('text') not in ('Auswählen …', 'Choose'):
                    continue
                x, y, w, h = rect(field)
                face = style.lookup(field.cget('style') or 'TButton', 'font') or 'TkDefaultFont'
                used = measure(face, field.cget('text'))
                samples.append([str(field.cget('text')), used, field.winfo_reqwidth(), rect(field)])
                if (w < used + 8 or w < field.winfo_reqwidth() - 1 or x < left or x + w > left + width
                        or h < field.winfo_reqheight() - 1):
                    data['problems'].append(['picker clip', key, samples[-1]])
            if not samples:
                data['problems'].append(['missing folder button', key])
            headings[key] = [width, items]
            for label in (('TransCora',), ('3D-Videos und Stereofotos konvertieren', 'Convert 3D videos and stereo photos')):
                matches = [it for it in items if it[0] in label]
                if not matches or any(it[1] < 0 or it[1]+it[3] > width or it[3] < it[5]-1 for it in matches):
                    data['problems'].append(['header', key, label, matches])

        heading_sample('normal')
        original = tk.Wm.geometry(root)
        min_width = tk.Wm.minsize(root)[0]
        try:
            tk.Wm.geometry(root, f'{min_width}x{root.winfo_height()}')
            heading_sample('minimum')
            tabs = next(w for w in walk(root) if isinstance(w, ttk.Notebook))
            previous = tabs.select()
            try:
                tabs.select(1)
                heading_sample('images')
            finally:
                tabs.select(previous)
        finally:
            tk.Wm.geometry(root, original)
            heading_sample('restored')
        data['complete']=True
        record()
    def sample():
        try:
            if not root.winfo_viewable() or float(root.attributes('-alpha'))==0:
                root.after(100,sample)
                return
            items={str(w):rect(w) for w in walk(root) if isinstance(w,(ttk.Button,ttk.Combobox,ttk.Menubutton,ttk.Checkbutton)) or hasattr(w,'role') or hasattr(w,'_values')}
            data['frames'].append({'rect':rect(root),'items':items})
            if len(data['frames'])<8:root.after(180,sample)
            else:audit()
        except Exception as e:
            data['error']=repr(e)
            record()
    root.after(80,sample)
