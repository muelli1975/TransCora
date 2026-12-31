"""Stereo tools' shared Nachtgold palette and ttk widget states."""
import tkinter as tk
from tkinter import ttk
from . import ui_standard
import customtkinter as ctk
import sys

APP_BG = "#111111"
SECONDARY_BG = "#181818"
PANEL_BG = "#202020"
HOVER_BG = "#282828"
BORDER = "#333333"
TEXT = "#f2f2f2"
MUTED = "#b8b8b8"
DISABLED = "#727272"
GOLD = "#9c7c38"
GOLD_LIGHT = "#c6a95e"


class _CheckBox(ctk.CTkCheckBox):
    """Keep the original box and caption as one keyboard target."""
    _over = _focused = _space_down = False
    _release = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        label = self._text_label
        label.configure(takefocus=self.register(lambda _: int(self.winfo_viewable() and self._state == 'normal')))
        label.bind('<FocusIn>', self._focus_in)
        label.bind('<FocusOut>', self._focus_out)
        label.bind('<KeyPress-space>', self._press_space)
        label.bind('<KeyRelease-space>', self._release_space)

    def _press_space(self, event):
        if self._release is not None:
            self.after_cancel(self._release)
            self._release = None
        if not self._space_down and self._state == 'normal':
            self._space_down = True
            self.toggle()
        return 'break'

    def _clear_space(self):
        self._space_down = False
        self._release = None

    def _release_space(self, event):
        if self._release is None:
            self._release = self.after_idle(self._clear_space)
        return 'break'

    def _focus_in(self, event):
        self._focused = True
        self._edge()
        # A tab into a scrolled catalogue must expose the entire checkbox.
        parent = self.master
        while parent is not None:
            if isinstance(parent, tk.Canvas) and parent.cget('scrollregion'):
                y = self.winfo_rooty() - parent.winfo_rooty()
                bottom = y + self.winfo_height() - parent.winfo_height()
                offset = min(y, 0) or max(bottom, 0)
                if offset:
                    upper, lower = parent.yview()
                    parent.yview_moveto(upper + offset*(lower-upper)/max(1,parent.winfo_height()))
            parent = parent.master

    def _focus_out(self, event):
        self._focused = self._space_down = False
        self._edge()

    def _on_enter(self, event=0):
        self._over = True
        self._edge()

    def _on_leave(self, event=0):
        self._over = False
        self._edge()

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        # CTk already draws the normal checked and unchecked borders.
        if self._over or self._focused:
            self._edge()

    def _edge(self):
        enabled = self._state == 'normal'
        color = self._fg_color if self._check_state else self._border_color
        if enabled and self._over and self._hover:
            color = self._hover_color
        color = self._apply_appearance_mode(color)
        canvas = self._canvas
        canvas.itemconfig('border_parts', fill=color, outline=color)
        canvas.delete('key_edge')
        if self._focused and enabled and not self._over:
            w = round(self._apply_widget_scaling(self._checkbox_width)) - 1
            h = round(self._apply_widget_scaling(self._checkbox_height)) - 1
            r = round(self._apply_widget_scaling(self._corner_radius))
            for line in ((r,0,w-r,0),(r,h,w-r,h),(0,r,0,h-r),(w,r,w,h-r)):
                canvas.create_line(*line, fill=GOLD_LIGHT, width=1, dash=(3,2), tags='key_edge')


def checkbox(parent, text, variable, command=None):
    return _CheckBox(parent, text=text, variable=variable, command=command,
                           bg_color=PANEL_BG, fg_color=GOLD, hover_color=GOLD_LIGHT,
                           border_color='#757575', checkmark_color=TEXT, text_color=TEXT,
                           text_color_disabled=DISABLED, height=28, checkbox_width=24, checkbox_height=24, corner_radius=2,
                           font=('Segoe UI' if sys.platform == 'win32' else 'Helvetica', 12))


def set_control_state(widget, state):
    """Apply the same disabled checkbox colors as the other Stereo tools."""
    if isinstance(widget, ctk.CTkCheckBox):
        widget.configure(state=state, fg_color=DISABLED if state == 'disabled' else GOLD,
                         hover_color=DISABLED if state == 'disabled' else GOLD_LIGHT)
    else:
        widget.configure(state=state)


