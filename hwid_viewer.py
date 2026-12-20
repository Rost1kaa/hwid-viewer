"""Hardware ID Viewer - read-only look at the identifiers this PC exposes.

Everything shown is read from Windows WMI/CIM (via PowerShell) and is never
modified. The "fingerprint" at the bottom is just a SHA-256 hash of the main
hardware IDs, shown to illustrate how a device fingerprint is built.
"""

import hashlib
import json
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

APP_TITLE = "Hardware ID Viewer"

# --------------------------------------------------------------------------
# Data collection
# --------------------------------------------------------------------------

PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Q($class, [string[]]$props, $filter) {
    try {
        if ($filter) { $items = @(Get-CimInstance -ClassName $class -Filter $filter -ErrorAction Stop) }
        else         { $items = @(Get-CimInstance -ClassName $class -ErrorAction Stop) }
    } catch { return ,@() }
    $res = @()
    foreach ($it in $items) {
        $h = [ordered]@{}
        foreach ($p in $props) {
            $v = $it.$p
            if ($null -eq $v)            { $v = '' }
            elseif ($v -is [datetime])   { $v = $v.ToString('yyyy-MM-dd') }
            elseif ($v -is [array])      { $v = ($v -join ', ') }
            else                         { $v = [string]$v }
            $h[$p] = $v
        }
        $res += ,$h
    }
    return ,$res
}

$out = [ordered]@{}
$out.os        = Q 'Win32_OperatingSystem' @('Caption','Version','BuildNumber','OSArchitecture','SerialNumber')
$out.computer  = Q 'Win32_ComputerSystem'  @('Name','Domain','Manufacturer','Model','SystemType','TotalPhysicalMemory')
$out.cpu       = Q 'Win32_Processor'       @('Name','Manufacturer','ProcessorId','NumberOfCores','NumberOfLogicalProcessors','MaxClockSpeed')
$out.baseboard = Q 'Win32_BaseBoard'       @('Manufacturer','Product','Version','SerialNumber')
$out.bios      = Q 'Win32_BIOS'            @('Manufacturer','SMBIOSBIOSVersion','ReleaseDate','SerialNumber')
$out.product   = Q 'Win32_ComputerSystemProduct' @('Vendor','Name','Version','IdentifyingNumber','UUID')
$out.memory    = Q 'Win32_PhysicalMemory'  @('BankLabel','DeviceLocator','Manufacturer','PartNumber','SerialNumber','Capacity','Speed')
$out.disk      = Q 'Win32_DiskDrive'       @('Model','SerialNumber','Size','InterfaceType','MediaType','PNPDeviceID')
$out.net       = Q 'Win32_NetworkAdapterConfiguration' @('Description','MACAddress','DHCPEnabled') 'MACAddress IS NOT NULL'
$out.gpu       = Q 'Win32_VideoController' @('Name','VideoProcessor','DriverVersion')

