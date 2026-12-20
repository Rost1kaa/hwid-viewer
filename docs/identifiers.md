# Identifier reference

This page explains every value the viewer shows: where Windows gets it, what
software typically uses it for, and how unique and stable it is. Handy when
you're reading your own report and wondering what actually identifies *your*
machine versus what merely describes it.

**Legend**

- **Unique** — usually distinct per physical device
- **Shared** — same value across many devices (model-level data)
- **Placeholder risk** — many devices report a generic or blank value

---

## Quick comparison

| Identifier | Source (CIM class / property) | Uniqueness | Can software change it? |
| --- | --- | --- | --- |
| System UUID | `Win32_ComputerSystemProduct.UUID` | Unique | No — firmware |
| Motherboard serial | `Win32_BaseBoard.SerialNumber` | Unique (unless placeholder) | No — firmware |
| BIOS / system serial | `Win32_BIOS.SerialNumber` | Unique (unless placeholder) | No — firmware |
| Disk serial number | `Win32_DiskDrive.SerialNumber` | Unique | No — drive firmware |
| Disk PNP device ID | `Win32_DiskDrive.PNPDeviceID` | Unique per device instance | No |
| Processor ID | `Win32_Processor.ProcessorId` | Shared (per CPU model/stepping) | No |
| Network MAC address | `Win32_NetworkAdapterConfiguration.MACAddress` | Unique per adapter | Yes — driver setting / software |
| Memory serial | `Win32_PhysicalMemory.SerialNumber` | Unique (often blank) | No — SPD |
| Memory part number | `Win32_PhysicalMemory.PartNumber` | Shared (per module model) | No — SPD |
| Windows Product ID | `Win32_OperatingSystem.SerialNumber` | Shared (per licence key) | Reinstall / new key |
| Computer name, model, build, GPU, RAM | Various | Not an identifier | Yes |

---

## Firmware identifiers (the "hard" ones)

These come from the motherboard firmware (SMBIOS/UEFI) and are the values
hardware fingerprinting and anti-cheat systems care about most.

### SMBIOS system UUID

- **CIM:** `Win32_ComputerSystemProduct.UUID`
- **What it is:** a 128-bit identifier the firmware generates/stores at
  manufacture. Printed on some board boxes and used by enterprise management
  tools (asset tracking, provisioning).
- **Uniqueness:** unique — when the OEM filled it in.
- **Stability:** does not change across reinstalls, drive swaps or Windows
  upgrades. A motherboard/BIOS swap changes it.
- **Placeholder risk:** high on budget boards and VMs. Common junk values:
  `FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF`,
  `03000200-0400-0500-0006-000700080009`, `00000000-0000-0000-0000-000000000000`.
  The viewer's fingerprint calculation ignores values that look like
  all-zero/all-placeholder strings.

### Motherboard serial number

- **CIM:** `Win32_BaseBoard.SerialNumber`
- **What it is:** the OEM serial of the mainboard (from SMBIOS Type 2).
- **Uniqueness:** normally unique per board.
- **Placeholder risk:** very high — `To be filled by O.E.M.`, `Default string`,
  `None`, `Not Applicable`, `123456789` and blanks are common on retail boards,
  though most laptops and pre-builts (Dell, Lenovo, ASUS, HP…) have a real one.

### BIOS / system serial number

- **CIM:** `Win32_BIOS.SerialNumber`
- **What it is:** despite the name, this is the *system* serial number from
  SMBIOS Type 1. On laptops and pre-built PCs it's usually the service tag /
  unit serial you'd give support. The same value also appears as the
  **Identifying number** in the SMBIOS product card.
- **Uniqueness:** unique on consumer machines; placeholder on many DIY boards.
- **Stability:** fixed to the board (and its firmware).

### BIOS version and release date

- **CIM:** `Win32_BIOS.SMBIOSBIOSVersion`, `ReleaseDate`
- **What it is:** the firmware revision string and its release date.
- **Not an identifier:** shared across everyone with the same board and BIOS.
  Useful as a *correlating* signal: a UUID paired with an implausible BIOS
  version is a red flag to fingerprinting software.

---

## Component identifiers

### Processor ID

- **CIM:** `Win32_Processor.ProcessorId`
- **What it is:** the CPU's feature flags and model/stepping signature as
  returned by the `CPUID` instruction (leaf 1: EDX feature bits + EAX
  signature).
- **Uniqueness:** **not** unique per chip — every CPU of the same model and
  stepping returns the same value. It was never meant as a serial number (Intel
  removed the per-chip Processor Serial Number in 1999).
