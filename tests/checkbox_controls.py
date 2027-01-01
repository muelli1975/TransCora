"""Exercise CTk checkbox input, geometry and visible drawing state without running inference."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from transcora.gui import theme
from transcora.gui.theme import ctk


def colors(canvas, tag):
    return {canvas.itemcget(i, "fill").lower() for i in canvas.find_withtag(tag)}


def exercise(win, label, compact):
    frame = tk.Frame(win, bg=theme.APP_BG)
    frame.pack()
    before = ttk.Button(frame,text="1")
    before.pack()
    hidden = tk.Frame(frame)
    # A normal redraw must use CTk's border alone, even with the checkmark on.
    from unittest.mock import patch
    passive = theme.checkbox(hidden, label, tk.BooleanVar(win))
    with patch.object(passive, "_edge", wraps=passive._edge) as extra:
        passive._draw()
        assert colors(passive._canvas,"border_parts")=={"#757575"}
        passive.select()
        assert colors(passive._canvas,"border_parts")=={theme.GOLD}
        theme.set_control_state(passive,"disabled")
        assert colors(passive._canvas,"border_parts")=={theme.DISABLED}
        assert colors(passive._canvas,"checkmark")=={theme.TEXT}
        extra.assert_not_called()
    theme.set_control_state(passive,"normal")
    passive.pack()
    var = tk.BooleanVar(win)
    events = []
    check = theme.checkbox(frame,label,var,lambda: events.append(var.get()))
    if compact:
        check.configure(height=18,checkbox_width=17,checkbox_height=17)
    check.pack()
    other = tk.Frame(frame)
    theme.checkbox(other,label,tk.BooleanVar(win)).pack()
    after = ttk.Button(frame,text="2")
    after.pack()
    win.update()
    field,box = check._text_label,check._canvas
    def geometry():
        return [(w.winfo_width(),w.winfo_height()) for w in (frame,check,field,box)]
    side = 17 if compact else 24
    assert check.cget("corner_radius") == 2
    assert check.cget("checkbox_width") == check.cget("checkbox_height") == side
    initial = geometry()
    assert field.winfo_reqwidth() <= field.winfo_width(), (label,initial)
    assert before.tk_focusNext() is field and after.tk_focusPrev() is field, "hidden tab target"
    before.focus_force()
    win.update()
    before.event_generate("<Tab>")
    win.update()
    assert win.focus_get() is field and box.find_withtag("key_edge")
    assert colors(box,"border_parts")=={"#757575"}
    for child in (field,box):
        child.event_generate("<Enter>")
        win.update()
        assert colors(box,"inner_parts")=={theme.PANEL_BG}
        assert colors(box,"border_parts")=={theme.GOLD_LIGHT}
        child.event_generate("<Button-1>")
        win.update()
        assert var.get() and colors(box,"inner_parts")=={theme.GOLD}
        assert colors(box,"border_parts")=={theme.GOLD_LIGHT}
        assert colors(box,"checkmark")=={theme.TEXT}
        child.event_generate("<Leave>")
        win.update()
        assert colors(box,"border_parts")=={theme.GOLD}
        field.focus_force()
        win.update()
        for _ in range(3):
            field.event_generate("<KeyPress-space>")
        field.event_generate("<KeyRelease-space>")
        win.update()
        assert not var.get() and not box.find_withtag("checkmark")
    assert events==[True,False]*2,events
    var.set(True)
    theme.set_control_state(check,"disabled")
    win.update()
    assert before.tk_focusNext() is after and after.tk_focusPrev() is before
    for child in (field,box):
        child.event_generate("<Enter>")
        child.event_generate("<Button-1>")
        win.update()
        assert colors(box,"inner_parts")=={theme.DISABLED}
        assert colors(box,"checkmark")=={theme.TEXT} and not box.find_withtag("key_edge")
        child.event_generate("<Leave>")
    assert events==[True,False]*2 and var.get() and geometry()==initial
    theme.set_control_state(check,"normal")
    after.focus_force()
    win.update()
    after.event_generate("<Shift-Tab>")
    win.update()
    assert win.focus_get() is field and box.find_withtag("key_edge")
    assert geometry()==initial
    frame.destroy()
    print("CHECKBOX",label,compact,initial,events,flush=True)


def scrolled(win):
    canvas=tk.Canvas(win,width=460,height=130,yscrollincrement=1,bd=0,highlightthickness=0)
    canvas.pack()
    content=tk.Frame(canvas)
    canvas.create_window(0,0,anchor="nw",window=content)
    controls=[theme.checkbox(content,str(i),tk.BooleanVar(win)) for i in range(20)]
    for control in controls:
        control.pack()
    win.update()
    canvas.configure(scrollregion=canvas.bbox("all"))
    for control in controls+list(reversed(controls)):
        control.focus_force()
        win.update()
        top=control.winfo_rooty()-canvas.winfo_rooty()
        assert 0<=top<=canvas.winfo_height()-control.winfo_height(), (top,canvas.yview())
    canvas.destroy()


win=tk.Tk()
win.geometry("800x600+0+0")
try:
    for size in (1,1.25,1.5):
        ctk.set_widget_scaling(size)
        for label in ("Unterordner mitverarbeiten","Include subfolders"):
            for compact in (False,True):
                exercise(win,label,compact)
        scrolled(win)
finally:
    win.destroy()
print("CHECKBOX PASS 12 field cases, 120 focus positions")
