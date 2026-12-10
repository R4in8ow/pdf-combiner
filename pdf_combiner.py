#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF Combiner — Desktop window app (NOT a Telegram bot).
Add PDFs, reorder them, merge into one PDF (with bookmarks).

Run:  python pdf_combiner.py
Needs: PyMuPDF  (pip install -r requirements.txt)
Build exe (on Windows):  build_exe.bat   (needs PyInstaller)

Design system (Linear / Stripe / Vercel):
- Warm off-white canvas, white cards, 1px zinc borders (no heavy shadows).
- One restrained accent: near-black primary CTA.
- Clean geometric sans for UI, monospace for numbers/metrics.
- 8px spatial grid, consistent radii, subtle hover/focus/active states.
- No emoji icons — text labels only.
"""
import os
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

try:
    import pymupdf as fitz  # PyMuPDF >= 1.24 (modern name; `fitz` is deprecated)
except ImportError:
    try:
        import fitz  # older PyMuPDF
    except ImportError:
        fitz = None


def ensure_fitz():
    """Make sure PyMuPDF is importable; auto-install it if it is missing.

    Returns True when `fitz` is usable afterwards, False otherwise.
    Tries a plain `pip install` first, then retries with
    `--break-system-packages` (needed on Debian/Ubuntu, PEP 668).
    """
    global fitz
    if fitz is not None:
        return True
    import subprocess
    import importlib
    attempts = [
        [sys.executable, "-m", "pip", "install", "PyMuPDF"],
        [sys.executable, "-m", "pip", "install",
         "--break-system-packages", "PyMuPDF"],
    ]
    for cmd in attempts:
        try:
            subprocess.check_call(cmd, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
            try:
                fitz = importlib.import_module("pymupdf")
            except ImportError:
                fitz = importlib.import_module("fitz")
            if fitz is not None:
                return True
        except Exception:
            continue
    return False


APP_TITLE = "PDF Combiner"

# ---------- Design tokens ----------
BG = "#FAFAFA"            # warm off-white canvas
SURFACE = "#FFFFFF"        # card surface
BORDER = "#E4E4E7"         # zinc-200 — 1px separators
BORDER_STRONG = "#D4D4D8"  # zinc-300 — inputs on focus
TEXT = "#09090B"           # zinc-950 — primary text
MUTED = "#71717A"          # zinc-500 — secondary labels
FAINT = "#A1A1AA"          # zinc-400 — placeholders / credit
ACCENT = "#18181B"         # zinc-900 — primary CTA
ACCENT_HOVER = "#27272A"   # zinc-800 — CTA hover
ACCENT_ACTIVE = "#09090B"  # CTA pressed
HOVER_BG = "#F4F4F5"       # zinc-100 — row / button hover
SELECTED_BG = "#F4F4F5"    # zinc-100 — selected row

PAD = 8                    # 8px spatial grid unit


def _bundled_font_path():
    """Path to the Pyidaungsu font bundled with the app (PyInstaller)."""
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(os.path.join(sys._MEIPASS,
                                       "Pyidaungsu-Regular.ttf"))
    candidates.append(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "Pyidaungsu-Regular.ttf"))
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def _load_bundled_font():
    """Register the bundled Pyidaungsu font for this process (Windows).

    Uses AddFontResourceEx with FR_PRIVATE so no system install is
    needed — the exe stays portable. No-op on non-Windows / if the
    font file is absent (falls back to installed Myanmar fonts).
    """
    if not sys.platform.startswith("win"):
        return
    path = _bundled_font_path()
    if not path:
        return
    try:
        import ctypes
        FR_PRIVATE = 0x10
        added = ctypes.windll.gdi32.AddFontResourceExW(path, FR_PRIVATE, 0)
        if added:
            # WM_FONTCHANGE broadcast so new font lookups see it.
            ctypes.windll.user32.SendMessageW(0xFFFF, 0x001D, 0, 0)
    except Exception:
        pass


def _first_available(candidates):
    """Return the first font family available on this system, else None."""
    try:
        families = {f.lower() for f in tkfont.families()}
    except Exception:
        return None
    for name in candidates:
        if name.lower() in families:
            return name
    return None


class PDFCombiner(tk.Tk):
    def __init__(self):
        # Portable exe: register the bundled Pyidaungsu font for this
        # process first, so it is available even on a PC that does not
        # have it installed.
        _load_bundled_font()
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("680x760")
        self.minsize(600, 560)
        self.configure(bg=BG)

        # Typography: clean geometric sans for UI; monospace for numbers.
        # Burmese MUST render in Pyidaungsu (Rainbow's call) — it is the
        # first choice everywhere. Windows fallback is Myanmar Text;
        # Linux preview falls back to Noto Sans Myanmar.
        self.ui_font_name = _first_available(
            ["Pyidaungsu", "Myanmar Text", "Segoe UI", "Noto Sans Myanmar",
             "Inter", "Helvetica Neue", "Arial",
             "DejaVu Sans"]) or "TkDefaultFont"
        self.mono_font_name = _first_available(
            ["JetBrains Mono", "Consolas", "DejaVu Sans Mono",
             "Courier New"]) or "TkFixedFont"
        self.font_ui = (self.ui_font_name, 10)
        self.font_ui_small = (self.ui_font_name, 9)
        self.font_ui_tiny = (self.ui_font_name, 8)
        self.font_title = (self.ui_font_name, 16, "bold")
        self.font_mono = (self.mono_font_name, 10)
        self.font_mono_small = (self.mono_font_name, 9)

        self.files = []  # list of (path, pages)
        self._setup_styles()
        self._build_ui()

    # ---------- Styles ----------
    def _setup_styles(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE)
        style.configure("TLabel", background=BG, foreground=TEXT,
                        font=self.font_ui)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED,
                        font=self.font_ui)
        style.configure("MutedSmall.TLabel", background=BG, foreground=MUTED,
                        font=self.font_ui_small)
        style.configure("CardMuted.TLabel", background=SURFACE,
                        foreground=MUTED, font=self.font_ui_small)
        style.configure("Title.TLabel", background=BG, foreground=TEXT,
                        font=self.font_title)
        style.configure("Mono.TLabel", background=BG, foreground=TEXT,
                        font=self.font_mono)
        style.configure("MonoMuted.TLabel", background=BG, foreground=MUTED,
                        font=self.font_mono_small)
        style.configure("Credit.TLabel", background=BG, foreground=FAINT,
                        font=self.font_ui_tiny)

        # Outline buttons — white, 1px zinc border, subtle hover/active.
        style.configure("Toolbar.TButton",
                        background=SURFACE, foreground=TEXT,
                        borderwidth=1, relief="solid",
                        bordercolor=BORDER, focusthickness=1,
                        focuscolor=ACCENT, padding=(12, 6),
                        font=self.font_ui)
        style.map("Toolbar.TButton",
                  background=[("active", HOVER_BG), ("hover", HOVER_BG)],
                  bordercolor=[("focus", ACCENT), ("hover", BORDER_STRONG)])

        # Primary CTA — near-black, white text.
        style.configure("Primary.TButton",
                        background=ACCENT, foreground="#FFFFFF",
                        borderwidth=0, relief="flat",
                        focusthickness=1, focuscolor=ACCENT,
                        padding=(12, 11), font=(self.ui_font_name, 11, "bold"))
        style.map("Primary.TButton",
                  background=[("active", ACCENT_ACTIVE),
                              ("hover", ACCENT_HOVER)],
                  foreground=[("disabled", "#A1A1AA")])

        # Inputs — white, 1px zinc border, accent focus ring.
        style.configure("TEntry",
                        fieldbackground=SURFACE, foreground=TEXT,
                        borderwidth=1, relief="solid",
                        bordercolor=BORDER, padding=(8, 6),
                        font=self.font_ui)
        style.map("TEntry",
                  bordercolor=[("focus", ACCENT)])

        style.configure("TCheckbutton", background=BG, foreground=TEXT,
                        font=self.font_ui, focusthickness=1,
                        focuscolor=ACCENT)

        # File table — white, flat headings, subtle selected row.
        style.configure("Treeview",
                        background=SURFACE, fieldbackground=SURFACE,
                        foreground=TEXT, font=self.font_ui,
                        rowheight=32, borderwidth=0, relief="flat")
        style.configure("Treeview.Heading",
                        background=BG, foreground=MUTED,
                        font=(self.ui_font_name, 9, "bold"),
                        borderwidth=0, relief="flat", padding=(8, 6))
        style.map("Treeview",
                  background=[("selected", SELECTED_BG)],
                  foreground=[("selected", TEXT)])

    # ---------- UI ----------
    def _build_ui(self):
        root = ttk.Frame(self, padding=20)
        root.pack(fill=tk.BOTH, expand=True)

        # ---- Header ----
        header = ttk.Frame(root)
        header.pack(fill=tk.X)
        ttk.Label(header, text="PDF COMBINER", style="MutedSmall.TLabel",
                  font=(self.ui_font_name, 9, "bold")).pack(side=tk.LEFT)
        ttk.Label(header, text="v1.1", style="MonoMuted.TLabel").pack(side=tk.RIGHT)
        ttk.Label(root, text="PDF ဖိုင်တွေ ပေါင်းမယ်",
                  style="Title.TLabel").pack(anchor=tk.W, pady=(8, 0))
        ttk.Label(root,
                  text="ဖိုင်တွေထည့်ပါ — အစဉ်အတိုင်း ပေါင်းပေးမယ်။ "
                       "အစဉ်ပြောင်းချင်ရင် Up / Down သုံးပါ။",
                  style="Muted.TLabel").pack(anchor=tk.W, pady=(4, 0))

        # ---- Toolbar ----
        toolbar = ttk.Frame(root)
        toolbar.pack(fill=tk.X, pady=(16, 8))
        ttk.Button(toolbar, text="Add PDFs", style="Toolbar.TButton",
                   command=self.add_files).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="Remove", style="Toolbar.TButton",
                   command=self.remove_selected).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(toolbar, text="Move Up", style="Toolbar.TButton",
                   command=lambda: self.move(-1)).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(toolbar, text="Move Down", style="Toolbar.TButton",
                   command=lambda: self.move(1)).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(toolbar, text="Clear", style="Toolbar.TButton",
                   command=self.clear_all).pack(side=tk.LEFT, padx=(8, 0))

        # ---- File table card (white, 1px zinc border) ----
        card = tk.Frame(root, bg=SURFACE, highlightbackground=BORDER,
                        highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(card, columns=("num", "file", "pages"),
                                 show="headings", selectmode="extended",
                                 height=6)
        self.tree.heading("num", text="#", anchor=tk.W)
        self.tree.heading("file", text="ဖိုင်နာမည်", anchor=tk.W)
        self.tree.heading("pages", text="စာမျက်နှာ", anchor=tk.E)
        self.tree.column("num", width=40, minwidth=40, stretch=False, anchor=tk.W)
        self.tree.column("file", width=420, minwidth=200, stretch=True, anchor=tk.W)
        self.tree.column("pages", width=90, minwidth=70, stretch=False, anchor=tk.E)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(card, orient=tk.VERTICAL,
                               command=self.tree.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scroll.set)

        # Empty state (shown when no files).
        self.empty = ttk.Frame(card, style="Card.TFrame")
        ttk.Label(self.empty, text="No PDFs yet",
                  style="CardMuted.TLabel",
                  font=(self.ui_font_name, 11, "bold")).pack(pady=(0, 4))
        ttk.Label(self.empty,
                  text="Add PDFs ကို နှိပ်ပြီး ဖိုင်တွေ ထည့်ပေးပါ။",
                  style="CardMuted.TLabel").pack()

        # ---- Summary strip (muted label + monospace metrics) ----
        summary = ttk.Frame(root)
        summary.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(summary, text="စုစုပေါင်း",
                  style="Muted.TLabel").pack(side=tk.LEFT)
        self.summary_files = ttk.Label(summary, text="0 files",
                                       style="Mono.TLabel")
        self.summary_files.pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(summary, text="·", style="Muted.TLabel").pack(side=tk.LEFT,
                                                                padx=(8, 0))
        self.summary_pages = ttk.Label(summary, text="0 pages",
                                       style="Mono.TLabel")
        self.summary_pages.pack(side=tk.LEFT)

        # ---- Output row ----
        out = ttk.Frame(root)
        out.pack(fill=tk.X, pady=(16, 0))
        ttk.Label(out, text="သိမ်းမယ့်နေရာ",
                  style="Muted.TLabel").pack(side=tk.LEFT)
        self.out_var = tk.StringVar(value="merged.pdf")
        ttk.Entry(out, textvariable=self.out_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))
        ttk.Button(out, text="Browse", style="Toolbar.TButton",
                   command=self.pick_output).pack(side=tk.LEFT)

        # ---- Options ----
        self.bookmark_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(root, text="Bookmark ထည့်မယ် (ဖိုင်နာမည်နဲ့)",
                        variable=self.bookmark_var).pack(anchor=tk.W,
                                                         pady=(12, 0))

        # ---- Primary CTA ----
        self.merge_btn = ttk.Button(root, text="PDF ပေါင်းမယ် — Merge",
                                    style="Primary.TButton",
                                    command=self.merge)
        self.merge_btn.pack(fill=tk.X, pady=(16, 0))

        # ---- Footer: status + credit ----
        footer = ttk.Frame(root)
        footer.pack(fill=tk.X, pady=(12, 0))
        self.status = ttk.Label(footer, text="အဆင်သင့်ဖြစ်ပြီ။",
                                style="MutedSmall.TLabel")
        self.status.pack(side=tk.LEFT)
        ttk.Label(footer, text="Developed by R4in8ow",
                  style="Credit.TLabel").pack(side=tk.RIGHT)

        self.refresh_list()

    # ---------- helpers ----------
    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        total_pages = 0
        for i, (path, pages) in enumerate(self.files, 1):
            name = os.path.basename(path)
            self.tree.insert("", tk.END, values=(i, name, pages))
            total_pages += pages
        self.summary_files.config(text=f"{len(self.files)} files")
        self.summary_pages.config(text=f"{total_pages} pages")
        # Empty state: show placeholder only when the list is empty.
        if self.files:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        # Default output name in the first file's folder.
        if self.files and (not self.out_var.get()
                           or self.out_var.get() == "merged.pdf"):
            first_dir = os.path.dirname(self.files[0][0])
            self.out_var.set(os.path.join(first_dir, "merged.pdf"))

    def set_status(self, msg):
        self.status.config(text=msg)
        self.update_idletasks()

    # ---------- actions ----------
    def add_files(self):
        if fitz is None:
            messagebox.showerror(
                "PyMuPDF မရှိပါ",
                "PDF ဖတ်ဖို့ PyMuPDF လိုပါတယ်။\n\n"
                "Command Prompt မှာ ဒါကို run ပါ:\n"
                "pip install PyMuPDF")
            return
        paths = filedialog.askopenfilenames(
            title="PDF ဖိုင်တွေ ရွေးပါ",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")])
        if not paths:
            return
        added, failed = 0, []
        for p in paths:
            if any(os.path.abspath(p) == os.path.abspath(f[0])
                   for f in self.files):
                continue  # skip duplicates
            try:
                with fitz.open(p) as doc:
                    pages = len(doc)
            except Exception as exc:
                failed.append(f"{os.path.basename(p)}: {exc}")
                continue
            self.files.append((p, pages))
            added += 1
        self.refresh_list()
        if failed:
            messagebox.showwarning("ဖိုင်တချို့ ဖွင့်မရပါ",
                                   "\n".join(failed))
        self.set_status(f"PDF {added} ခု ထည့်ပြီးပါပြီ။"
                        if added else "ဖိုင်အသစ် မထည့်ရသေးပါ။")

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        idxs = sorted((self.tree.index(i) for i in sel), reverse=True)
        for i in idxs:
            del self.files[i]
        self.refresh_list()
        self.set_status("ရွေးထားတဲ့ ဖိုင် ဖျက်ပြီးပါပြီ။")

    def move(self, step):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        new = idx + step
        if new < 0 or new >= len(self.files):
            return
        self.files[idx], self.files[new] = self.files[new], self.files[idx]
        self.refresh_list()
        children = self.tree.get_children()
        self.tree.selection_set(children[new])
        self.tree.see(children[new])
        self.set_status("အစဉ် ပြောင်းပြီးပါပြီ။")

    def clear_all(self):
        if not self.files:
            return
        if messagebox.askyesno("Clear", "ဖိုင်အကုန် ဖျက်မှာလား?"):
            self.files.clear()
            self.refresh_list()
            self.set_status("ဖိုင်အကုန် ဖျက်ပြီးပါပြီ။")

    def pick_output(self):
        path = filedialog.asksaveasfilename(
            title="ပေါင်းထားတဲ့ PDF ကို သိမ်းမယ့်နေရာ",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")])
        if path:
            self.out_var.set(path)

    def merge(self):
        if fitz is None:
            messagebox.showerror("PyMuPDF မရှိပါ",
                                 "pip install -r requirements.txt ကို အရင် run ပါ။")
            return
        if not self.files:
            messagebox.showwarning("ဖိုင်မရှိပါ", "PDF အရင် ထည့်ပေးပါ။")
            return
        out_path = self.out_var.get().strip()
        if not out_path:
            messagebox.showwarning("နေရာမရှိပါ",
                                   "သိမ်းမယ့်နေရာ ရွေးပေးပါ။")
            return
        if os.path.abspath(out_path) in {os.path.abspath(p)
                                         for p, _ in self.files}:
            messagebox.showerror("မရပါ", "Output ဖိုင်က input ဖိုင်နဲ့ တူလို့မရပါ။")
            return
        self.merge_btn.config(state=tk.DISABLED)
        self.set_status("PDF ပေါင်းနေပါပြီ…")
        try:
            out = fitz.open()
            toc = []  # [level, title, page] — 1-based pages
            page_offset = 0
            total = 0
            for path, _ in self.files:
                with fitz.open(path) as src:
                    n = len(src)
                    if self.bookmark_var.get():
                        title = os.path.splitext(os.path.basename(path))[0]
                        toc.append([1, title, page_offset + 1])
                        try:
                            src_toc = src.get_toc()
                        except Exception:
                            src_toc = []
                        for level, t, p in src_toc:
                            toc.append([level + 1, t, page_offset + p])
                    out.insert_pdf(src)
                    total += n
                    page_offset += n
            if toc:
                out.set_toc(toc)
            out.save(out_path, garbage=4, deflate=True)
            out.close()
            size_mb = os.path.getsize(out_path) / 1_000_000
            self.set_status(f"ပေါင်းပြီးပါပြီ — {len(self.files)} ဖိုင်, "
                            f"{total} စာမျက်နှာ, {size_mb:.1f} MB")
            if messagebox.askyesno("ပေါင်းပြီးပါပြီ",
                                   f"{total} စာမျက်နှာ, {size_mb:.1f} MB\n"
                                   f"{out_path}\n\n"
                                   "ဖိုင်ရှိတဲ့ folder ကို ဖွင့်မှာလား?"):
                self.open_folder(out_path)
        except Exception as exc:
            messagebox.showerror("ပေါင်းမရပါ", str(exc))
            self.set_status("ပေါင်းတာ မအောင်မြင်ပါ။")
        finally:
            self.merge_btn.config(state=tk.NORMAL)

    def open_folder(self, path):
        folder = os.path.dirname(os.path.abspath(path))
        if sys.platform.startswith("win"):
            os.startfile(folder)
        elif sys.platform == "darwin":
            os.system(f'open "{folder}"')
        else:
            os.system(f'xdg-open "{folder}"')


if __name__ == "__main__":
    if not ensure_fitz():
        _root = tk.Tk()
        _root.withdraw()
        messagebox.showerror(
            "PyMuPDF မရှိပါ",
            "PDF ဖတ်ဖို့ PyMuPDF လိုပါတယ်။\n\n"
            "Command Prompt မှာ ဒါကို run ပါ:\n"
            "pip install PyMuPDF\n\n"
            "ပြီးရင် app ကို ပြန် run ပါ။")
        _root.destroy()
        sys.exit(1)
    app = PDFCombiner()
    app.mainloop()
