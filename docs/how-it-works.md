# How it works

The whole program is a single file, `hwid_viewer.py`, with no third-party
dependencies. It is organised as a straight pipeline:

```
Windows CIM/WMI  ──►  PowerShell query  ──►  JSON  ──►  sections  ──►  Tkinter UI
   (firmware,            (PS_SCRIPT)          (collect)  (build_      (App
    drivers, OS)                                          sections)    render/actions)
```

## 1. Reading the data

`PS_SCRIPT` asks Windows for ten CIM classes in one PowerShell process and
prints a single JSON object. A tiny helper, `Q`, runs `Get-CimInstance`, picks
the properties we want, and normalises every value to a string (dates become
`yyyy-MM-dd`, arrays are joined, `$null` becomes `""`):

| JSON key | CIM class | Properties |
| --- | --- | --- |
| `os` | `Win32_OperatingSystem` | Caption, Version, BuildNumber, OSArchitecture, SerialNumber |
| `computer` | `Win32_ComputerSystem` | Name, Domain, Manufacturer, Model, SystemType, TotalPhysicalMemory |
| `cpu` | `Win32_Processor` | Name, Manufacturer, ProcessorId, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed |
| `baseboard` | `Win32_BaseBoard` | Manufacturer, Product, Version, SerialNumber |
| `bios` | `Win32_BIOS` | Manufacturer, SMBIOSBIOSVersion, ReleaseDate, SerialNumber |
| `product` | `Win32_ComputerSystemProduct` | Vendor, Name, Version, IdentifyingNumber, UUID |
| `memory` | `Win32_PhysicalMemory` | BankLabel, DeviceLocator, Manufacturer, PartNumber, SerialNumber, Capacity, Speed |
| `disk` | `Win32_DiskDrive` | Model, SerialNumber, Size, InterfaceType, MediaType, PNPDeviceID |
| `net` | `Win32_NetworkAdapterConfiguration` | Description, MACAddress, DHCPEnabled (filtered: `MACAddress IS NOT NULL`) |
| `gpu` | `Win32_VideoController` | Name, VideoProcessor, DriverVersion |

`collect()` runs PowerShell with `-NoProfile -NonInteractive -ExecutionPolicy
Bypass -Command` and a hidden console window, decodes stdout as UTF-8, and
parses the JSON. Because PowerShell collapses a one-element array to a single
object in JSON, any single dict is wrapped back into a list so the rest of the
code can treat every key as "a list of records".

**Why PowerShell instead of `wmic`?** `wmic` is deprecated and being removed
from Windows 11. `Get-CimInstance` is the supported replacement and ships with
every Windows 10/11 system.

## 2. Building sections

`build_sections(data)` turns the raw records into a list of cards:

```python
{"title": "Processor", "rows": [("Name", "AMD Ryzen 7 5800X"), ("Processor ID", "…"), …]}
```

- Bytes become readable sizes (`fmt_bytes`), CPU names are whitespace-normalised,
  multi-item categories (disks, adapters, DIMMs, GPUs) get a per-item prefix
  such as `Disk 0 · Serial number`.
- Empty values are rendered as `—`.
- A category that returns nothing gets a single explanatory row, so a failed
  query is visible instead of silently missing.

## 3. Device fingerprint

`fingerprint(data)` is a plain SHA-256 over these six values, in this order:

1. motherboard serial (`baseboard.SerialNumber`)
2. system UUID (`product.UUID`)
3. BIOS serial (`bios.SerialNumber`)
4. Processor ID (`cpu.ProcessorId`)
5. first disk serial (`disk[0].SerialNumber`)
6. first adapter MAC (`net[0].MACAddress`)

Values that are empty or obvious placeholders (`none`, `unknown`, strings made
only of `0`, spaces or dashes, `to be filled by o.e.m.`) are dropped before
hashing. The rest are upper-cased and joined with `|`. If nothing remains the
fingerprint is simply not shown.

This is intentionally simple and transparent: it shows the *idea* of a device
hash, not a production fingerprinting algorithm. In particular, ordering by
"first adapter/disk" means the hash can change when hardware is added or
removed — a real fingerprinting system would be more careful.

## 4. The interface

`App` builds the window in `main()` using only Tkinter:

- **Header** — title, subtitle, and three flat buttons: *Refresh*, *Copy all*,
  *Save report…*.
- **Scrollable body** — a `Canvas` containing a `Frame` of cards. On every
  canvas resize the inner frame is matched to the canvas width and each value
  label's `wraplength` is updated so long PNP paths and model names wrap.
- **Cards** — a coloured header strip with a *Copy section* action, then a
  two-column grid of muted labels and monospace values. Clicking a value copies
  it.
- **Status bar** — the fingerprint prefix (click to copy the full hash) on the
  left, and a transient message ("Copied …", "Saved to …") on the right that
  resets after 3.5 s.
- **Mouse wheel** — bound on the root; the handler checks that the pointer is
  actually inside the canvas rectangle before scrolling, so wheel events over
  the header or the status bar are ignored.
- **High-DPI** — `SetProcessDpiAwareness(1)` is called before `Tk()` so text is
  crisp on scaled displays.

Nothing in the app writes to the registry, filesystem, or network. The only
file written is the one chosen in *Save report…*, via a standard save dialog.

## Extending the viewer

**To add a property to an existing category** (e.g. `Win32_Processor.VoltageCaps`):

1. Add the property name to the `Q` call in `PS_SCRIPT`.
2. Add an `add(sec, "Label", first(data, "cpu", "VoltageCaps"))` line in
   `build_sections`.
3. Mention it in the README table and in [identifiers.md](identifiers.md).

**To add a new category** (e.g. display info):

1. In `PS_SCRIPT`: `$out.display = Q 'Win32_DesktopMonitor' @('Name','ScreenWidth','ScreenHeight')`.
2. In `build_sections`: build a `sec` list and `sections.append({"title": "Display", "rows": sec})`.
3. Update the docs tables.

**To include a value in the fingerprint:** edit the `parts` list in
`fingerprint()`. Changing the list or its order changes every fingerprint, which
is expected — note it in the changelog if you publish one.

## Design constraints

- Standard library only — the app must run on a stock Python install.
- No administrator elevation — everything shown is readable as a normal user.
- Read-only — the project never modifies identifiers, drivers, or system
  settings. See the README FAQ, "Is this an HWID spoofer?".
- Failure is visible — a missing PowerShell or WMI error produces a dialog or a
  "No data returned" row instead of a crash.
