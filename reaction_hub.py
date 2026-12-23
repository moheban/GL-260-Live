"""Native reaction workspace with contextual chemistry and reactor editors."""

import copy
import csv
import json
import math
import tkinter as tk
from dataclasses import asdict
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from reaction_hub_model import (
    PRESSURE_FACTORS,
    REACTOR_DEFAULTS,
    Z_MODE_AUTO,
    Z_MODE_MANUAL,
    analyze_reactors,
    finite_number,
    selected_gas_model,
    template_payload,
    time_hours_scale,
)

PAPER = "#f5f7f8"
WHITE = "#ffffff"
INK = "#21333d"
MUTED = "#596e78"
ACCENT = "#087f83"
LINE = "#d9e3e6"
METRICS = {
    "Cumulative uptake": ("cumulative_gas_mol", "Gas uptake (mol)"),
    "Cycle uptake": ("cycle_gas_delta_mol", "Gas uptake per cycle (mol)"),
    "Completion": ("completion_pct", "Estimated completion (%)"),
    "Product mass": ("product_mass_g", "Estimated product (g)"),
    "Product amount": ("product_mol", "Estimated product (mol)"),
    "Uptake rate": ("uptake_rate_psi_per_hour", "Pressure uptake rate (PSI/hour)"),
    "Pressure slope": ("pressure_slope_psi_per_hour", "Pressure slope (PSI/hour)"),
}


def label(parent, text="", *, size=10, color=INK, bold=False, **kwargs):
    """Create a consistently styled label; returns a packed-by-caller Tk widget.

    parent is the owning widget, text/size/color/bold define typography; kwargs
    pass Tk options. Creates one widget; invalid options raise Tk errors.
    """
    return tk.Label(
        parent,
        text=text,
        bg=parent.cget("bg"),
        fg=color,
        font=("Segoe UI", size, "bold" if bold else "normal"),
        **kwargs,
    )


def action(parent, text, command, *, primary=False):
    """Return a keyboard-accessible flat action button without placing it.

    Takes parent, label and callback. Creates a button; callback errors follow
    Tk's normal reporting. Primary indicates the single emphasized action.
    """
    return tk.Button(
        parent,
        text=text,
        command=command,
        relief="flat",
        bd=0,
        padx=12,
        pady=7,
        cursor="hand2",
        font=("Segoe UI", 10),
        bg=ACCENT if primary else parent.cget("bg"),
        fg=WHITE if primary else INK,
        activebackground=LINE,
        highlightthickness=1,
        highlightbackground=LINE,
    )


def draw_structure(canvas, graph, cx, cy, scale=1.0, tag=""):
    """Draw an explicit atom/bond graph around (cx, cy) without chemistry inference.

    graph holds atoms [element,x,y] and bonds [index,index,order]; scale controls
    display size and tag enables selection. Returns None, mutates only canvas.
    Malformed user graphs are ignored; formula/mass remain explicit model inputs.
    """
    atoms = graph.get("atoms", [])
    if not atoms:
        return
    try:
        center_x = sum(float(a[1]) for a in atoms) / len(atoms)
        center_y = sum(float(a[2]) for a in atoms) / len(atoms)
        positions = [
            (cx + (a[1] - center_x) * scale, cy + (a[2] - center_y) * scale)
            for a in atoms
        ]
        for start, end, order in graph.get("bonds", []):
            x1, y1 = positions[start]
            x2, y2 = positions[end]
            distance = max(math.hypot(x2 - x1, y2 - y1), 1)
            dx, dy = -(y2 - y1) / distance * 3, (x2 - x1) / distance * 3
            for offset in range(int(order)):
                shift = offset - (int(order) - 1) / 2
                canvas.create_line(
                    x1 + dx * shift,
                    y1 + dy * shift,
                    x2 + dx * shift,
                    y2 + dy * shift,
                    fill=INK,
                    width=1.7,
                    tags=tag,
                )
        colors = {"O": "#b53c3c", "N": "#2f60a0", "Na": "#6452a0"}
        for atom, (px, py) in zip(atoms, positions, strict=True):
            canvas.create_oval(
                px - 12, py - 12, px + 12, py + 12, fill=WHITE, outline="", tags=tag
            )
            canvas.create_text(
                px,
                py,
                text=atom[0],
                fill=colors.get(atom[0], INK),
                font=("Segoe UI", 12, "bold"),
                tags=tag,
            )
    except (IndexError, TypeError, ValueError):
        return


def starter_graph(species_id):
    """Return explicit display structures for the example; unknown IDs return {}.

    No side effects or inferred formulae. Condensed atom labels preserve the
    species identity without claiming an automatic chemical structure parser.
    """
    graphs = {
        "methanol": {"atoms": [["CH3", -28, 0], ["OH", 28, 0]], "bonds": [[0, 1, 1]]},
        "carbon_monoxide": {
            "atoms": [["C−", -26, 0], ["O+", 26, 0]],
            "bonds": [[0, 1, 3]],
        },
        "methyl_formate": {
            "atoms": [
                ["H", -56, 0],
                ["C", -12, 0],
                ["O", -12, -42],
                ["O", 32, 25],
                ["CH3", 78, 0],
            ],
            "bonds": [[0, 1, 1], [1, 2, 2], [1, 3, 1], [3, 4, 1]],
        },
        "sodium_methoxide": {
            "atoms": [["CH3", -35, 0], ["O−", 15, 0], ["Na+", 66, 0]],
            "bonds": [[0, 1, 1]],
        },
    }
    return copy.deepcopy(graphs.get(species_id, {}))


class StructureEditor(tk.Toplevel):
    """Small atom/bond sketch surface; stored drawings never override stoichiometry."""

    def __init__(self, parent, graph, on_save):
        """Open a sketch editor for graph and callback; edits stay local until Save.

        parent is a Tk window, graph is JSON-safe, on_save accepts its replacement.
        Creates a Toplevel; Tk construction errors propagate, Cancel discards edits.
        """
        super().__init__(parent, bg=PAPER)
        self.title("Molecular sketch")
        self.geometry("760x510")
        self.transient(parent)
        self.graph = copy.deepcopy(graph or {"atoms": [], "bonds": []})
        self.on_save, self.selected, self.dragging = on_save, None, None
        self.history = []
        self.tool = tk.StringVar(self, "Move")
        self.element = tk.StringVar(self, "C")
        self.order = tk.StringVar(self, "1")
        bar = tk.Frame(self, bg=WHITE, padx=14, pady=10)
        bar.pack(fill="x")
        label(bar, "Sketch", size=16, bold=True).pack(side="left", padx=(0, 20))
        for tool in ("Move", "Atom", "Bond", "Erase"):
            ttk.Radiobutton(bar, text=tool, value=tool, variable=self.tool).pack(
                side="left", padx=4
            )
        ttk.Combobox(
            bar,
            textvariable=self.element,
            width=5,
            values=("C", "O", "N", "H", "S", "Cl", "Na", "CH3", "OH", "O−", "Na+"),
        ).pack(side="left", padx=6)
        ttk.Combobox(
            bar,
            textvariable=self.order,
            state="readonly",
            width=3,
            values=("1", "2", "3"),
        ).pack(side="left")
        self.canvas = tk.Canvas(self, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=16, pady=12)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        footer = tk.Frame(self, bg=PAPER, padx=16, pady=12)
        footer.pack(fill="x")
        label(
            footer,
            "Atom: click to place. Bond: select two atoms. Move: drag.\n"
            "Drawing is an annotation; enter formula and molar mass "
            "in the material inspector.",
            size=9,
            color=MUTED,
            justify="left",
        ).pack(side="left")
        action(footer, "Undo", self.undo).pack(side="left", padx=10)
        action(footer, "Cancel", self.destroy).pack(side="right")
        action(footer, "Save sketch", self.save, primary=True).pack(
            side="right", padx=6
        )
        self.canvas.bind("<Configure>", self.redraw)
        self.bind("<Control-z>", self.undo)

    def redraw(self, _event=None):
        """Repaint graph and selection after edits; no return or model changes.

        Optional Tk event is ignored. Drawing failures follow the shared renderer.
        """
        self.canvas.delete("all")
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        # Stored coordinates use canvas-centered space so resize preserves layout.
        for start, end, order in self.graph.get("bonds", []):
            a, b = self.graph["atoms"][start], self.graph["atoms"][end]
            dx, dy = b[1] - a[1], b[2] - a[2]
            length = max(math.hypot(dx, dy), 1)
            for n in range(order):
                shift = (n - (order - 1) / 2) * 5
                self.canvas.create_line(
                    a[1] + width / 2 - dy / length * shift,
                    a[2] + height / 2 + dx / length * shift,
                    b[1] + width / 2 - dy / length * shift,
                    b[2] + height / 2 + dx / length * shift,
                    fill=INK,
                    width=2,
                )
        for index, (atom, x, y) in enumerate(self.graph.get("atoms", [])):
            px, py = x + width / 2, y + height / 2
            self.canvas.create_oval(
                px - 16,
                py - 16,
                px + 16,
                py + 16,
                fill="#e0f3f2" if index == self.selected else WHITE,
                outline="",
            )
            self.canvas.create_text(
                px, py, text=atom, font=("Segoe UI", 14, "bold"), fill=INK
            )

    def hit(self, event):
        """Return atom index within 20 pixels of Tk event, else None; read-only."""
        for i, (_, x, y) in enumerate(self.graph.get("atoms", [])):
            if (
                math.hypot(
                    event.x - x - self.canvas.winfo_width() / 2,
                    event.y - y - self.canvas.winfo_height() / 2,
                )
                < 20
            ):
                return i
        return None

    def press(self, event):
        """Dispatch pointer edit by tool; snapshot undo before local graph mutation.

        Takes a button event and returns None. Invalid bond self-links are ignored;
        deleting atoms remaps bond indices to keep the saved graph consistent.
        """
        index, tool = self.hit(event), self.tool.get()
        self.history.append(copy.deepcopy(self.graph))
        if tool == "Atom":
            atom = self.element.get().strip()
            if atom:
                if index is None:
                    self.graph.setdefault("atoms", []).append(
                        [
                            atom,
                            event.x - self.canvas.winfo_width() / 2,
                            event.y - self.canvas.winfo_height() / 2,
                        ]
                    )
                else:
                    self.graph["atoms"][index][0] = atom
        elif tool == "Bond" and index is not None:
            if self.selected is not None and index != self.selected:
                pair = {self.selected, index}
                self.graph["bonds"] = [
                    b for b in self.graph.get("bonds", []) if set(b[:2]) != pair
                ]
                self.graph["bonds"].append(
                    [self.selected, index, int(self.order.get())]
                )
                self.selected = None
            else:
                self.selected = index
        elif tool == "Erase" and index is not None:
            self.graph["atoms"].pop(index)
            self.graph["bonds"] = [
                [a - (a > index), b - (b > index), order]
                for a, b, order in self.graph.get("bonds", [])
                if index not in (a, b)
            ]
            self.selected = None
        elif tool == "Move":
            self.dragging = index
            self.selected = index
        self.redraw()

    def drag(self, event):
        """Move grabbed atom to event coordinates; local edits, returns None."""
        if self.dragging is not None:
            self.graph["atoms"][self.dragging][1:] = [
                event.x - self.canvas.winfo_width() / 2,
                event.y - self.canvas.winfo_height() / 2,
            ]
            self.redraw()

    def release(self, _event=None):
        """End pointer movement; optional Tk event, no errors or graph changes."""
        self.dragging = None

    def undo(self, _event=None):
        """Restore the last local graph snapshot; empty history is a no-op."""
        if self.history:
            self.graph = self.history.pop()
            self.selected = self.dragging = None
            self.redraw()

    def save(self):
        """Send copied drawing to caller; close only when callback succeeds."""
        self.on_save(copy.deepcopy(self.graph))
        self.destroy()