def apply_theme(root):
    ctk.set_appearance_mode('dark')
    if root.tk.call('tk', 'windowingsystem') == 'x11':
        # Match the compact checkboxes and keep ordinary settings visible at 860 px.
        from tkinter import font
        if 'Liberation Sans' in font.families(root):
            for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
                font.nametofont(name, root=root).configure(family='Liberation Sans')
    root.configure(background=APP_BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=APP_BG, foreground=TEXT, bordercolor=BORDER,
                    darkcolor=BORDER, lightcolor=BORDER)
    # Match the Stereo-Tools segmented selector: dark inactive segments,
    # gold selection and the existing light-gold selected hover state.
    style.configure("TNotebook", background=APP_BG, borderwidth=0, tabmargins=(10, 4, 10, 0))
    style.configure("TNotebook.Tab", background=SECONDARY_BG, foreground=TEXT,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    padding=(18, 4), focuscolor=GOLD_LIGHT)
    tab_colors = [("disabled", SECONDARY_BG), ("selected", "active", GOLD_LIGHT),
                  ("selected", GOLD), ("active", HOVER_BG)]
    style.map("TNotebook.Tab", background=tab_colors,
              padding=[("selected", (18, 4)), ("!selected", (18, 4))],
              foreground=[("disabled", DISABLED), ("selected", APP_BG)],
              lightcolor=[("selected", GOLD), ("!selected", BORDER)],
              darkcolor=[("selected", GOLD), ("!selected", BORDER)])
    style.configure("TButton", background=SECONDARY_BG, foreground=TEXT,
                    bordercolor=BORDER, padding=(9, 5), focusthickness=1, focuscolor=GOLD_LIGHT)
    style.map("TButton", background=[("disabled", SECONDARY_BG), ("active", HOVER_BG)],
              foreground=[("disabled", DISABLED)], bordercolor=[("disabled", BORDER), ("active", BORDER)])
    # ui_standard sets the button roles and their states on Map.
    style.configure("TMenubutton", background=SECONDARY_BG, foreground=TEXT,
                    bordercolor=BORDER, padding=(9, 5), arrowcolor=GOLD_LIGHT)
    style.map("TMenubutton", background=[("active", HOVER_BG)], foreground=[("disabled", DISABLED)])
    style.configure("TCheckbutton", background=APP_BG, foreground=TEXT,
                    indicatorbackground=SECONDARY_BG, indicatorforeground=TEXT)
    style.map("TCheckbutton", background=[("disabled", APP_BG), ("active", APP_BG)],
              foreground=[("disabled", DISABLED)],
              indicatorbackground=[("disabled", "selected", DISABLED), ("disabled", SECONDARY_BG),
                                   ("selected", GOLD), ("active", HOVER_BG)])
    style.configure("TRadiobutton", background=APP_BG, foreground=TEXT,
                    indicatorbackground=SECONDARY_BG, indicatorforeground=TEXT)
    style.map("TRadiobutton", background=[("active", APP_BG)],
              foreground=[("disabled", DISABLED)],
              indicatorbackground=[("selected", GOLD), ("active", HOVER_BG)])
    style.configure("TCombobox", fieldbackground=PANEL_BG, background=HOVER_BG, arrowcolor=GOLD_LIGHT)
    style.map("TCombobox", fieldbackground=[("disabled", PANEL_BG), ("readonly", PANEL_BG)],
              foreground=[("disabled", DISABLED), ("readonly", TEXT)],
              arrowcolor=[("disabled", DISABLED)], background=[("disabled", HOVER_BG), ("active", BORDER)],
              selectbackground=[("disabled", PANEL_BG), ("readonly", PANEL_BG)],
              selectforeground=[("disabled", DISABLED), ("readonly", TEXT)])
    style.configure("TEntry", fieldbackground=SECONDARY_BG, foreground=TEXT, insertcolor=TEXT)
    style.map("TEntry", fieldbackground=[("disabled", SECONDARY_BG)], foreground=[("disabled", DISABLED)])
    style.configure("Bordered.TFrame", background=APP_BG, borderwidth=1, relief="solid",
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER)
    style.configure("Treeview", background=PANEL_BG, fieldbackground=PANEL_BG, foreground=TEXT, rowheight=25)
    style.map("Treeview", bordercolor=[("focus", BORDER)], background=[("selected", GOLD_LIGHT)], foreground=[("selected", APP_BG)])
    style.configure("Treeview.Heading", background=PANEL_BG, foreground=GOLD_LIGHT)
    style.map("Treeview.Heading", background=[("active", HOVER_BG)])
    style.configure("Horizontal.TProgressbar", background=GOLD, troughcolor=BORDER)
    style.configure("Horizontal.TScale", background=SECONDARY_BG, troughcolor=BORDER)
    style.map("Horizontal.TScale", background=[("disabled", DISABLED), ("active", GOLD_LIGHT), ("!disabled", GOLD_LIGHT)])
    ui_standard.control_colors(style)
    root.option_add("*TCombobox*Listbox.background", SECONDARY_BG)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", HOVER_BG)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)

    # Colour only the outer edge. Keep the existing padding, hover and disabled states.
    for role in ('TMenubutton', 'TEntry', 'TSpinbox', 'TCombobox'):
        edge = style.map(role, 'bordercolor')
        style.map(role, bordercolor=[('focus', '!disabled', '!active', GOLD_LIGHT), *edge])
        if role == 'TEntry':
            for option in ('lightcolor', 'darkcolor'):
                bevel = style.map(role, option)
                style.map(role, **{option: [('focus', '!disabled', style.lookup(role, option)), *bevel]})
        if role == 'TMenubutton':
            # Hide the dotted inner mark without changing the size of the widget.
            style.map(role, focuscolor=[('focus', '!disabled', '!active',
                                          style.lookup(role, 'background', ('focus',)))])
    return style