- **Use:** combined with other IDs it narrows down the platform; on its own it
  only tells software "an AMD Ryzen 7 5800X", for example.

### Physical disk serial number

- **CIM:** `Win32_DiskDrive.SerialNumber`
- **What it is:** the serial string the drive reports to the storage stack
  (ATA IDENTIFY / NVMe Identify / USB bridge pass-through).
- **Uniqueness:** usually unique per drive.
- **Stability:** follows the drive if you move it to another machine; a new
  drive means a new serial. Some USB enclosures don't pass the serial through
  and report a generic or blank value.
- **Format:** NVMe drives often report an underscore-separated multi-part
  string (for example `A1B2_3C4D_5E6F_0001_0025_1234_5678_9ABC.`).

### Disk PNP device ID

- **CIM:** `Win32_DiskDrive.PNPDeviceID`
- **What it is:** the device instance path in the Plug-and-Play tree, for
  example `SCSI\DISK&VEN_NVME&PROD_...\...` or
  `USBSTOR\DISK&VEN_...&PROD_...\...`.
- **Uniqueness:** per device instance; often embeds the serial for USB storage.
- **Use:** software enumerates the device tree to notice "which disks existed
  when this app first ran".

### MAC address

- **CIM:** `Win32_NetworkAdapterConfiguration.MACAddress` (only adapters that
  have one are listed)
- **What it is:** the 48-bit hardware address of a network adapter. Wi-Fi,
  Ethernet, Bluetooth PAN and virtual adapters (VPN, Hyper-V, VirtualBox) can
  all appear here.
- **Uniqueness:** unique per network chip — but this is the **easiest** one for
  software to change or randomise. Windows has built-in random MAC for Wi-Fi,
  most drivers allow a local override, and tunnels/VPNs present their own
  adapters. Because it's both easy to change and easy to read, it is rarely
  trusted alone.
- **Caveat:** the first adapter in the list is whatever enumerates first — often
  a Bluetooth PAN or virtual adapter, not your "main" NIC.

### Memory module serial and part number

- **CIM:** `Win32_PhysicalMemory` — `SerialNumber`, `PartNumber`, `Capacity`,
  `Speed`, `Manufacturer`, `DeviceLocator` / `BankLabel`
- **What it is:** data stored on the module's SPD chip.
- **Uniqueness:** the serial is unique per module *if* the vendor wrote one —
  many modules report blank or non-unique values. The part number identifies
  the model, so it's shared by every module of that type.
- **Stability:** follows the RAM sticks between machines.

### Windows Product ID

- **CIM:** `Win32_OperatingSystem.SerialNumber`
- **What it is:** the installation Product ID (the `12345-…` style string), not
  the product key itself.
- **Uniqueness:** shared by every install activated with the same key/edition.
  Reinstalling with the same key keeps it; a different key or an OEM preinstall
  can change it.

---

## Descriptive values (not identifiers)

These describe the machine rather than identify it — software can read them,
but they are identical on thousands of other PCs:

- Computer name — user-chosen, changes on rename
- Manufacturer / model — shared by every unit of that model
- System type, domain/workgroup, installed RAM
- Windows edition, version, build number, architecture
- GPU name, video processor, driver version
- BIOS version/date (model-level, but useful to cross-check against firmware IDs)

---

## Identifiers *not* shown by this viewer

There are more identifiers Windows exposes that the app doesn't collect yet.
They come up often in fingerprinting discussions, so they're worth knowing:

| Identifier | Where it lives | Notes |
| --- | --- | --- |
| Volume serial number | `GetVolumeInformation` (`vol C:` in a terminal) | A 4-byte-ish number assigned at format time, e.g. `1A2B-3C4D`. Changes on format; `volumeid`-style tools can rewrite it. |
| `MachineGuid` | Registry `HKLM\SOFTWARE\Microsoft\Cryptography` | Created at Windows install; changes on reinstall or sysprep. |
| Product key / digital licence | Registry, firmware ACPI MSDM table | Editable embedding; not exposed by the CIM classes used here. |
| Hardware hash / product ID | Windows activation and MDM services | Server-side composites of the above. |
| TPM endorsement key / public key hash | TPM (`tpmtool`) | Strong, hardware-rooted identity on machines with a TPM 2.0. |
| Monitor EDID serial | Display data channel | Per-panel serial and model. |
| USB device serials | `Win32_PnPEntity` / USBSTOR paths | Per USB device that reports one. |

If you'd like one of these added, see [how-it-works.md](how-it-works.md#extending-the-viewer).