class ReactionHub(tk.Frame):
    """Reaction-first workspace backed by the application's existing run pipeline."""

    def __init__(self, parent, app, api):
        """Build canvas, reactor list, inspector and charts for app and module API.

        parent owns this Frame; api supplies the real app globals without cyclic
        imports. Creates widgets and binds state refresh, never mutates data traces.
        Tk errors propagate. Saved run restoration is driven by the JSON variable.
        """
        super().__init__(parent, bg=PAPER)
        self.app, self.api = app, api
        self.selection = None
        self._restoring = False
        self._refresh_job = None
        self._analysis = None
        self._reactor_apply = None
        self._reactor_dirty = False
        self.result = None
        self._result_signature = None
        self.figure = None
        self.graphs = {}
        self.reactors = []
        self.state_var = tk.StringVar(app, "{}")
        app._reaction_source_vars["reaction_hub_state"] = self.state_var
        self.state_var.trace_add("write", self.schedule_restore)
        self.metric = tk.StringVar(app, "Cumulative uptake")
        self.scope = tk.StringVar(app, "All reactors")
        self.scope_note = tk.StringVar(app, "Analyze to compare independent reactors.")
        self._scope_ids = {"All reactors": None}
        self._views = {}
        self.template_name = tk.StringVar(app, "")
        self._build()
        self.restore()
        self.bind("<Visibility>", self.check_freshness)

    def _build(self):
        """Construct workspace widgets; no inputs/return, Tk errors propagate.

        Sections keep the reaction and reactors ahead of analysis. Only the selected
        object exposes editable fields, reducing simultaneous operator decisions.
        """
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        header = tk.Frame(self, bg=WHITE, padx=20, pady=12)
        header.grid(row=0, column=0, sticky="ew")
        label(header, "Reaction Hub", size=20, bold=True).pack(side="left", padx=(0, 20))
        self.run_combo = ttk.Combobox(
            header,
            textvariable=self.app._reaction_run_display_var,
            state="readonly",
            width=24,
        )
        self.run_combo.pack(side="left")
        self.run_combo.bind("<<ComboboxSelected>>", self.select_run)
        self.app._reaction_run_selector = self.run_combo
        action(header, "Save run", self.save_run).pack(side="right", padx=(8, 0))
        action(header, "Analyze reaction", self.calculate, primary=True).pack(
            side="right", padx=8
        )
        self.scroll = tk.Canvas(self, bg=PAPER, highlightthickness=0)
        self.scroll.grid(row=2, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.scroll.yview)
        scrollbar.grid(row=2, column=1, sticky="ns")
        self.scroll.configure(yscrollcommand=scrollbar.set)
        self.body = tk.Frame(self.scroll, bg=PAPER, padx=20, pady=14)
        self.body.columnconfigure(0, weight=1)
        self.window_id = self.scroll.create_window((0, 0), window=self.body, anchor="nw")
        self.scroll.bind("<Configure>", self.resize_body)
        self.body.bind("<Configure>", self.resize_body)
        self.scheme_header = tk.Frame(self.body, bg=PAPER)
        self.scheme_header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        label(self.scheme_header, "01   Reaction scheme", size=13, bold=True).pack(
            side="left"
        )
        action(self.scheme_header, "+ New reaction", self.new_scheme).pack(side="right")
        action(self.scheme_header, "Edit scheme", self.edit_scheme).pack(
            side="right", padx=6
        )
        self.template_combo = ttk.Combobox(
            self.scheme_header,
            textvariable=self.template_name,
            state="readonly",
            width=42,
        )
        self.template_combo.pack(side="right", padx=12)
        self.template_combo.bind("<<ComboboxSelected>>", self.choose_template)
        scheme_host = tk.Frame(self.body, bg=WHITE)
        scheme_host.grid(row=1, column=0, sticky="ew")
        self.scheme = tk.Canvas(
            scheme_host,
            bg=WHITE,
            height=200,
            highlightthickness=1,
            highlightbackground=LINE,
            cursor="hand2",
        )
        self.scheme.pack(fill="x")
        scheme_scroll = ttk.Scrollbar(
            scheme_host, orient="horizontal", command=self.scheme.xview
        )
        scheme_scroll.pack(fill="x")
        self.scheme.configure(xscrollcommand=scheme_scroll.set)
        self.scheme.bind("<Configure>", self.draw_scheme)
        self.scheme.bind("<Button-1>", self.select_material)
        self.scheme.bind("<Double-Button-1>", self.edit_scheme)
        self.scheme.bind("<Return>", self.edit_scheme)
        self.scheme.configure(takefocus=True)
        middle = tk.Frame(self.body, bg=PAPER)
        middle.grid(row=2, column=0, sticky="ew", pady=16)
        middle.columnconfigure(0, weight=3)
        middle.columnconfigure(1, weight=2, minsize=290)
        reactor_area = tk.Frame(middle, bg=PAPER)
        reactor_area.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        reactor_header = tk.Frame(reactor_area, bg=PAPER)
        reactor_header.pack(fill="x", pady=(0, 8))
        label(reactor_header, "02   Reactor setup", size=13, bold=True).pack(side="left")
        action(reactor_header, "+ Add reactor", self.add_reactor).pack(side="right")
        self.reactor_canvas = tk.Canvas(
            reactor_area,
            bg=WHITE,
            height=205,
            highlightthickness=1,
            highlightbackground=LINE,
        )
        self.reactor_canvas.pack(fill="x")
        self.reactor_canvas.bind("<Configure>", self.draw_reactors)
        self.reactor_canvas.bind("<Button-1>", self.select_reactor)
        label(
            reactor_area,
            "Independent gas inventories • all-reactor uptake is their sum\n"
            "Select a vessel to assign Columns traces and imported cycles.",
            color=MUTED,
            size=9,
            anchor="w",
            justify="left",
        ).pack(fill="x", pady=(6, 0))
        self.inspector = tk.Frame(
            middle,
            bg=WHITE,
            padx=16,
            pady=12,
            highlightthickness=1,
            highlightbackground=LINE,
        )
        self.inspector.grid(row=0, column=1, sticky="nsew")
        self.status = tk.StringVar(
            self, "Define the reaction, assign traces and cycles, then analyze."
        )
        label(
            self,
            textvariable=self.status,
            color=MUTED,
            anchor="w",
            justify="left",
            wraplength=1000,
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=8)
        results_header = tk.Frame(self.body, bg=PAPER)
        results_header.grid(row=3, column=0, sticky="ew")
        label(results_header, "03   Reaction analysis", size=13, bold=True).pack(
            side="left"
        )
        action(results_header, "Export analysis…", self.export).pack(side="right")
        action(
            results_header,
            "Open plot tab",
            self.open_plot,
        ).pack(side="right", padx=6)
        scope_bar = tk.Frame(self.body, bg=PAPER)
        scope_bar.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        label(scope_bar, "View", bold=True).pack(side="left", padx=(0, 8))
        self.scope_picker = ttk.Combobox(
            scope_bar,
            textvariable=self.scope,
            values=["All reactors"],
            state="disabled",
            width=30,
        )
        self.scope_picker.pack(side="left")
        self.scope_picker.bind("<<ComboboxSelected>>", self.change_scope)
        label(
            scope_bar,
            textvariable=self.scope_note,
            color=MUTED,
            justify="left",
            wraplength=550,
        ).pack(side="left", padx=12)
        self.kpis = tk.Frame(self.body, bg=WHITE, padx=12, pady=14)
        self.kpis.grid(row=5, column=0, sticky="ew", pady=10)
        self.kpi_vars = {}
        for i, text in enumerate(
            (
                "Completion estimate",
                "Total uptake",
                "Latest cycle uptake",
                "Product estimate",
                "Time to completion",
            )
        ):
            self.kpis.columnconfigure(i, weight=1)
            panel = tk.Frame(self.kpis, bg=WHITE)
            panel.grid(row=0, column=i, sticky="nsew", padx=12)
            label(panel, text, color=MUTED, size=9).pack(anchor="w")
            var = tk.StringVar(self, "—")
            self.kpi_vars[text] = var
            label(panel, textvariable=var, size=17, bold=True, color=ACCENT).pack(
                anchor="w", pady=(5, 0)
            )
        self.progress = ttk.Progressbar(self.body, maximum=100)
        self.progress.grid(row=6, column=0, sticky="ew", pady=(0, 10))
        chart_header = tk.Frame(self.body, bg=PAPER)
        chart_header.grid(row=7, column=0, sticky="ew", pady=(4, 8))
        self.metric_buttons = {}
        for text in list(METRICS)[:4]:
            button = ttk.Radiobutton(
                chart_header,
                text=text,
                value=text,
                variable=self.metric,
                command=self.draw_chart,
            )
            button.pack(side="left", padx=(0, 9))
            self.metric_buttons[text] = button
        self.metric_picker = ttk.Combobox(
            chart_header,
            textvariable=self.metric,
            values=list(METRICS),
            state="readonly",
            width=20,
        )
        self.metric_picker.pack(side="right")
        self.metric_picker.bind("<<ComboboxSelected>>", self.draw_chart)
        plot_host = tk.Frame(self.body, bg=WHITE)
        plot_host.grid(row=8, column=0, sticky="ew")
        self.figure = Figure(figsize=(10, 3.2), dpi=100, facecolor=WHITE)
        self.chart = FigureCanvasTkAgg(self.figure, master=plot_host)
        self.chart.get_tk_widget().pack(fill="both", expand=True)
        NavigationToolbar2Tk(self.chart, plot_host).update()
        self.interpretation = tk.StringVar(
            self, "No analysis yet. Missing data will stay unavailable."
        )
        label(
            self.body,
            textvariable=self.interpretation,
            anchor="w",
            justify="left",
            wraplength=1000,
            color=MUTED,
        ).grid(row=9, column=0, sticky="ew", pady=12)
        detail = ttk.Notebook(self.body)
        detail.grid(row=10, column=0, sticky="ew")
        self.tables = {}
        table_specs = {
            "Cycles": (
                "cycle_id",
                "source_cycle_id",
                "pressure_trace",
                "cycle_gas_delta_mol",
                "cumulative_gas_mol",
                "completion_pct",
                "product_mass_g",
            ),
            "Materials": ("material", "initial", "remaining", "formed"),
            "Reactors": ("name", "headspace_l", "cycle_count", "uptake_mol", "backend"),
        }
        for title, columns in table_specs.items():
            host = ttk.Frame(detail)
            detail.add(host, text=title)
            tree = ttk.Treeview(host, columns=columns, show="headings", height=6)
            for key in columns:
                heading = {
                    "headspace_l": "Headspace (L)",
                    "uptake_mol": "Uptake (mol)",
                    "initial": "Initial (mol)",
                    "remaining": "Remaining (mol)",
                    "formed": "Formed (mol)",
                    "product_mass_g": "Product estimate (g)",
                    "completion_pct": "Completion estimate (%)",
                    "cumulative_gas_mol": "Total uptake (mol)",
                    "cycle_gas_delta_mol": "Cycle uptake (mol)",
                    "source_cycle_id": "Source cycle",
                    "pressure_trace": "Pressure trace",
                }.get(key, key.replace("_", " ").title())
                tree.heading(key, text=heading)
                tree.column(key, width=150, minwidth=110, stretch=True)
            tree.pack(fill="x")
            horizontal = ttk.Scrollbar(host, orient="horizontal", command=tree.xview)
            horizontal.pack(fill="x")
            tree.configure(xscrollcommand=horizontal.set)
            self.tables[title] = tree
        footer = tk.Frame(self.body, bg=PAPER)
        footer.grid(row=11, column=0, sticky="ew", pady=12)
        action(footer, "Duplicate run", self.app._duplicate_reaction_dashboard_run).pack(
            side="left"
        )
        action(footer, "Archive run", self.app._archive_reaction_dashboard_run).pack(
            side="left", padx=6
        )
        action(footer, "Other measurement sources…", self.open_sources).pack(side="right")
        # Reuse the application's scoped wheel routing, without binding globally.
        self.app._reaction_dashboard_canvas = self.scroll
        self.app._reaction_dashboard_inner = self.body
        self.app._bind_reaction_dashboard_mousewheel_recursive(self.body)

    def resize_body(self, event=None):
        """Keep scroll body at viewport width; coalesced redraws use widget Configure.

        Optional Tk event, no return. Tcl errors only occur during destroyed UI.
        """
        width = max(self.scroll.winfo_width(), 1)
        self.scroll.itemconfigure(self.window_id, width=width)
        self.scroll.configure(scrollregion=self.scroll.bbox("all"))

    def schedule_restore(self, *_args):
        """Coalesce profile/run JSON writes into one idle refresh; no return.

        Tk trace arguments are unused. No analysis is launched during restoration.
        """
        if not self._restoring:
            if self._refresh_job is not None:
                self.after_cancel(self._refresh_job)
            self._refresh_job = self.after_idle(self.restore)

    def restore(self):
        """Restore saved drawings/reactors and refresh selected template; no inputs.

        Updates UI, clears stale analysis, and leaves imported cycles untouched.
        Malformed JSON yields an empty setup with an explanatory status.
        """
        self._refresh_job = None
        try:
            state = json.loads(self.state_var.get() or "{}")
            if not isinstance(state, dict):
                raise ValueError("setup must be an object")
            raw_reactors = list(state.get("reactors") or [])
            self.graphs = dict(state.get("structures") or {})
            if not all(isinstance(r, dict) for r in raw_reactors):
                raise ValueError("reactors must contain objects")
            self.reactors = [{**REACTOR_DEFAULTS, **r} for r in raw_reactors]
        except (ValueError, TypeError) as exc:
            self.reactors, self.graphs = [], {}
            self.status.set(f"Saved reactor setup could not be read: {exc}")
        self.result = self._analysis = None
        self._reactor_dirty = False
        self._reactor_apply = None
        self.refresh_templates()
        self.clear_results()
        self.draw_scheme()
        self.draw_reactors()
        self.show_charge()
        self.app._refresh_reaction_run_selector()

    def persist(self):
        """Write JSON-safe reactor/drawing state into existing profile source fields.

        No inputs/return. Suppresses its own trace to preserve current inspector;
        serialization errors propagate and prevent silently losing edits.
        """
        self._restoring = True
        try:
            self.state_var.set(
                json.dumps({"reactors": self.reactors, "structures": self.graphs})
            )
        finally:
            self._restoring = False
        self.invalidate()

    def refresh_templates(self):
        """Refresh human-readable model choices from app registry; no model changes."""
        self.template_lookup = {}
        for template in self.app._reaction_templates.values():
            display = template.name
            ordinal = 2
            while display in self.template_lookup:
                display = f"{template.name} ({ordinal})"
                ordinal += 1
            self.template_lookup[display] = template.template_id
        self.template_combo.configure(values=list(self.template_lookup))
        active = self.app._reaction_active_template()
        self.template_name.set(
            next(
                (
                    name
                    for name, key in self.template_lookup.items()
                    if key == active.template_id
                ),
                active.name,
            )
        )

    def choose_template(self, _event=None):
        """Load the selected definition and reset stale results; optional Tk event.

        Uses app's normal template-selection path; saved reactor assignments stay.
        """
        if not self.commit_reactor_edits():
            self.refresh_templates()
            return
        self.app._reaction_template_var.set(
            self.template_lookup[self.template_name.get()]
        )
        self.app._on_reaction_template_selected()
        self.invalidate()
        self.draw_scheme()
        self.show_charge()

    def invalidate(self, *_args):
        """Mark calculated outputs stale after an input edit; clear exportable cache.

        Optional trace args ignored, no return. Existing legacy plot cache is also
        cleared so plots from an earlier setup cannot be exported as current.
        """
        self.result = self._analysis = None
        self._result_signature = None
        self.app._reaction_dashboard_last_result = None
        self.status.set("Setup changed · analyze to refresh estimates.")
        self.clear_results()

    def clear_results(self):
        """Clear estimates, scope caches and tables after setup changes.

        No inputs/return or source mutations. Disables scope selection until a
        successful analysis; Tk errors propagate as widget lifecycle defects.
        """
        self._views = {}
        self.scope_picker.configure(state="disabled")
        self.scope_note.set("Analyze to compare independent reactors.")
        for var in self.kpi_vars.values():
            var.set("—")
        self.progress["value"] = 0
        for tree in self.tables.values():
            tree.delete(*tree.get_children())
        self.interpretation.set("Analyze the current setup to populate estimates.")
        self.draw_chart()

    def draw_scheme(self, _event=None):
        """Render reaction steps as selectable molecular objects; no model mutation.

        Takes optional Configure event. Uses saved sketches or formula fallback,
        with horizontal scroll for complex schemes rather than shrinking text.
        """
        canvas = self.scheme
        canvas.delete("all")
        template = self.app._reaction_active_template()
        species = {s.species_id: s for s in template.species}
        steps = list(template.steps)
        canvas.configure(height=max(185, len(steps) * 180))
        self.material_hits = []
        width = max(canvas.winfo_width(), 300)
        graphs = self.graphs.get(template.template_id, {})
        for row, step in enumerate(steps):
            consumed = [(key, -n) for key, n in step.stoichiometry.items() if n < 0]
            produced = [(key, n) for key, n in step.stoichiometry.items() if n > 0]
            objects = consumed + [(None, 0)] + produced
            gap = max(width / max(len(objects), 1), 150)
            cy = row * 180 + 82
            canvas.create_text(
                16,
                row * 180 + 18,
                text=step.name,
                anchor="w",
                fill=MUTED,
                font=("Segoe UI", 9),
            )
            for index, (key, coefficient) in enumerate(objects):
                cx = gap * (index + 0.5)
                if key is None:
                    canvas.create_line(
                        cx - 40, cy, cx + 40, cy, arrow="last", fill=ACCENT, width=2
                    )
                    catalysts = [
                        s.name for s in species.values() if s.role == "catalyst"
                    ]
                    if catalysts:
                        canvas.create_text(
                            cx,
                            cy - 28,
                            text=" / ".join(catalysts),
                            width=gap,
                            fill=MUTED,
                            font=("Segoe UI", 9),
                        )
                    continue
                item = species.get(key)
                if item is None:
                    continue
                graph = graphs.get(key) or starter_graph(key)
                if graph.get("atoms"):
                    draw_structure(canvas, graph, cx, cy, min(1, (gap - 30) / 170))
                else:
                    canvas.create_text(
                        cx,
                        cy,
                        text=item.formula or item.name,
                        font=("Segoe UI", 20),
                        fill=INK,
                        width=gap - 16,
                    )
                canvas.create_text(
                    cx,
                    cy + 52,
                    text=f"{coefficient:g}  {item.name}",
                    fill=INK,
                    font=("Segoe UI", 10),
                    width=gap - 12,
                )
                canvas.create_text(
                    cx,
                    cy + 74,
                    text=f"{item.phase}  ·  {item.molar_mass_g_mol:g} g/mol",
                    fill=MUTED,
                    font=("Segoe UI", 9),
                )
                self.material_hits.append(
                    (cx - gap / 2, row * 180 + 30, cx + gap / 2, row * 180 + 175, key)
                )
                if index + 1 < len(objects) and objects[index + 1][0] is not None:
                    canvas.create_text(
                        cx + gap / 2, cy, text="+", fill=MUTED, font=("Segoe UI", 20)
                    )
        canvas.configure(scrollregion=canvas.bbox("all"))

    def select_material(self, event):
        """Open material's charge/sketch inspector from a scheme click; no return."""
        for x1, y1, x2, y2, key in self.material_hits:
            if x1 <= self.scheme.canvasx(event.x) <= x2 and y1 <= event.y <= y2:
                self.show_charge(key)
                break

    def _reset_inspector(self, title, subtitle):
        """Replace inspector contents and heading for an object; returns None.

        title/subtitle are strings; destroys previous widgets, preserving Tk vars.
        """
        for child in self.inspector.winfo_children():
            child.destroy()
        label(self.inspector, title, size=13, bold=True, anchor="w").pack(fill="x")
        label(
            self.inspector,
            subtitle,
            size=9,
            color=MUTED,
            anchor="w",
            justify="left",
            wraplength=350,
        ).pack(fill="x", pady=(3, 10))

    def show_charge(self, species_id=None):
        """Show meaningful material inputs using existing template variables.

        Optional species_id filters charge fields; all-charge action restores the
        reaction-wide view. Edits invalidate prior estimates. No numeric parsing
        occurs until Analyze; app validation retains responsibility for required inputs.
        """
        if not self.commit_reactor_edits():
            return
        self._reactor_apply = None
        template = self.app._reaction_active_template()
        species = next(
            (s for s in template.species if s.species_id == species_id), None
        )
        self._reset_inspector(
            species.name if species else "Reaction charge",
            "Amounts apply to the whole reaction across all reactors.",
        )
        for field in template.input_fields:
            if species_id and field.target_species_id not in (species_id, None):
                continue
            var = self.app._reaction_input_vars.get(field.field_id)
            if var is None:
                continue
            row = tk.Frame(self.inspector, bg=WHITE)
            row.pack(fill="x", pady=3)
            label(row, field.label + (" *" if field.required else ""), size=9).pack(
                side="left"
            )
            label(row, field.units, size=9, color=MUTED).pack(side="right", padx=(4, 0))
            entry = ttk.Entry(row, textvariable=var, width=13)
            entry.pack(side="right", padx=(8, 0))
            entry.bind("<KeyRelease>", self.invalidate)
        controls = tk.Frame(self.inspector, bg=WHITE)
        controls.pack(fill="x", pady=(12, 0))
        if species:
            action(controls, "Draw structure…", lambda: self.sketch(species_id)).pack(
                side="left"
            )
            action(controls, "All amounts", self.show_charge).pack(side="right")
        else:
            label(
                controls,
                "Select a molecule above to sketch its structure.",
                color=MUTED,
                size=9,
            ).pack(anchor="w")

    def sketch(self, species_id):
        """Open atom/bond editor for a species ID; save drawings into profile state.

        No return. Cancel leaves state unchanged; sketch is explicitly independent
        of formula and stoichiometric inputs to avoid unvalidated chemistry inference.
        """
        template_id = self.app._reaction_active_template().template_id
        graph = self.graphs.get(template_id, {}).get(species_id) or starter_graph(
            species_id
        )

        def save(graph):
            """Persist species drawing, invalidate results and repaint scheme."""
            self.graphs.setdefault(template_id, {})[species_id] = graph
            self.persist()
            self.draw_scheme()

        StructureEditor(self.winfo_toplevel(), graph, save)

    def add_reactor(self):
        """Add an unassigned vessel and open its inspector; no return.
        Geometry defaults are editable and never applied until trace/cycle mapping.
        No source or cycle assignments are guessed from the current screen.
        New reactors use the selected gas's endpoint Z model; legacy saved reactors
        retain their manual Z through REACTOR_DEFAULTS during restore.
        """
        reactor = {
            "id": self.api["uuid"].uuid4().hex,
            "name": f"Reactor {len(self.reactors) + 1}",
            "volume_l": "1",
            "liquid_l": "0",
            "pressure": "",
            "temperature": "",
            "pressure_unit": "psig",
            "temperature_unit": "C",
            "atmosphere_atm": "1",
            "z": "1",
            "z_mode": Z_MODE_AUTO,
            "gas_fraction": "1",
            "cycles": [],
            "enabled": True,
        }
        self.reactors.append(reactor)
        self.persist()
        self.draw_reactors()
        self.show_reactor(reactor)

    def draw_reactors(self, _event=None):
        """Render compact vessel silhouettes with mapping readiness; optional Tk event.

        Mutates only canvas items. Uses wrapping rows as reactor count grows.
        """
        canvas = self.reactor_canvas
        canvas.delete("all")
        self.reactor_hits = []
        width = max(canvas.winfo_width(), 380)
        count = max(int(width // 190), 1)
        canvas.configure(height=max(205, math.ceil(len(self.reactors) / count) * 175))
        if not self.reactors:
            canvas.create_text(
                width / 2,
                83,
                text="Add your first reactor",
                font=("Segoe UI", 16),
                fill=INK,
            )
            canvas.create_text(
                width / 2,
                119,
                text="Vessel → pressure + temperature → cycles",
                font=("Segoe UI", 10),
                fill=MUTED,
            )
        for i, reactor in enumerate(self.reactors):
            cx, top = (i % count + 0.5) * width / count, (i // count) * 175 + 15
            color = ACCENT if reactor.get("enabled", True) else MUTED
            canvas.create_oval(
                cx - 27, top + 14, cx + 27, top + 34, fill=PAPER, outline=color, width=2
            )
            canvas.create_rectangle(
                cx - 27, top + 24, cx + 27, top + 79, fill=PAPER, outline=color, width=2
            )
            canvas.create_oval(
                cx - 27, top + 69, cx + 27, top + 89, fill=PAPER, outline=color, width=2
            )
            canvas.create_line(cx, top, cx, top + 25, fill=color, width=2)
            canvas.create_line(cx - 20, top, cx + 20, top, fill=color, width=2)
            canvas.create_text(
                cx,
                top + 108,
                text=reactor.get("name", "Reactor"),
                fill=INK,
                font=("Segoe UI", 11, "bold"),
                width=width / count - 10,
            )
            ready = bool(
                reactor.get("pressure")
                and reactor.get("temperature")
                and reactor.get("cycles")
            )
            canvas.create_text(
                cx,
                top + 133,
                text=(
                    f"{len(reactor['cycles'])} cycles assigned"
                    if ready
                    else "Assign traces & cycles"
                ),
                fill=color,
                font=("Segoe UI", 9),
            )
            self.reactor_hits.append(
                (
                    cx - width / count / 2,
                    top - 10,
                    cx + width / count / 2,
                    top + 160,
                    reactor,
                )
            )

    def select_reactor(self, event):
        """Select reactor silhouette using local pointer coordinates; no model edits."""
        for x1, y1, x2, y2, reactor in self.reactor_hits:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.show_reactor(reactor)
                break

    def trace_columns(self):
        """Return Columns-tab assigned names present in current dataframe; read-only.

        Missing frames or unapplied selections yield an empty list, never an
        arbitrary numeric-column guess. Grouped and scalar roles are supported.
        """
        applied = self.api.get("trace_groups") or {}
        names = list(
            dict.fromkeys(
                entry["column"]
                for entries in applied.values()
                for entry in entries
                if entry.get("column") and entry.get("series") is not None
            )
        )
        if names:
            return names
        frame = getattr(self.app, "df", None)
        if frame is None:
            return []
        groups = self.app._get_column_trace_groups()
        names = []
        for values in groups.values():
            if isinstance(values, str):
                values = [values]
            for name in values or []:
                if name in frame.columns and name not in names:
                    names.append(name)
        for name in (self.app.columns or {}).values():
            if isinstance(name, str) and name in frame.columns and name not in names:
                names.append(name)
        return names

    def show_reactor(self, reactor):
        """Show contextual geometry/trace editor for mutable reactor mapping.
        Applies edits explicitly to avoid halfway numerical inputs changing results.
        No return. Validation errors stay in inspector; source arrays remain intact.
        Shows the selected gas model and disables fixed-Z editing in automatic
        mode. Mode changes mark the setup dirty and are saved by Apply reactor.
        """
        if not self.commit_reactor_edits():
            return
        self._reset_inspector(
            reactor.get("name", "Reactor"),
            "Vessel and liquid + internals define gas headspace.",
        )
        variables = {}
        specs = [
            ("name", "Name", None),
            ("volume_l", "Vessel volume (L)", None),
            ("liquid_l", "Liquid + internals (L)", None),
            ("pressure", "Pressure trace", self.trace_columns()),
            ("temperature", "Temperature trace", self.trace_columns()),
            ("pressure_unit", "Pressure unit", list(PRESSURE_FACTORS)),
            ("temperature_unit", "Temperature unit", ["C", "K", "F"]),
            ("atmosphere_atm", "Atmosphere (atm)", None),
            ("z_mode", "Compressibility Z", [Z_MODE_AUTO, Z_MODE_MANUAL]),
            ("z", "Manual Z", None),
            ("gas_fraction", "Reactant-gas fraction", None),
        ]
        widgets = {}
        for key, title, values in specs:
            row = tk.Frame(self.inspector, bg=WHITE)
            row.pack(fill="x", pady=2)
            label(row, title, size=9).pack(side="left")
            var = tk.StringVar(self, str(reactor.get(key, REACTOR_DEFAULTS.get(key, ""))))
            variables[key] = var
            if values is None:
                widget = ttk.Entry(row, textvariable=var, width=20)
            else:
                widget = ttk.Combobox(
                    row, textvariable=var, values=values, state="readonly", width=18
                )
            widget.pack(side="right", padx=(8, 0))
            widgets[key] = widget
            if key in {"pressure", "temperature"}:
                # Expose full names without forcing a wide inspector; the popup
                # requests enough text width for the longest available trace.
                popdown = self.tk.call("ttk::combobox::PopdownWindow", widget)
                self.tk.call(
                    f"{popdown}.f.l",
                    "configure",
                    "-width",
                    max((len(str(value)) for value in values), default=18),
                )
                label(
                    self.inspector,
                    textvariable=var,
                    size=9,
                    color=MUTED,
                    anchor="w",
                    justify="left",
                    wraplength=350,
                ).pack(fill="x", pady=(0, 3))
        gas_note = tk.StringVar(self)
        label(
            self.inspector,
            textvariable=gas_note,
            size=9,
            color=MUTED,
            wraplength=350,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        def update_z_mode(*_args):
            """Refresh gas-model guidance and manual-Z availability; returns None.
            Ignores optional Tk trace arguments, changes only inspector widgets.
            Unsupported gases direct operators to manual mode; invalid preset
            properties are displayed instead of interrupting the Tk callback.
            """
            automatic = variables["z_mode"].get() == Z_MODE_AUTO
            widgets["z"].configure(state="disabled" if automatic else "normal")
            try:
                model = selected_gas_model(
                    self.app._reaction_active_template(), self.api.get("GAS_PRESETS", {})
                )
                message = (
                    f"{model['name']}: Z is calculated at each cycle endpoint from "
                    "absolute pressure and temperature using van der Waals (pure gas)."
                    if model
                    else "No model for the selected gas. Choose Manual and enter a known Z."
                )
            except ValueError as exc:
                message = str(exc)
            gas_note.set(
                message if automatic else "Fixed Z applies to all cycle endpoints."
            )

        variables["z_mode"].trace_add("write", update_z_mode)
        update_z_mode()
        enabled = tk.BooleanVar(self, reactor.get("enabled", True))
        ttk.Checkbutton(
            self.inspector, text="Include in reaction balance", variable=enabled
        ).pack(anchor="w", pady=5)
        buttons = tk.Frame(self.inspector, bg=WHITE)
        buttons.pack(fill="x", pady=(6, 0))

        def apply():
            """Validate and save geometry; errors preserve the inspector edits."""
            try:
                volume = finite_number(
                    variables["volume_l"].get(), "Vessel volume", positive=True
                )
                liquid = finite_number(
                    variables["liquid_l"].get(), "Liquid + internals", minimum=0
                )
                if liquid >= volume:
                    raise ValueError("Liquid + internals must be less than vessel volume.")
                if reactor.get("pressure") != variables["pressure"].get():
                    # Cycle numbers are local to a signal, including legacy runs
                    # that predate explicit cycle-pressure provenance.
                    reactor["cycles"] = []
                    reactor["cycle_pressure"] = variables["pressure"].get()
                reactor.update({key: var.get() for key, var in variables.items()})
                reactor["enabled"] = enabled.get()
                self.persist()
                self._reactor_dirty = False
                self.draw_reactors()
                self.status.set(
                    f"{reactor['name']} saved · headspace {volume - liquid:g} L. "
                    "Analyze to refresh."
                )
                return True
            except ValueError as exc:
                self.status.set(str(exc))
                return False

        def changed(*_args):
            """Mark inspector edits pending; invalidate estimates until applied."""
            self._reactor_dirty = True
            self.invalidate()
            self.status.set("Reactor edits pending · Apply reactor or Analyze to commit.")

        for variable in [*variables.values(), enabled]:
            variable.trace_add("write", changed)
        self._reactor_apply = apply
        action(buttons, "Apply reactor", apply, primary=True).pack(side="left")
        action(buttons, "Assign cycles…", lambda: self.assign_cycles(reactor)).pack(
            side="left", padx=6
        )
        action(buttons, "Remove", lambda: self.remove_reactor(reactor)).pack(side="right")
        label(
            self.inspector,
            "Apply reactor before analyzing. "
            "Traces must share the imported cycle sample grid.",
            size=9,
            color=MUTED,
            wraplength=350,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    def remove_reactor(self, reactor):
        """Remove reactor setup and clear estimates; leave source traces intact."""
        self._reactor_dirty = False
        self._reactor_apply = None
        self.reactors.remove(reactor)
        self.persist()
        self.draw_reactors()
        self.show_charge()

    def cycle_payload(self):
        """Return current cycles keyed by pressure column without changing markers.

        No inputs. Reuses the bounded per-trace report resolver and its Rust/Python
        segmentation paths. Returns a private payload; no source arrays are copied.
        Legacy imports remain usable. Resolver errors propagate rather than
        substituting another reactor's boundaries.
        """
        payload = dict(getattr(self.app, "_cycle_last_transfer_payload", None) or {})
        contexts = self.app._final_report_reactor_cycle_contexts()
        by_trace = {
            context["column"]: context["payload"].get("cycle_transfer") or []
            for context in contexts
        }
        # A legacy import belongs only to the active calculation trace. In a
        # multi-pressure workbook, absence of a context must not reuse its bounds.
        if not by_trace:
            active = self.app._cycle_primary_y_column_from_key(
                getattr(self.app, "_cycle_active_primary_y_trace_key", "")
            )
            if active:
                by_trace[active] = payload.get("cycle_transfer") or []
        payload["trace_cycles"] = by_trace
        return payload

    def assign_cycles(self, reactor):
        """Open explicit multi-selection of imported cycle IDs for one reactor.

        Commits pending reactor edits, then resolves that pressure trace's current
        Cycle Analysis markers/settings without changing the active trace. Apply
        saves IDs and pressure provenance. Missing cycles show visible instructions.
        """
        if not self.commit_reactor_edits():
            return
        pressure = reactor.get("pressure")
        if not pressure:
            self.status.set("Choose this reactor's pressure trace before assigning cycles.")
            return
        payload = self.cycle_payload()
        rows = (
            payload["trace_cycles"].get(pressure, [])
            if "trace_cycles" in payload
            else payload.get("cycle_transfer") or []
        )
        if not rows:
            self.status.set(
                f"No cycles available for {pressure}. Select that pressure trace "
                "in Cycle Analysis and identify its cycles first."
            )
            return
        window = tk.Toplevel(self, bg=PAPER)
        window.title(f"Assign cycles · {reactor['name']}")
        window.transient(self.winfo_toplevel())
        label(
            window,
            f"Select cycles for {reactor['name']}\n{pressure}",
            size=13,
            bold=True,
            wraplength=650,
            justify="left",
        ).pack(padx=18, pady=14)
        listing = tk.Listbox(
            window,
            selectmode="extended",
            exportselection=False,
            width=65,
            height=15,
            bg=WHITE,
            fg=INK,
            selectbackground=ACCENT,
            font=("Segoe UI", 10),
        )
        listing.pack(padx=18, fill="both", expand=True)
        for i, row in enumerate(rows):
            listing.insert(
                "end",
                f"Cycle {row.get('cycle_id')}     "
                f"samples {row.get('peak_index')} → {row.get('trough_index')}",
            )
            if reactor.get("cycle_pressure", pressure) == pressure and str(
                row.get("cycle_id")
            ) in reactor.get("cycles", []):
                listing.selection_set(i)

        def apply():
            """Store selected IDs, clear stale results and close; source intact."""
            reactor["cycles"] = [str(rows[i]["cycle_id"]) for i in listing.curselection()]
            reactor["cycle_pressure"] = pressure
            self.persist()
            self.draw_reactors()
            self.status.set(
                f"{reactor['name']}: {len(reactor['cycles'])} cycles assigned "
                f"to {pressure}."
            )
            window.destroy()

        buttons = tk.Frame(window, bg=PAPER, padx=18, pady=12)
        buttons.pack(fill="x")
        action(buttons, "Select all", lambda: listing.selection_set(0, "end")).pack(
            side="left"
        )
        action(buttons, "Apply cycles", apply, primary=True).pack(side="right")

    def resolve_analysis(self):
        """Resolve reactor-derived cycle data through native/fallback trace balance.
        Returns (payload, reactor audit, warnings), stores a private run cache.
        Raises ValueError on missing mappings/indices. Source dataframe is read-only;
        dataframe conversion happens once per assigned column for this analysis.
        Automatic Z resolves properties from the active reaction gas, independently
        of the Cycle Analysis gas selection; manual/legacy Z remains unchanged.
        """
        if self._analysis is not None:
            return self._analysis
        allowed = self.trace_columns()
        requested = {
            r.get(key)
            for r in self.reactors
            if r.get("enabled", True)
            for key in ("pressure", "temperature")
        }
        if any(name not in allowed for name in requested):
            raise ValueError("Assign current Columns-tab traces to every enabled reactor.")
        # Applied Columns arrays preserve the stitched-sheet separator rows used
        # by global cycle indices. Reading only self.df would misalign later sheets.
        applied = {
            entry["column"]: entry["series"]
            for entries in (self.api.get("trace_groups") or {}).values()
            for entry in entries
            if entry.get("column") and entry.get("series") is not None
        }
        frame = getattr(self.app, "df", None)
        columns = {}
        for name in requested:
            series = applied.get(name)
            if series is None:
                if frame is None:
                    raise ValueError("Load data and apply Columns before analysis.")
                series = frame[name]
            columns[name] = (
                self.api["pd"]
                .to_numeric(self.api["pd"].Series(series), errors="coerce")
                .to_numpy(dtype=float)
            )
        x = self.api.get("x")
        if x is not None and any(len(series) != len(x) for series in columns.values()):
            raise ValueError(
                "Reapply Columns: reactor traces and cycle axis are misaligned."
            )
        native = None
        if self.api["_is_rust_backend_enabled"]():
            try:
                backend = self.api["_load_rust_backend"]()
                native = getattr(backend, "reaction_trace_inventory_core", None)
            except Exception:
                # Incompatible or absent extensions cannot disable Python analysis.
                native = None
        payload = self.cycle_payload()
        x_label = str(self.api.get("selected_columns", {}).get("x") or "Cycle")
        self._analysis = analyze_reactors(
            self.reactors,
            columns,
            payload,
            x_label=x_label,
            native=native,
            gas_model=selected_gas_model(
                self.app._reaction_active_template(), self.api.get("GAS_PRESETS", {})
            )
            if any(
                r.get("z_mode") == Z_MODE_AUTO
                for r in self.reactors
                if r.get("enabled", True)
            )
            else None,
        )
        return self._analysis

    def calculate(self):
        """Run current reactor setup through existing stoichiometric application path.

        No inputs/return. Updates mode, results and status; invalid source data is
        handled by application's run error reporting and never displayed as zero.
        """
        if not self.commit_reactor_edits():
            return
        self.invalidate()
        template = self.app._reaction_active_template()
        try:
            for field in template.input_fields:
                text = self.app._reaction_input_vars[field.field_id].get().strip()
                if not text and not field.required:
                    continue
                amount = finite_number(text, field.label, minimum=0)
                if field.required and field.quantity in {"mass_g", "moles"} and amount <= 0:
                    raise ValueError(f"{field.label}: enter a positive charge.")
        except ValueError as exc:
            self.show_charge(field.target_species_id)
            self.scroll.yview_moveto(0)
            self.status.set(str(exc))
            return
        self.app._reaction_source_mode_var.set("reactor_traces")
        self.app._run_reaction_dashboard()
        result = self.app._reaction_dashboard_last_result
        if isinstance(result, dict):
            self.render_result(result)
            self.after_idle(self.reveal_analysis)
        else:
            self.status.set(self.app._reaction_warnings_var.get())

    def reveal_analysis(self):
        """Scroll to completed KPI results after Tk lays out the workspace.

        No inputs or return. Changes only the canvas viewport; destroyed widgets
        follow normal Tk error reporting. Idle scheduling avoids nested event loops.
        """
        self.resize_body()
        self.scroll.yview_moveto(
            max(0, self.scope_picker.master.winfo_y() - 40)
            / max(self.body.winfo_height(), 1)
        )

    def render_result(self, result):
        """Display one successful app result and its provenance; no recomputation.

        result is a dashboard mapping. Updates charts, estimates and audit tables;
        missing values render as unavailable. Returns None, no source mutations.
        """
        signature = self.input_signature()
        if result is self.result and self._result_signature != signature:
            self.invalidate()
            return
        self.result = result
        self._result_signature = signature
        self.prepare_views(result)
        self.change_scope()

    def prepare_views(self, result):
        """Cache display projections of a successful result by stable reactor ID.

        result is the canonical dashboard mapping. Copies cycle mappings, keeps
        trace-local IDs and sorts each reactor's observations by endpoint once.
        Updates only display caches/selector; never reruns gas balance or chemistry.
        Missing historical observations produce empty views; malformed data errors
        propagate. Shared-charge chemistry is intentionally absent in vessel views.
        """
        previous_id = self._scope_ids.get(self.scope.get())
        combined_rows = [dict(row) for row in result.get("cycle_series") or []]
        if self._analysis is not None:
            for row, source in zip(
                combined_rows, self._analysis[0].get("cycle_transfer") or [], strict=False
            ):
                row["source_cycle_id"] = source.get("source_cycle_id", source["cycle_id"])
                row["pressure_trace"] = (
                    "Multiple reactors"
                    if len(source.get("reactors") or []) > 1
                    else source.get("pressure_trace")
                )
        self._views = {
            None: {
                **result,
                "analysis_scope": "All reactors",
                "cycle_series": combined_rows,
            }
        }
        self._scope_ids = {"All reactors": None}
        for index, reactor in enumerate(result.get("reactor_analysis") or [], 1):
            reactor_id = reactor.get("id") or f"reactor-{index}"
            # Include ordinal and trace so duplicate vessel names remain distinct.
            title = (
                f"{index}. {reactor.get('name', 'Reactor')} ({reactor.get('pressure', '')})"
            )
            self._scope_ids[title] = reactor_id
            cumulative, rows = 0.0, []
            for observation in sorted(
                reactor.get("observations") or [],
                key=lambda row: float(row["trough_index"]),
            ):
                amount = observation["uptake_mol"]
                cumulative += amount
                rows.append(
                    {
                        **observation,
                        "source_cycle_id": observation["cycle_id"],
                        "x": observation.get("end_x")
                        if observation.get("end_x") is not None
                        else observation["cycle_id"],
                        "x_label": observation.get("x_label")
                        if observation.get("end_x") is not None
                        else "Cycle",
                        "cycle_gas_delta_mol": amount,
                        "cumulative_gas_mol": cumulative,
                    }
                )
            self._views[reactor_id] = {
                "template_name": result.get("template_name", "Reaction"),
                "analysis_scope": title,
                "reactor_id": reactor_id,
                "core": {"gas_uptake_mol": reactor.get("uptake_mol")},
                "cycle_series": rows,
                "reactor_analysis": [reactor],
                "warnings": list(result.get("warnings") or []),
            }
        self.scope.set(
            next(
                (name for name, key in self._scope_ids.items() if key == previous_id),
                "All reactors",
            )
        )
        self.scope_picker.configure(values=list(self._scope_ids), state="readonly")

    def view_result(self):
        """Return the cached selected scope mapping, or an empty mapping if stale.

        No inputs, side effects or exceptions. Canonical reaction data stays
        separate from reactor uptake views so saving a run retains the full audit.
        """
        if self.result is None:
            return {}
        return self._views.get(self._scope_ids.get(self.scope.get()), {})

    def change_scope(self, _event=None):
        """Refresh all visible outputs from the selected cached uptake scope.

        Optional Tk event is ignored; returns None. Changes metrics/tables/chart
        and scope explanation, without changing setup, balances or saved runs.
        Vessel views switch unsupported chemistry metrics to cumulative uptake.
        The interpretation honors manual limiting designations while retaining
        the calculated material-balance limiter as a separate audit label.
        Tk lifecycle errors propagate.
        """
        result = self.view_result()
        if not result:
            return
        individual = result.get("reactor_id") is not None
        self.scope_note.set(
            "Independent vessel uptake only. "
            "Shared-charge chemistry estimates are in All reactors."
            if individual
            else "Sum of independent vessel uptakes. "
            "Chemistry uses the reaction-wide charge."
        )
        metrics = self.available_metrics()
        self.metric_picker.configure(values=metrics)
        for metric, button in self.metric_buttons.items():
            button.configure(state="normal" if metric in metrics else "disabled")
        if self.metric.get() not in metrics:
            self.metric.set("Cumulative uptake")
        core, summary = result.get("core", {}), result.get("visual_summary", {})
        completion = core.get("completion_pct")
        uptake, product = core.get("gas_uptake_mol"), core.get("theoretical_yield_g")
        forecast = summary.get("forecast") or {}
        remaining = forecast.get("remaining_time")
        self.kpi_vars["Completion estimate"].set(self.format_value(completion, "%"))
        self.kpi_vars["Total uptake"].set(self.format_value(uptake, "mol"))
        rows = result.get("cycle_series") or []
        self.kpi_vars["Latest cycle uptake"].set(
            self.format_value(rows[-1].get("cycle_gas_delta_mol") if rows else None, "mol")
        )
        self.kpi_vars["Product estimate"].set(self.format_value(product, "g"))
        # Axis labels describe plotted data; use a compact duration unit in the
        # estimate so labels such as 'Elapsed Time (minutes)' do not fill the KPI.
        scale = time_hours_scale(forecast.get("time_unit", ""))
        duration_h = remaining * scale if remaining is not None and scale else None
        self.kpi_vars["Time to completion"].set(self.format_value(duration_h, "h"))
        self.progress["value"] = completion if completion is not None else 0
        note = forecast.get("confidence") or "Forecast unavailable."
        cycles = forecast.get("remaining_cycles")
        if cycles is not None:
            note = f"Estimated cycles remaining: {cycles:.2g}. " + note
        warnings = list(result.get("warnings") or [])
        limiting = summary.get("limiting")
        assessment = str(summary.get("next_action") or "")
        if limiting:
            source = summary.get("limiting_source", "calculated")
            assessment = f"Limiting reagent ({source}): {limiting}. " + assessment
            if source == "manual":
                assessment += (
                    f" Calculated material-balance limiter: "
                    f"{summary.get('calculated_limiting') or '--'}."
                )
        self.interpretation.set(assessment + "\n" + note + "\n" + " ".join(warnings))
        self.status.set(
            f"{result.get('template_name', 'Reaction')} · analysis current · "
            f"{self.scope.get()}"
        )
        self._fill_table("Cycles", result.get("cycle_series") or [])
        self._fill_table("Reactors", result.get("reactor_analysis") or [])
        template = self.app._reaction_active_template()
        initial, final = (
            core.get("initial_inventory_mol", {}),
            core.get("final_inventory_mol", {}),
        )
        materials = [
            {
                "material": s.name,
                "initial": initial.get(s.species_id, 0),
                "remaining": final.get(s.species_id, 0),
                "formed": max(final.get(s.species_id, 0) - initial.get(s.species_id, 0), 0),
            }
            for s in template.species
        ]
        self._fill_table("Materials", [] if individual else materials)
        self.draw_chart()

    def available_metrics(self):
        """Return chart/export metric names appropriate to the selected scope.

        No inputs, mutations or exceptions. Vessel views expose uptake quantities
        only because the setup has no separately defined vessel chemistry charges.
        """
        if self.view_result().get("reactor_id") is not None:
            return ["Cumulative uptake", "Cycle uptake", "Uptake rate", "Pressure slope"]
        return list(METRICS)

    @staticmethod
    def format_value(value, units=""):
        """Return finite numeric value plus units, or em dash for unavailable data.

        Takes optional numeric value and string units; pure formatting, no errors.
        """
        try:
            value = float(value)
            return f"{value:.4g} {units}".strip() if math.isfinite(value) else "—"
        except (TypeError, ValueError):
            return "—"

    def _fill_table(self, title, rows):
        """Replace named audit table rows using configured columns; no data changes.

        title selects a table, rows are mappings. Numeric values use compact
        formatting; errors in table selection propagate as programming defects.
        """
        tree = self.tables[title]
        tree.delete(*tree.get_children())
        for row in rows:
            values = [
                self.format_value(row.get(key))
                if isinstance(row.get(key), (int, float))
                else row.get(key, "—")
                for key in tree["columns"]
            ]
            tree.insert("", "end", values=values)

    def plot_metric(self, figure, metric):
        """Render a metric into Figure using cached cycle results; returns axes.

        figure/metric are explicit export/display targets. Missing points stay gaps,
        no cycle index is relabeled as elapsed time. Mutates only target figure.
        """
        figure.clear()
        axis = figure.add_subplot(111)
        key, ylabel = METRICS[metric]
        rows = self.view_result().get("cycle_series") or []
        pairs = [(row.get("x"), row.get(key)) for row in rows]
        values = [
            (float(x), float(y) if y is not None else float("nan"))
            for x, y in pairs
            if x is not None
        ]
        if values and any(math.isfinite(y) for _, y in values):
            axis.plot(
                [x for x, _ in values],
                [y for _, y in values],
                color=ACCENT,
                linewidth=2,
                marker="o",
                markersize=4,
            )
            axis.set_xlabel(str(rows[-1].get("x_label") or "Cycle"), color=MUTED)
        else:
            axis.text(
                0.5,
                0.5,
                "Chemistry estimates are available in All reactors"
                if self.view_result().get("reactor_id") is not None
                and metric in {"Completion", "Product mass", "Product amount"}
                else "No cycle data for this metric",
                ha="center",
                va="center",
                transform=axis.transAxes,
                color=MUTED,
            )
            axis.set_xlabel("Cycle", color=MUTED)
        axis.set_ylabel(ylabel, color=MUTED)
        axis.set_title(
            f"{metric} · {self.scope.get()}", loc="left", color=INK, fontsize=12, pad=16
        )
        axis.spines[["top", "right"]].set_visible(False)
        axis.spines[["bottom", "left"]].set_color(LINE)
        axis.tick_params(colors=MUTED)
        axis.grid(axis="y", color=LINE, linewidth=0.6)
        figure.subplots_adjust(left=0.1, right=0.97, bottom=0.22, top=0.83)
        return axis

    def draw_chart(self, _event=None):
        """Refresh selected embedded chart once; cached values only, no analysis."""
        if self.figure is not None:
            self.plot_metric(self.figure, self.metric.get())
            self.chart.draw_idle()

    def save_run(self):
        """Name/save current run using existing record and profile storage workflows.

        Opens a small dialog; saved state includes reactors/sketches and snapshots.
        Cancel has no effect. Disk persistence follows the app's profile-save action.
        """
        from tkinter import simpledialog

        if not self.commit_reactor_edits():
            return

        name = simpledialog.askstring(
            "Save reaction run",
            "Run name",
            parent=self,
            initialvalue=self.app._reaction_run_name_var.get(),
        )
        if name and name.strip():
            self.app._reaction_run_name_var.set(name.strip())
            self.app._save_reaction_dashboard_run()
            self.status.set(
                "Run saved in this workspace · save the application profile "
                "to keep it across sessions."
            )

    def open_sources(self):
        """Reveal retained alternative-source/calibration tools; no model mutations."""
        self.app._reaction_hub_notebook.select(self.app._reaction_hub_advanced)

    def commit_reactor_edits(self):
        """Apply pending reactor inspector values; return success without data edits.

        No inputs. Invalid geometry preserves inspector text and reports its error;
        successful commit updates profile state through the inspector callback.
        """
        if self._reactor_dirty and self._reactor_apply is not None:
            return self._reactor_apply()
        return True

    def select_run(self, event=None):
        """Commit pending reactor edits before named-run selection; optional Tk event.

        Returns None. Invalid geometry keeps the active run and restores its label.
        The existing application callback owns run snapshots and profile restoration.
        """
        if self.commit_reactor_edits():
            self.app._on_reaction_run_selected(event)
        else:
            self.app._refresh_reaction_run_selector()

    def input_signature(self):
        """Return a small identity/value signature to guard stale display and export.
        No inputs or mutations. Applied arrays are immutable app snapshots; their
        identities detect Columns refresh without hashing/copying whole workbooks.
        Cycle rows, per-trace markers, detection controls and typed inputs catch
        setup changes without rerunning segmentation during visibility callbacks.
        Includes the reaction definition and gas properties so a gas edit cannot
        leave automatic-Z estimates/export cached under the same template ID.
        The limiting designation also invalidates views when run/profile restores
        update the shared variable without firing a dropdown callback.
        """
        arrays = tuple(
            (entry.get("column"), id(entry.get("series")))
            for entries in (self.api.get("trace_groups") or {}).values()
            for entry in entries
        )
        payload = getattr(self.app, "_cycle_last_transfer_payload", None)
        cycle_state = {
            "store": getattr(self.app, "_cycle_trace_marker_store", {}),
            "active": getattr(self.app, "_cycle_active_primary_y_trace_key", ""),
            "live": {
                key: sorted(getattr(self.app, key, set()))
                for key in (
                    "_auto_peaks",
                    "_auto_troughs",
                    "_add_peaks",
                    "_add_troughs",
                    "_rm_peaks",
                    "_rm_troughs",
                )
            },
            "controls": {
                key: variable.get()
                for key in (
                    "auto_detect_cycles",
                    "cycle_use_auto_markers_in_manual_edit_mode",
                    "pk_prominence",
                    "pk_distance",
                    "pk_width",
                    "min_cycle_drop",
                    "pk_smoothing_window",
                    "cycle_auto_refine_radius",
                )
                if (variable := getattr(self.app, key, None)) is not None
            },
            "settings": {
                key: self.api.get("settings", {}).get(key)
                for key in (
                    "peak_smoothing_window",
                    "cycle_auto_refine_radius",
                    "cycle_auto_detect_enabled",
                    "cycle_use_auto_markers_in_manual_mode",
                )
            },
        }
        return (
            self.state_var.get(),
            self.app._reaction_template_var.get(),
            tuple((key, var.get()) for key, var in self.app._reaction_input_vars.items()),
            self.app._reaction_source_mode_var.get(),
            self.app._reaction_limiting_reagent_override_var.get(),
            tuple((key, var.get()) for key, var in self.app._reaction_source_vars.items()),
            id(getattr(self.app, "df", None)),
            arrays,
            json.dumps(payload or {}, sort_keys=True, default=str),
            json.dumps(cycle_state, sort_keys=True, default=str),
            json.dumps(
                template_payload(self.app._reaction_active_template()),
                sort_keys=True,
                default=str,
            ),
            json.dumps(self.api.get("GAS_PRESETS", {}), sort_keys=True, default=str),
        )

    def check_freshness(self, _event=None):
        """Clear estimates after source/input changes; return freshness bool.

        Optional visibility event is ignored. Does not launch analysis or mutate
        Columns/Cycle Analysis; invalidation prevents exporting stale results.
        """
        if self.result and self._result_signature != self.input_signature():
            self.invalidate()
        return self.result is not None

    def open_plot(self):
        """Open application's styled plot pipeline only for current results."""
        if self.check_freshness():
            self.app._open_reaction_dashboard_plot_in_new_tab()
        else:
            self.status.set("Analyze the current setup before opening its plot tab.")

    def export(self):
        """Export current chart or all metrics, audit data and setup from a dialog.

        No inputs/return. SVG/PNG/PDF use Matplotlib; the bundle includes all metric
        pages, cycle CSV and JSON provenance. Cancel is side-effect free; errors
        stay visible. Export never invokes stoichiometric recalculation.
        """
        if not self.check_freshness():
            self.status.set("Analyze the current setup before exporting results.")
            return
        window = tk.Toplevel(self, bg=PAPER)
        window.title("Export reaction analysis")
        window.transient(self.winfo_toplevel())
        window.grab_set()
        label(window, "Save reaction analysis", size=16, bold=True).pack(
            padx=24, pady=(20, 12)
        )
        label(window, f"View: {self.scope.get()}", color=MUTED).pack(padx=24, pady=(0, 8))

        def current():
            """Save selected metric in chosen image/vector format; report I/O errors."""
            path = filedialog.asksaveasfilename(
                parent=window,
                defaultextension=".png",
                filetypes=[("PNG", "*.png"), ("SVG", "*.svg"), ("PDF", "*.pdf")],
            )
            if path:
                try:
                    self.figure.savefig(path, dpi=300, facecolor=WHITE)
                    self.status.set(f"Saved {Path(path).name}")
                except (OSError, ValueError) as exc:
                    self.status.set(f"Export failed: {exc}")
            window.destroy()

        def bundle():
            """Write all metric plots and audit files to the chosen directory.

            Existing bundle names require overwrite confirmation. Partial I/O errors
            are reported; created files remain available for inspection.
            """
            directory = filedialog.askdirectory(
                parent=window, title="Reaction analysis export folder"
            )
            if not directory:
                return
            folder = Path(directory)
            targets = [
                folder / name
                for name in (
                    "reaction-metrics.pdf",
                    "reaction-cycles.csv",
                    "reaction-analysis.json",
                )
            ]
            if any(path.exists() for path in targets) and not messagebox.askyesno(
                "Replace existing export?",
                "Replace reaction export files in this folder?",
                parent=window,
            ):
                return
            try:
                with PdfPages(targets[0]) as pdf:
                    for metric in self.available_metrics():
                        figure = Figure(figsize=(10, 5), facecolor=WHITE)
                        self.plot_metric(figure, metric)
                        figure.suptitle(
                            self.result.get("template_name", "Reaction"),
                            fontsize=11,
                            color=MUTED,
                        )
                        pdf.savefig(figure)
                        figure.clear()
                rows = self.view_result().get("cycle_series") or []
                keys = list(dict.fromkeys(key for row in rows for key in row))
                with targets[1].open("w", newline="", encoding="utf-8-sig") as stream:
                    writer = csv.DictWriter(stream, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(rows)
                payload = {
                    "setup": json.loads(self.state_var.get()),
                    "definition": asdict(self.app._reaction_active_template()),
                    "inputs": self.app._reaction_dashboard_current_run_fields(),
                    "analysis_scope": self.scope.get(),
                    "analysis": self.view_result(),
                    "whole_reaction_analysis": self.result,
                }
                targets[2].write_text(
                    json.dumps(payload, indent=2, default=str), encoding="utf-8"
                )
                self.status.set(
                    "Exported all metric plots, cycle CSV "
                    "and reaction setup + analysis JSON."
                )
                window.destroy()
            except (OSError, ValueError, TypeError) as exc:
                self.status.set(f"Analysis export failed: {exc}")

        action(window, "Current plot · PNG / SVG / PDF", current).pack(
            fill="x", padx=24, pady=6
        )
        action(window, "All metric plots + audit bundle", bundle, primary=True).pack(
            fill="x", padx=24, pady=(6, 24)
        )

    def new_scheme(self):
        """Open an empty visual definition draft; no live reaction mutation."""
        SchemeEditor(self, None)

    def edit_scheme(self, _event=None):
        """Open a copy of current definition; optional event, no live mutation."""
        SchemeEditor(self, self.app._reaction_active_template())


class SchemeEditor(tk.Toplevel):
    """Visual reaction definition editor with atom/bond sketching and step control."""

    def __init__(self, hub, template):
        """Open definition draft from template or blank; edits commit only on Save.

        hub supplies application parser/storage, template is optional dataclass.
        Creates modal-style Toplevel without blocking the event loop. Tk errors
        propagate; invalid model inputs remain visible for correction.
        """
        super().__init__(hub.winfo_toplevel(), bg=PAPER)
        self.hub = hub
        self.title("Reaction scheme editor")
        self.geometry("1080x720")
        self.minsize(880, 620)
        self.transient(hub.winfo_toplevel())
        self.payload = (
            template_payload(template)
            if template
            else {
                "species": [],
                "steps": [
                    {"step_id": "step_1", "name": "Main reaction", "stoichiometry": {}}
                ],
                "input_fields": [],
                "yield_basis": {},
                "gas_species_id": "",
                "name": "New reaction",
            }
        )
        self.graphs = copy.deepcopy(
            hub.graphs.get(template.template_id, {}) if template else {}
        )
        self.name = tk.StringVar(
            self, self.payload["name"] + (" (copy)" if template else "")
        )
        self.step_index = 0
        self.selected = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        header = tk.Frame(self, bg=WHITE, padx=20, pady=14)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        label(header, "Reaction scheme", size=18, bold=True).pack(
            side="left", padx=(0, 20)
        )
        ttk.Entry(header, textvariable=self.name, width=40).pack(side="left")
        action(header, "Save definition", self.save, primary=True).pack(side="right")
        bar = tk.Frame(self, bg=PAPER, padx=20, pady=10)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        for role, title in (
            ("reactant", "+ Reactant"),
            ("reactant_gas", "+ Gas"),
            ("product", "+ Product"),
            ("catalyst", "+ Catalyst"),
        ):
            action(bar, title, lambda role=role: self.add_species(role)).pack(
                side="left", padx=(0, 5)
            )
        self.step_var = tk.StringVar(self, "")
        self.step_combo = ttk.Combobox(
            bar, textvariable=self.step_var, width=22, state="readonly"
        )
        self.step_combo.pack(side="left", padx=10)
        self.step_combo.bind("<<ComboboxSelected>>", self.choose_step)
        action(bar, "+ Step", self.add_step).pack(side="left")
        action(bar, "Remove step", self.remove_step).pack(side="left", padx=5)
        canvas_host = tk.Frame(self, bg=WHITE)
        canvas_host.grid(row=2, column=0, sticky="nsew", padx=(20, 8), pady=8)
        self.canvas = tk.Canvas(canvas_host, bg=WHITE, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(canvas_host, command=self.canvas.yview)
        scroll.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.bind("<Configure>", self.redraw)
        self.canvas.bind("<Button-1>", self.select)
        self.editor = tk.Frame(self, bg=WHITE, padx=16, pady=16, width=300)
        self.editor.grid(row=2, column=1, sticky="nsew", padx=(8, 20), pady=8)
        self.status = tk.StringVar(
            self,
            "Add molecules, then select each to edit amounts and draw its structure.",
        )
        label(
            self,
            textvariable=self.status,
            anchor="w",
            justify="left",
            wraplength=1000,
            color=MUTED,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", padx=20, pady=16)
        self.refresh_steps()
        self.show_species(None)

    def refresh_steps(self):
        """Refresh step selector after edits; no inputs/return or data effects."""
        values = [
            f"{i + 1}. {row['name']}" for i, row in enumerate(self.payload["steps"])
        ]
        self.step_combo.configure(values=values)
        self.step_var.set(values[self.step_index])
        self.redraw()

    def choose_step(self, _event=None):
        """Select a draft step by combobox position; refresh canvas and inspector."""
        self.step_index = self.step_combo.current()
        self.redraw()
        self.show_species(self.selected)

    def add_step(self):
        """Append a sequential step; Save requires reactants and products."""
        index = len(self.payload["steps"]) + 1
        self.payload["steps"].append(
            {
                "step_id": f"step_{index}_{self.hub.api['uuid'].uuid4().hex[:6]}",
                "name": f"Step {index}",
                "stoichiometry": {},
            }
        )
        self.step_index = index - 1
        self.refresh_steps()

    def remove_step(self):
        """Remove selected draft step when others remain; no live model mutation."""
        if len(self.payload["steps"]) > 1:
            self.payload["steps"].pop(self.step_index)
            self.step_index = min(self.step_index, len(self.payload["steps"]) - 1)
            self.refresh_steps()
            self.show_species(self.selected)
        else:
            self.status.set("A reaction requires at least one step.")

    def add_species(self, role):
        """Append a draft material with selected role; gas/product choices update basis.

        role is reactant/reactant_gas/product/catalyst. Creates stable species ID,
        default coefficient and empty mass/formula for explicit operator entry.
        """
        suffix = self.hub.api["uuid"].uuid4().hex[:6]
        species_id = f"material_{len(self.payload['species']) + 1}_{suffix}"
        item = {
            "species_id": species_id,
            "name": role.replace("_", " ").title(),
            "formula": "",
            "molar_mass_g_mol": 0,
            "phase": "gas" if role == "reactant_gas" else "liquid",
            "role": role,
            "initial_moles": 0,
        }
        self.payload["species"].append(item)
        if role != "catalyst":
            self.payload["steps"][self.step_index]["stoichiometry"][species_id] = (
                1 if role == "product" else -1
            )
        if role == "reactant_gas":
            self.payload["gas_species_id"] = species_id
        if role == "product":
            self.payload["yield_basis"]["product_species_id"] = species_id
        elif role == "reactant" and not self.payload["yield_basis"].get(
            "target_reactant_species_id"
        ):
            self.payload["yield_basis"]["target_reactant_species_id"] = species_id
        self.selected = item
        self.redraw()
        self.show_species(item)

    def redraw(self, _event=None):
        """Repaint draft molecular objects around an arrow; no model changes."""
        self.canvas.delete("all")
        self.hits = []
        width = max(self.canvas.winfo_width(), 500)
        self.canvas.create_line(
            width * 0.42, 80, width * 0.58, 80, arrow="last", fill=ACCENT, width=2
        )
        self.canvas.create_text(
            width / 2,
            37,
            text=self.payload["steps"][self.step_index]["name"],
            fill=MUTED,
            font=("Segoe UI", 10),
        )
        if not self.payload["species"]:
            self.canvas.create_text(
                width / 2,
                230,
                text="Build your reaction here",
                fill=MUTED,
                font=("Segoe UI", 17),
            )
        stoich = self.payload["steps"][self.step_index]["stoichiometry"]
        columns = max(int(width // 190), 1)
        for i, item in enumerate(self.payload["species"]):
            cx, cy = (i % columns + 0.5) * width / columns, (i // columns) * 150 + 175
            key = item["species_id"]
            chosen = self.selected and self.selected["species_id"] == key
            if chosen:
                self.canvas.create_rectangle(
                    cx - 84,
                    cy - 62,
                    cx + 84,
                    cy + 73,
                    outline=ACCENT,
                    width=2,
                    fill="#f0fafa",
                )
            graph = self.graphs.get(key) or starter_graph(key)
            if graph.get("atoms"):
                draw_structure(self.canvas, graph, cx, cy - 8, 0.7)
            else:
                self.canvas.create_text(
                    cx,
                    cy - 8,
                    text=item.get("formula") or "◇",
                    fill=INK,
                    font=("Segoe UI", 23),
                )
            self.canvas.create_text(
                cx,
                cy + 38,
                text=item["name"],
                fill=INK,
                font=("Segoe UI", 10),
                width=170,
            )
            n = stoich.get(key, 0)
            text = (
                "Catalyst"
                if item.get("role") == "catalyst"
                else (
                    f"{'Reactant' if n < 0 else 'Product'} · {abs(n):g}"
                    if n
                    else "Not in this step"
                )
            )
            self.canvas.create_text(
                cx, cy + 61, text=text, fill=MUTED, font=("Segoe UI", 9)
            )
            self.hits.append((cx - 90, cy - 65, cx + 90, cy + 78, item))
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def select(self, event):
        """Select draft molecular object and show its inspector; no data edits."""
        for x1, y1, x2, y2, item in self.hits:
            if x1 <= event.x <= x2 and y1 <= self.canvas.canvasy(event.y) <= y2:
                self.selected = item
                self.redraw()
                self.show_species(item)
                break

    def show_species(self, item):
        """Build selected material inspector with explicit apply/sketch/basis controls.

        item is a mutable draft species or None. Invalid numeric edits show status
        and never reach the live template. Returns None, mutates draft only on Apply.
        """
        for child in self.editor.winfo_children():
            child.destroy()
        label(self.editor, "Material inspector", size=13, bold=True).pack(
            anchor="w", pady=(0, 14)
        )
        if item is None:
            label(self.editor, "Select a molecule to edit it.", color=MUTED).pack(
                anchor="w"
            )
            return
        key = item["species_id"]
        variables = {}
        for name, title in (
            ("name", "Material name"),
            ("formula", "Molecular formula"),
            ("molar_mass_g_mol", "Molar mass (g/mol)"),
            ("phase", "Phase"),
        ):
            label(self.editor, title, size=9, color=MUTED).pack(anchor="w", pady=(6, 2))
            var = tk.StringVar(self, str(item.get(name, "")))
            ttk.Entry(self.editor, textvariable=var).pack(fill="x")
            variables[name] = var
        coefficient = tk.StringVar(
            self,
            str(self.payload["steps"][self.step_index]["stoichiometry"].get(key, 0)),
        )
        label(
            self.editor,
            "Step coefficient (− consumes, + produces)",
            size=9,
            color=MUTED,
        ).pack(anchor="w", pady=(12, 2))
        ttk.Entry(self.editor, textvariable=coefficient).pack(fill="x")
        target = tk.BooleanVar(
            self, self.payload["yield_basis"].get("target_reactant_species_id") == key
        )
        product = tk.BooleanVar(
            self, self.payload["yield_basis"].get("product_species_id") == key
        )
        gas = tk.BooleanVar(self, self.payload.get("gas_species_id") == key)
        for title, var in (
            ("Completion basis", target),
            ("Main product", product),
            ("Measured gas", gas),
        ):
            ttk.Checkbutton(self.editor, text=title, variable=var).pack(
                anchor="w", pady=3
            )

        def apply():
            """Validate fields and update draft/basis; errors remain visible."""
            try:
                mw = finite_number(
                    variables["molar_mass_g_mol"].get(), "Molar mass", positive=True
                )
                n = finite_number(coefficient.get(), "Coefficient")
                if not variables["name"].get().strip():
                    raise ValueError("Give this material a name.")
                item.update(
                    {name: var.get().strip() for name, var in variables.items()}
                )
                item["molar_mass_g_mol"] = mw
                stoich = self.payload["steps"][self.step_index]["stoichiometry"]
                stoich.pop(key, None)
                if n:
                    stoich[key] = n
                if target.get():
                    self.payload["yield_basis"]["target_reactant_species_id"] = key
                if product.get():
                    self.payload["yield_basis"]["product_species_id"] = key
                if gas.get():
                    self.payload["gas_species_id"] = key
                self.status.set(
                    "Material updated in draft. "
                    "Save definition when the scheme is ready."
                )
                self.redraw()
            except ValueError as exc:
                self.status.set(str(exc))

        def sketch():
            """Edit draft atom/bond drawing; molecular formula stays explicit."""

            def save(graph):
                """Replace draft graph and repaint; live definition stays intact."""
                self.graphs[key] = graph
                self.redraw()

            StructureEditor(self, self.graphs.get(key) or starter_graph(key), save)

        action(self.editor, "Apply material", apply, primary=True).pack(
            fill="x", pady=(12, 4)
        )
        action(self.editor, "Draw atom / bond structure…", sketch).pack(
            fill="x", pady=4
        )
        action(self.editor, "Remove material", lambda: self.remove_species(item)).pack(
            fill="x", pady=4
        )

    def remove_species(self, item):
        """Remove draft material/coefficients; Save checks missing basis IDs."""
        self.payload["species"].remove(item)
        for step in self.payload["steps"]:
            step["stoichiometry"].pop(item["species_id"], None)
        self.selected = None
        self.show_species(None)
        self.redraw()

    def save(self):
        """Validate complete scheme and persist a new editable template plus drawings.

        No inputs/return. Original definitions are preserved. Requires gas consumed,
        positive product coefficient and consumed completion basis, with at least
        one reactant/product per step. Invalid definitions remain open with errors.
        """
        try:
            if not self.name.get().strip():
                raise ValueError("Enter a reaction name.")
            species = self.payload["species"]
            by_id = {s["species_id"]: s for s in species}
            for item in species:
                finite_number(
                    item.get("molar_mass_g_mol"),
                    item["name"] + " molar mass",
                    positive=True,
                )
            steps = self.payload["steps"]
            for step in steps:
                values = step["stoichiometry"].values()
                if not any(n < 0 for n in values) or not any(n > 0 for n in values):
                    raise ValueError(
                        f"{step['name']}: add consumed and produced materials."
                    )
            consumed = {
                key
                for step in steps
                for key, n in step["stoichiometry"].items()
                if n < 0
            }
            produced = {
                key
                for step in steps
                for key, n in step["stoichiometry"].items()
                if n > 0
            }
            gas = self.payload.get("gas_species_id")
            basis = self.payload["yield_basis"]
            if gas not in consumed:
                raise ValueError("Select a consumed material as the measured gas.")
            if basis.get("product_species_id") not in produced:
                raise ValueError("Select a produced material as the main product.")
            if basis.get("target_reactant_species_id") not in consumed - {gas}:
                raise ValueError("Choose a non-gas reactant as the completion basis.")
            fields = [
                field
                for field in self.payload.get("input_fields") or []
                if not field.get("target_species_id")
                or field["target_species_id"] in by_id
            ]
            covered = {
                row.get("target_species_id")
                for row in fields
                if row.get("quantity") != "actual_mass_g"
            }
            for key in by_id:
                if (
                    key != gas
                    and key not in covered
                    and (key in consumed or by_id[key].get("role") == "catalyst")
                ):
                    fields.append(
                        {
                            "field_id": f"{key}_mass_g",
                            "label": by_id[key]["name"] + " charge",
                            "units": "g",
                            "required": key in consumed - produced,
                            "target_species_id": key,
                            "quantity": "mass_g",
                            "group": "charge",
                        }
                    )
            measured_field = next(
                (
                    field
                    for field in fields
                    if field["field_id"] == basis.get("actual_mass_field_id")
                ),
                None,
            )
            if measured_field is not None:
                measured_field["target_species_id"] = basis["product_species_id"]
            else:
                basis["actual_mass_field_id"] = "actual_product_mass_g"
                fields.append(
                    {
                        "field_id": "actual_product_mass_g",
                        "label": "Isolated product mass",
                        "units": "g",
                        "quantity": "actual_mass_g",
                        "group": "results",
                        "target_species_id": basis["product_species_id"],
                    }
                )
            self.payload.update(
                {
                    "template_id": self.hub.app._reaction_dashboard_unique_template_id(
                        self.name.get()
                    ),
                    "name": self.name.get().strip(),
                    "readonly": False,
                    "input_fields": fields,
                    "equation_display": [],
                    "version": self.payload.get("version", "1.0"),
                }
            )
            template = self.hub.api["_reaction_template_from_dict"](self.payload)
            if template is None:
                raise ValueError(
                    "Definition is invalid. "
                    "Check names, molar masses and step participants."
                )
        except (ValueError, KeyError, TypeError) as exc:
            self.status.set(str(exc))
            return
        app = self.hub.app
        app._reaction_templates[template.template_id] = template
        app._reaction_template_var.set(template.template_id)
        app._persist_reaction_custom_templates()
        app._on_reaction_template_selected()
        self.hub.graphs[template.template_id] = self.graphs
        self.hub.persist()
        self.hub.refresh_templates()
        self.hub.draw_scheme()
        self.hub.show_charge()
        self.destroy()
