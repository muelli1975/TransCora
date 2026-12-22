"""Heading sorting preserves selected jobs and uses numeric video metadata."""
from fractions import Fraction
import math
import re
from tkinter import ttk

from .theme import BORDER, HOVER_BG, SECONDARY_BG


def style_table_headings(tree):
    """Keep Tk's native headings and hit areas, drawing each shared edge once."""
    from tkinter import PhotoImage

    style = ttk.Style(tree)
    element = 'Column.rules'
    if element not in style.element_names():
        # The transparent centre keeps the theme's normal and active cell colours.
        def rules(divider):
            image = PhotoImage(master=tree, width=5, height=5)
            image.put(BORDER, to=(0, 3, 5, 5))
            if divider:
                image.put(BORDER, to=(3, 0, 5, 5))
            return image

        normal, last = rules(True), rules(False)
        tree._root()._heading_rules = normal, last
        style.element_create(element, 'image', normal, ('user1', last), border=2, padding=2, sticky='nsew')
        layout = style.layout('Treeview.Heading')
        style.layout('Treeview.Heading', [(element if name == 'Treeheading.border' else name, options)
                                          for name, options in layout])
    # Mark the final column without taking over Tk's pointer handling.
    tree.tk.call(tree, 'heading', tree['columns'][-1], 'state', 'user1')


class FileListSorter:
    def __init__(self, panel, labels):
        self.panel = panel
        self.tree = panel.tree
        style_table_headings(self.tree)
        self.tree.tag_configure('odd', background=SECONDARY_BG)
        self.tree.tag_configure('even', background=HOVER_BG)
        self._row_order = ()
        self.labels = labels
        self.column = None
        self.descending = False
        owner = getattr(panel,'owner',panel)
        self.localizer = owner.localizer
        for column in labels:
            self.tree.heading(column,command=lambda key=column:self.sort(key))

    def busy(self):
        owner = getattr(self.panel,'owner',self.panel)
        return self.panel.busy or owner.busy or getattr(getattr(owner,'images',None),'busy',False)

    def key(self, job):
        if self.column == 'fps':
            try:
                return Fraction(job.source_fps)
            except (ValueError,TypeError,ZeroDivisionError):
                return None
        if self.column == 'duration':
            value = job.source_duration
            return value if value is not None and math.isfinite(value) else None
        value = self.tree.set(job.id,self.column)
        return tuple(int(part) if index%2 else part.casefold() for index,part in enumerate(re.split(r'(\d+)',value)))

    def sort(self, column):
        if self.busy():
            return
        self.descending = not self.descending if self.column == column else False
        self.column = column
        self.refresh()

    def shade_rows(self):
        # Colours follow the displayed order, including jobs without metadata.
        rows = self.tree.get_children()
        if rows != self._row_order:
            for index, row in enumerate(rows):
                self.tree.item(row, tags=('even' if index % 2 else 'odd',))
            self._row_order = rows

    def refresh(self):
        if self.column is None or self.busy():
            self.shade_rows()
            return
        known, missing = [], []
        for job in self.panel.jobs:
            key = self.key(job)
            (missing if key is None else known).append((job,key))
        known.sort(key=lambda item:item[1],reverse=self.descending)
        self.panel.jobs[:] = [job for job,_ in known+missing]
        for index,job in enumerate(self.panel.jobs):
            self.tree.move(job.id,'',index)
        self.shade_rows()
        for column,label in self.labels.items():
            suffix = (' ▼' if self.descending else ' ▲') if column == self.column else ''
            self.localizer.heading(self.tree,column,label+suffix)
