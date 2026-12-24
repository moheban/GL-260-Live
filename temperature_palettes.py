"""Custom temperature palettes and a lightweight editor for the existing Tk UI."""

import re
import tkinter as tk
from functools import lru_cache
from tkinter import colorchooser, messagebox, ttk

import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap, to_hex

LIBRARY_KEY = "custom_temperature_schemes"
_REGISTERED = {}


@lru_cache(maxsize=128)
def _gradient(colors):
    """Return a cached colormap for a tuple of validated hex colors; no side effects."""
    return LinearSegmentedColormap.from_list("custom_temperature", colors, N=256)


def palette_library(settings):
    """Read valid named palettes from a settings mapping without mutating it.

    Return a name-to-color-tuple dictionary. Ignore malformed persisted entries
    so one damaged palette cannot prevent application startup.
    """
    raw = settings.get(LIBRARY_KEY, {})
    if not isinstance(raw, dict):
        return {}
    return {
        name: tuple(colors)
        for name, colors in raw.items()
        if isinstance(name, str)
        and name.startswith("Custom: ")
        and 8 <= len(name) <= 56
        and isinstance(colors, (list, tuple))
        and 2 <= len(colors) <= 8
        and all(
            isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors
        )
    }


def register_palettes(settings):
    """Register valid settings palettes with Matplotlib for all existing renderers.

    Accept a settings mapping; return valid palette names. Cache color compilation
    and replace only changed custom maps. Malformed library entries are ignored.
    """
    library = palette_library(settings)
    for name, colors in library.items():
        # Avoid registry copies and recompilation on repeated settings normalization.
        if _REGISTERED.get(name) == colors and name in mpl.colormaps:
            continue
        cmap = _gradient(colors)
        if name in mpl.colormaps:
            mpl.colormaps.unregister(name)
        mpl.colormaps.register(cmap, name=name)
        _REGISTERED[name] = colors
    return tuple(library)


def create_palette_selector(parent, variable, settings, builtins):
    """Build a shared palette selector and editor button; return its frame.

    Inputs are a Tk parent, shared StringVar, mutable application settings, and
    built-in names. Editor saves mutate settings and selection; disk persistence
    remains owned by the application's existing Save Settings action.
    """
    frame = ttk.Frame(parent)
    combo = ttk.Combobox(frame, textvariable=variable, state="readonly", width=19)

    def refresh():
        """Refresh dropdown choices on opening; register newly saved custom maps."""
        combo.configure(values=tuple(builtins) + register_palettes(settings))

    refresh()
    combo.configure(postcommand=refresh)
    combo.pack(side="left")
    ttk.Button(
        frame,
        text="Customize…",
        command=lambda: open_palette_editor(frame, variable, settings, refresh),
    ).pack(side="left", padx=(6, 0))
    return frame


def open_palette_editor(parent, variable, settings, on_save):
    """Open a modal palette draft with live preview, leaving settings intact on cancel.

    Accept a Tk parent, selection StringVar, mutable settings and refresh callback.
    Save validates the name and 2–8 hex colors, confirms replacement, registers
    the palette and selects it. Picker cancellation has no effect. Return None.
    """
    window = tk.Toplevel(parent)
    window.title("Custom temperature color scheme")
    window.transient(parent.winfo_toplevel())
    window.resizable(False, False)
    body = ttk.Frame(window, padding=20)
    body.pack(fill="both", expand=True)
    ttk.Label(
        body, text="Design a temperature gradient", font=("Segoe UI", 13, "bold")
    ).pack(anchor="w")
    ttk.Label(
        body, text="Colors flow from low to high temperature. Choose 2–8 stops."
    ).pack(anchor="w", pady=(4, 16))
    library = palette_library(settings)
    selected = variable.get()
    name = tk.StringVar(
        value=selected.removeprefix("Custom: ") if selected in library else "My scheme"
    )
    ttk.Label(body, text="Scheme name").pack(anchor="w")
    ttk.Entry(body, textvariable=name, width=48).pack(fill="x", pady=(4, 12))
    colors = list(library.get(selected, ("#2166ac", "#ffffbf", "#b2182b")))
    preview = tk.Canvas(body, width=440, height=40, highlightthickness=0)
    preview.pack(fill="x")
    labels = ttk.Frame(body)
    labels.pack(fill="x", pady=(3, 12))
    ttk.Label(labels, text="Low temperature").pack(side="left")
    ttk.Label(labels, text="High temperature").pack(side="right")
    stops = ttk.Frame(body)
    stops.pack(fill="x")

    def redraw():
        """Repaint only the small gradient and color controls after draft edits."""
        preview.delete("all")
        cmap = _gradient(tuple(colors))
        for x in range(220):
            preview.create_rectangle(
                x * 2, 0, x * 2 + 2, 40, fill=to_hex(cmap(x / 219)), outline=""
            )
        for child in stops.winfo_children():
            child.destroy()
        for index, color in enumerate(colors):
            tk.Button(
                stops,
                text=str(index + 1),
                bg=color,
                fg="black" if sum(mpl.colors.to_rgb(color)) > 1.5 else "white",
                width=4,
                command=lambda i=index: choose(i),
            ).pack(side="left", padx=3)
        add.configure(state="normal" if len(colors) < 8 else "disabled")
        remove.configure(state="normal" if len(colors) > 2 else "disabled")

    def choose(index):
        """Pick one draft stop by integer index; cancellation leaves it unchanged."""
        color = colorchooser.askcolor(color=colors[index], parent=window)[1]
        if color:
            colors[index] = color
            redraw()

    def change(action):
        """Add/remove the final stop or reverse the draft; redraw without plotting."""
        if action == "add" and len(colors) < 8:
            colors.append(colors[-1])
        elif action == "remove" and len(colors) > 2:
            colors.pop()
        elif action == "reverse":
            colors.reverse()
        redraw()

    tools = ttk.Frame(body)
    tools.pack(fill="x", pady=12)
    add = ttk.Button(tools, text="Add color", command=lambda: change("add"))
    add.pack(side="left")
    remove = ttk.Button(tools, text="Remove last", command=lambda: change("remove"))
    remove.pack(side="left", padx=6)
    ttk.Button(tools, text="Reverse", command=lambda: change("reverse")).pack(
        side="left"
    )
    ttk.Label(
        body, text="Save Settings in the main window to keep schemes for next time."
    ).pack(anchor="w", pady=(0, 12))

    def save():
        """Validate and save the draft in memory, confirm replacement, then close."""
        title = name.get().strip()
        if not title or len(title) > 48 or any(ord(c) < 32 for c in title):
            messagebox.showerror(
                "Scheme name",
                "Enter a name of 1–48 characters without control characters.",
                parent=window,
            )
            return
        key = "Custom: " + title
        current = palette_library(settings)
        if key in current and not messagebox.askyesno(
            "Replace scheme?", f"Replace “{title}”?", parent=window
        ):
            return
        current[key] = tuple(colors)
        settings[LIBRARY_KEY] = {k: list(v) for k, v in current.items()}
        register_palettes(settings)
        variable.set(key)
        on_save()
        window.destroy()

    actions = ttk.Frame(body)
    actions.pack(fill="x")
    ttk.Button(actions, text="Save and select", command=save).pack(side="right")
    ttk.Button(actions, text="Cancel", command=window.destroy).pack(
        side="right", padx=8
    )
    window.bind("<Escape>", lambda event: window.destroy())
    redraw()
    window.grab_set()
