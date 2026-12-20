<div align="center">

# Hardware ID Viewer

**See exactly what your PC tells software about its hardware — nothing more.**

A small, read-only Windows desktop app that shows the identifiers your machine exposes:
disk serials, motherboard and BIOS serials, the SMBIOS system UUID, CPU ID, MAC
addresses and more. No drivers, no modifications, no data leaves your computer.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](hwid_viewer.py)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)](#run-it)
[![Dependencies](https://img.shields.io/badge/Dependencies-none-2ea043)](#run-it)
[![License](https://img.shields.io/badge/License-MIT-6aa6ff)](LICENSE)
[![Status](https://img.shields.io/badge/Status-read--only-8b93a3)](#-what-it-does-not-do)

[Features](#-features) · [Run it](#-run-it) · [What it shows](#-what-it-shows) · [Docs](#-documentation) · [FAQ](#-faq)

</div>

---

## ✨ Features

| | |
| --- | --- |
| 🔍 **10 hardware categories** | System, Windows, CPU, motherboard, BIOS, SMBIOS product, memory modules, disks, network adapters, graphics |
| 🖱️ **Copy anything** | Click any value to copy it, copy a whole section, or copy the full report |
| 💾 **Save a report** | Export everything to a plain-text file for your records or support tickets |
| 🔐 **Device fingerprint** | A SHA-256 hash of the main hardware IDs — shows how scattered values combine into one device ID |
| 🪶 **Zero dependencies** | Pure Python standard library (`tkinter` + `subprocess`); nothing to `pip install` |
| 👀 **Read-only by design** | Only *reads* identifiers through Windows' built-in CIM/WMI interface — never writes, patches or intercepts |
| 🛡️ **No admin rights** | Runs as a normal user; makes no network connections |
| 🎨 **Dark, clean UI** | High-DPI aware, scrollable cards, keyboard-free mouse-driven flow |

## 🚀 Run it

**Requirements:** Windows 10 or 11 · Python 3.9+ (with Tkinter, included in the standard Windows installer).

```powershell
git clone https://github.com/<your-username>/hwid-viewer.git
cd hwid-viewer
python hwid_viewer.py
```

Or skip the terminal: double-click **`run_hwid_viewer.bat`** — it finds Python for you and keeps the window open if something goes wrong.

> First load takes a second or two: the app asks Windows for the data with a single PowerShell/CIM query and formats the result.

## 🖥️ What it shows

| Category | Identifiers |
| --- | --- |
| **System** | Computer name, manufacturer/model, system type, domain/workgroup, installed RAM |
| **Windows** | Edition, version/build, architecture, Product ID |
| **Processor** | Name, manufacturer, **Processor ID**, cores/threads, max clock |
| **Motherboard** | Manufacturer, product, version, **serial number** |
| **BIOS** | Manufacturer, BIOS version, release date, **serial number** |
| **SMBIOS product** | **System UUID**, vendor, product name, version, identifying number |
| **Memory modules** | Size, part number, serial, manufacturer, speed — per DIMM |
| **Physical disks** | Model, **serial number**, size, interface, PNP device ID — per disk |
| **Network adapters** | Description and **MAC address** — per adapter |
| **Graphics** | GPU name, video processor, driver version |

Bold values are the ones commonly used as a hardware fingerprint. Curious what each one actually is and how stable it is? See **[docs/identifiers.md](docs/identifiers.md)**.

At the bottom of the window, the **device fingerprint** is a SHA-256 hash over the main hardware IDs (motherboard serial, system UUID, BIOS serial, Processor ID, first disk serial, first MAC address). It is computed locally, never stored, and not sent anywhere — it simply illustrates how separate identifiers combine into one value.

## 📚 Documentation

- **[docs/identifiers.md](docs/identifiers.md)** — every identifier explained: where it comes from, what software uses it for, how unique and how stable it is, and typical placeholder values.
- **[docs/how-it-works.md](docs/how-it-works.md)** — the data pipeline (CIM → JSON → sections → UI), how the fingerprint is calculated, and how to add a new identifier.

## ❓ FAQ

<details>
<summary><b>Is this an HWID spoofer?</b></summary>

No — and deliberately so. This tool only **reads** identifiers. It does not change, hide or fake them, and it has no driver or kernel component. It exists so you can see what software can see about your machine.
</details>

<details>
<summary><b>Why are some values blank or say "To Be Filled By O.E.M."?</b></summary>

Many motherboards and some SSDs ship with placeholder or missing serials in their firmware. Windows reports what the firmware says, and the app shows that as-is. Virtual machines typically return generic or blank values for most identifiers.
</details>

<details>
<summary><b>Does it send any data anywhere?</b></summary>

No. It makes no network connections, writes nothing to your system, and stores nothing. The optional *Save report…* button writes only the file you pick.
</details>

<details>
<summary><b>Can I use it on Windows 7 or 8?</b></summary>

It relies on PowerShell and CIM (`Get-CimInstance`), which are built into Windows 10 and 11. Older Windows versions shipped only the older `wmic` interface and are not supported.
</details>

<details>
<summary><b>I just reinstalled Windows — will the fingerprint change?</b></summary>

The fingerprint only uses hardware identifiers, so a reinstall keeps it the same. The Windows Product ID card may change if you used a different key or edition.
</details>

## 🤝 Contributing

Issues and pull requests are welcome. The whole app is one ~470-line file with no build step — fork, edit, run, done. If you add an identifier, please update the table above and [docs/identifiers.md](docs/identifiers.md) too.

## 📄 License

[MIT](LICENSE) — use it, fork it, share it.

---

<div align="center">
<sub>Built for transparency: see what your machine reveals, and nothing hidden on top of it.</sub>
</div>