ConvertTo-Json -InputObject $out -Depth 6 -Compress
"""


def run_powershell(script, timeout=45):
    """Run a PowerShell script and return its stdout as text."""
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive",
         "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, timeout=timeout, creationflags=creationflags,
    )
    return (proc.stdout or b"").decode("utf-8", errors="replace").lstrip("\ufeff")


def collect():
    """Return the raw hardware snapshot as a dict of lists."""
    raw = run_powershell(PS_SCRIPT).strip()
    if not raw:
        raise RuntimeError("PowerShell returned no data. WMI/CIM may be unavailable on this system.")
    data = json.loads(raw)
    for key, value in list(data.items()):
        if value is None:
            data[key] = []
        elif isinstance(value, dict):
            data[key] = [value]
    return data


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------

def s(value):
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    return str(value).strip()


def first(data, key, field):
    rows = data.get(key) or []
    return s(rows[0].get(field)) if rows else ""


def fmt_bytes(value, unit="GB"):
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return ""
    size = n / (1024 ** 3) if unit == "GB" else n
    return f"{size:,.1f} {unit}"


def add(rows, label, value, empty="—"):
    value = s(value)
    rows.append((label, value if value else empty))


def build_sections(data):
    """Turn the raw snapshot into [{'title', 'rows': [(label, value)]}]."""
    sections = []

    sec = []
    add(sec, "Computer name", first(data, "computer", "Name"))
    make = " ".join(filter(None, [first(data, "computer", "Manufacturer"), first(data, "computer", "Model")]))
    add(sec, "Manufacturer / Model", make)
    add(sec, "System type", first(data, "computer", "SystemType"))
    add(sec, "Domain / Workgroup", first(data, "computer", "Domain"))
    add(sec, "Installed RAM", fmt_bytes(first(data, "computer", "TotalPhysicalMemory")))
    sections.append({"title": "System", "rows": sec})

    sec = []
    add(sec, "Edition", first(data, "os", "Caption"))
    ver, build = first(data, "os", "Version"), first(data, "os", "BuildNumber")
    add(sec, "Version / Build", f"{ver} (build {build})".strip() if ver or build else "")
    add(sec, "Architecture", first(data, "os", "OSArchitecture"))
    add(sec, "Product ID", first(data, "os", "SerialNumber"))
    sections.append({"title": "Windows", "rows": sec})

    sec = []
    add(sec, "Name", " ".join(first(data, "cpu", "Name").split()))
    add(sec, "Manufacturer", first(data, "cpu", "Manufacturer"))
    add(sec, "Processor ID", first(data, "cpu", "ProcessorId"))
    cores, threads = first(data, "cpu", "NumberOfCores"), first(data, "cpu", "NumberOfLogicalProcessors")
    add(sec, "Cores / Threads", f"{cores} / {threads}" if cores or threads else "")
    mhz = first(data, "cpu", "MaxClockSpeed")
    add(sec, "Max clock", f"{mhz} MHz" if mhz else "")
    sections.append({"title": "Processor", "rows": sec})

    sec = []
    add(sec, "Manufacturer", first(data, "baseboard", "Manufacturer"))
    add(sec, "Product", first(data, "baseboard", "Product"))
    add(sec, "Version", first(data, "baseboard", "Version"))
    add(sec, "Serial number", first(data, "baseboard", "SerialNumber"))
    sections.append({"title": "Motherboard", "rows": sec})

    sec = []
    add(sec, "Manufacturer", first(data, "bios", "Manufacturer"))
    add(sec, "BIOS version", first(data, "bios", "SMBIOSBIOSVersion"))
    add(sec, "Release date", first(data, "bios", "ReleaseDate"))
    add(sec, "Serial number", first(data, "bios", "SerialNumber"))
    sections.append({"title": "BIOS", "rows": sec})

    sec = []
    add(sec, "System UUID", first(data, "product", "UUID"))
    add(sec, "Vendor", first(data, "product", "Vendor"))
    add(sec, "Product name", first(data, "product", "Name"))
    add(sec, "Version", first(data, "product", "Version"))
    add(sec, "Identifying number", first(data, "product", "IdentifyingNumber"))
    sections.append({"title": "System product (SMBIOS)", "rows": sec})

    sec = []
    for i, mod in enumerate(data.get("memory") or [], 1):
        tag = s(mod.get("DeviceLocator")) or s(mod.get("BankLabel")) or f"Module {i}"
        add(sec, f"{tag} · Size", fmt_bytes(mod.get("Capacity")))
        add(sec, f"{tag} · Part number", mod.get("PartNumber"))
        add(sec, f"{tag} · Serial", mod.get("SerialNumber"))
        add(sec, f"{tag} · Manufacturer", mod.get("Manufacturer"))
        speed = s(mod.get("Speed"))
        if speed:
            add(sec, f"{tag} · Speed", f"{speed} MT/s")
    sections.append({"title": "Memory modules", "rows": sec})

    sec = []
    for i, dsk in enumerate(data.get("disk") or [], 0):
        tag = f"Disk {i}"
        add(sec, f"{tag} · Model", dsk.get("Model"))
        add(sec, f"{tag} · Serial number", dsk.get("SerialNumber"))
        add(sec, f"{tag} · Size", fmt_bytes(dsk.get("Size")))
        add(sec, f"{tag} · Interface", dsk.get("InterfaceType"))
        add(sec, f"{tag} · PNP device ID", dsk.get("PNPDeviceID"))
    sections.append({"title": "Physical disks", "rows": sec})

    sec = []
    for i, nic in enumerate(data.get("net") or [], 1):
        desc = s(nic.get("Description")) or f"Adapter {i}"
        add(sec, f"{desc} · MAC address", nic.get("MACAddress"))
        dhcp = s(nic.get("DHCPEnabled"))
        if dhcp:
            add(sec, f"{desc} · DHCP", "Yes" if dhcp.lower() in ("true", "1") else "No")
    sections.append({"title": "Network adapters", "rows": sec})

    sec = []
    for i, g in enumerate(data.get("gpu") or [], 1):
        tag = f"GPU {i}" if len(data.get("gpu") or []) > 1 else "GPU"
        add(sec, f"{tag} · Name", g.get("Name"))
        add(sec, f"{tag} · Video processor", g.get("VideoProcessor"))
        add(sec, f"{tag} · Driver version", g.get("DriverVersion"))
    sections.append({"title": "Graphics", "rows": sec})

    for section in sections:
        if not section["rows"]:
            section["rows"] = [("Status", "No data returned (query failed or not permitted)")]
    return sections


def fingerprint(data):
    """SHA-256 over the main stable hardware identifiers."""
    parts = [
        first(data, "baseboard", "SerialNumber"),
        first(data, "product", "UUID"),
        first(data, "bios", "SerialNumber"),
        first(data, "cpu", "ProcessorId"),
        s((data.get("disk") or [{}])[0].get("SerialNumber")) if data.get("disk") else "",
        s((data.get("net") or [{}])[0].get("MACAddress")) if data.get("net") else "",
    ]
    # Drop placeholder values so a missing field doesn't dominate the hash.
    parts = [p for p in parts if p and p.strip("0 -").lower() not in ("", "none", "unknown", "to be filled by o.e.m.")]
    if not parts:
        return ""
    return hashlib.sha256("|".join(p.upper() for p in parts).encode("utf-8")).hexdigest()


def sections_to_text(sections, fp=""):
    lines = [APP_TITLE, "=" * 60, ""]
    for section in sections:
        lines.append(section["title"].upper())
        width = max((len(label) for label, _ in section["rows"]), default=0)
        for label, value in section["rows"]:
            lines.append(f"  {label.ljust(width)} : {value}")
        lines.append("")
    if fp:
        lines += ["DEVICE FINGERPRINT (SHA-256 of main hardware IDs)", f"  {fp}", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------

BG, PANEL, PANEL_2 = "#0f1115", "#171a21", "#1c2029"
BORDER, TEXT, MUTED, ACCENT = "#2a2f3a", "#e6e9ef", "#8b93a3", "#6aa6ff"
GOOD, BTN, BTN_HOVER = "#4ade80", "#232833", "#2e3545"


class App:
    def __init__(self, root):
        self.root = root
        self.sections = []
        self.fp = ""
        self._status_job = None

        root.title(APP_TITLE)
        root.configure(bg=BG)
        root.geometry("1000x740")
        root.minsize(720, 520)

        self._build_header()
        self._build_scroll_area()
        self._build_status_bar()
        self.refresh()

    # ---- header -----------------------------------------------------------
    def _build_header(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=22, pady=(18, 10))

        left = tk.Frame(bar, bg=BG)
        left.pack(side="left")
        tk.Label(left, text=APP_TITLE, bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 18)).pack(anchor="w")
        tk.Label(left, text="Read-only view of the identifiers this PC exposes to software.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(bar, bg=BG)
        right.pack(side="right")
        self.refresh_btn = self._button(right, "Refresh", self.refresh, primary=True)
        self.refresh_btn.pack(side="left", padx=(0, 8))
        self._button(right, "Copy all", self.copy_all).pack(side="left", padx=(0, 8))
        self._button(right, "Save report…", self.save_report).pack(side="left")

    def _button(self, parent, text, command, primary=False):
        bg = ACCENT if primary else BTN
        fg = "#0b1020" if primary else TEXT
        hover = "#8bbcff" if primary else BTN_HOVER
        btn = tk.Label(parent, text=text, bg=bg, fg=fg, cursor="hand2",
                       font=("Segoe UI Semibold", 10), padx=14, pady=7)
        btn.bind("<Button-1>", lambda _e: command())
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
        return btn

    # ---- scrollable body --------------------------------------------------
    def _build_scroll_area(self):
        wrap = tk.Frame(self.root, bg=BG)
        wrap.pack(fill="both", expand=True, padx=14)

        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview,
                                      width=10, bg=BG, troughcolor=BG, bd=0,
                                      activebackground=MUTED, relief="flat")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.body = tk.Frame(self.canvas, bg=BG)
        self.body_id = self.canvas.create_window((0, 0), window=self.body, anchor="nw")

        self.body.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)

        self._value_labels = []

    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self.body_id, width=event.width)
        wraplength = max(260, event.width - 300)
        for lbl in self._value_labels:
            lbl.configure(wraplength=wraplength)

    def _on_mousewheel(self, event):
        if not event.delta or self.canvas.yview() == (0.0, 1.0):
            return
        # Only scroll when the pointer is over the list, not the header or
        # status bar. Checking the pointer directly is more reliable than
        # waiting for <Enter> events (e.g. when the window opens under it).
        px, py = self.canvas.winfo_pointerxy()
        x, y = self.canvas.winfo_rootx(), self.canvas.winfo_rooty()
        if x <= px < x + self.canvas.winfo_width() and y <= py < y + self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # ---- status bar -------------------------------------------------------
    def _build_status_bar(self):
        bar = tk.Frame(self.root, bg=PANEL_2, highlightbackground=BORDER, highlightthickness=1)
        bar.pack(fill="x", side="bottom", pady=(10, 0))
        inner = tk.Frame(bar, bg=PANEL_2)
        inner.pack(fill="x", padx=22, pady=9)

        self.fp_label = tk.Label(inner, text="", bg=PANEL_2, fg=MUTED, cursor="hand2",
                                 font=("Consolas", 9, "bold"), anchor="w")
        self.fp_label.pack(side="left")
        self.fp_label.bind("<Button-1>", lambda _e: self._copy(self.fp, "device fingerprint"))

        self.status_label = tk.Label(inner, text="Tip: click any value to copy it.",
                                     bg=PANEL_2, fg=MUTED, font=("Segoe UI", 9), anchor="e")
        self.status_label.pack(side="right")

    # ---- data / rendering -------------------------------------------------
    def refresh(self):
        self.set_status("Reading hardware IDs…", quiet=True)
        self.root.update_idletasks()
        try:
            data = collect()
        except Exception as exc:  # show a readable message instead of crashing
            messagebox.showerror(APP_TITLE, f"Could not read hardware identifiers:\n\n{exc}")
            self.set_status("Read failed.")
            return
        self.data = data
        self.sections = build_sections(data)
        self.fp = fingerprint(data)
        self._render()
        self.set_status(f"Updated · {len(self.sections)} categories", timed=True)

    def _render(self):
        for child in self.body.winfo_children():
            child.destroy()
        self._value_labels = []
        self.canvas.yview_moveto(0)

        for section in self.sections:
            self._render_section(section)

        fp_text = f"DEVICE FINGERPRINT   {self.fp[:16]}…" if self.fp else "DEVICE FINGERPRINT   unavailable"
        self.fp_label.configure(text=fp_text)

    def _render_section(self, section):
        card = tk.Frame(self.body, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x", padx=8, pady=(0, 12))

        head = tk.Frame(card, bg=PANEL_2)
        head.pack(fill="x")
        tk.Label(head, text=section["title"].upper(), bg=PANEL_2, fg=ACCENT,
                 font=("Segoe UI Semibold", 9)).pack(side="left", padx=16, pady=9)

        copy_btn = tk.Label(head, text="Copy section", bg=PANEL_2, fg=MUTED, cursor="hand2",
                            font=("Segoe UI", 9))
        copy_btn.pack(side="right", padx=16)
        copy_btn.bind("<Enter>", lambda _e: copy_btn.configure(fg=TEXT))
        copy_btn.bind("<Leave>", lambda _e: copy_btn.configure(fg=MUTED))
        copy_btn.bind("<Button-1>", lambda _e, sec=section: self._copy(
            sections_to_text([sec]).strip(), sec["title"]))

        grid = tk.Frame(card, bg=PANEL)
        grid.pack(fill="x", padx=16, pady=(8, 6))
        grid.grid_columnconfigure(0, minsize=210)
        grid.grid_columnconfigure(1, weight=1)

        for r, (label, value) in enumerate(section["rows"]):
            tk.Label(grid, text=label, bg=PANEL, fg=MUTED, font=("Segoe UI", 10),
                     anchor="w", justify="left").grid(row=r, column=0, sticky="nw", pady=3, padx=(0, 16))
            val = tk.Label(grid, text=value, bg=PANEL, fg=TEXT, font=("Consolas", 10),
                           anchor="w", justify="left", cursor="hand2", wraplength=560)
            val.grid(row=r, column=1, sticky="w", pady=3)
            val.bind("<Button-1>", lambda _e, v=value, l=label: self._copy(v, l))
            val.bind("<Enter>", lambda _e, w=val: w.configure(fg="#ffffff"))
            val.bind("<Leave>", lambda _e, w=val: w.configure(fg=TEXT))
            self._value_labels.append(val)

    # ---- actions ----------------------------------------------------------
    def _copy(self, text, what):
        if not text or text == "—":
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()
        short = what if len(what) <= 38 else what[:35] + "…"
        self.set_status(f"Copied {short} to clipboard", timed=True)

    def copy_all(self):
        self._copy(sections_to_text(self.sections, self.fp), "full report")

    def save_report(self):
        path = filedialog.asksaveasfilename(
            title="Save hardware report", defaultextension=".txt",
            initialfile="hardware-report.txt", filetypes=[("Text file", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(sections_to_text(self.sections, self.fp))
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"Could not save the report:\n\n{exc}")
            return
        self.set_status(f"Saved to {path}", timed=True)

    def set_status(self, text, timed=False, quiet=False):
        if quiet:
            return
        self.status_label.configure(text=text)
        if self._status_job:
            self.root.after_cancel(self._status_job)
            self._status_job = None
        if timed:
            self._status_job = self.root.after(
                3500, lambda: self.status_label.configure(text="Tip: click any value to copy it."))


def main():
    try:
        # Crisper text on high-DPI Windows displays (must run before Tk starts).
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
