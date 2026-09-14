# Security Analysis & Hardware Identification

This document is a technical supplement to the main [Mouse Jiggler](README.md) README. It covers three areas:

1. **Operational notes** — How enterprise EDR systems detect this device, and the trade-offs of USB spoofing and Bezier curve movement.

2. **Hardware identification** — OS-specific commands to verify the device's USB identity (VID/PID) on Windows, macOS, and Linux.

3. **Red teaming perspective** — From a physical penetration testing standpoint, how to move beyond basic spoofing against mature SOCs with device control policies, behavioral analytics, and hardware fingerprinting.

If you are just setting up the device, the main [README](README.md) has everything you need. This document is for deeper technical context and security considerations.

## Table of Contents
- [EDR (Endpoint Detection and Response)](#edr-endpoint-detection-and-response)
- [Operational Notes Of The Project](#operational-notes-of-the-project)
  - [Storage Visibility Risk](#storage-visibility-risk)
  - [Organic Movement](#organic-movement)
  - [Network Silence](#network-silence)
  - [USB Stack and Timing Anomalies](#usb-stack-and-timing-anomalies-hardware-level)
  - [Contextual Telemetry via ETW](#contextual-telemetry-via-etw-operating-system-level)
  - [Mathematical Behavioral Analysis (UEBA)](#mathematical-behavioral-analysis-ueba)
- [Hardware Identification](#hardware-identification)
  - [Windows (PowerShell)](#windows-powershell)
  - [macOS](#macos)
  - [Linux](#linux)
  - [Technical Use Cases](#technical-use-cases)
- [Red Teaming and physical penetration testing perspective](#red-teaming-and-physical-penetration-testing-perspective)
  - [Stripping Firmware Fingerprint](#stripping-the-microcontrollers-firmware-fingerprint)
  - [Solving the Zero Intent Problem](#solving-the-zero-intent-behavioral-problem)
  - [Evading Device Control Policies](#evading-advanced-device-control-policies)
  - [Hardware-Level Electrical Fingerprinting](#hardware-level-electrical-fingerprinting)

---

## EDR (Endpoint Detection and Response)

An EDR system is the digital equivalent of a high-tech security guard and forensic investigator rolled into one, specifically assigned to protect individual corporate devices (called endpoints), such as laptops, desktops, and servers.

To understand EDR, it helps to look at how it evolved, how it works, and how it differs from traditional security.

### The Evolution: Why Antivirus Wasn't Enough

Historically, computers relied on Traditional Antivirus (AV).

- AV works like a most-wanted poster: it has a list of known malware "signatures" (hashes or file traits).

- If a file matches a signature, it gets blocked.

- The Flaw: If an adversary creates a brand-new virus, tweaks a single line of code, or uses a "fileless" attack (using built-in Windows tools like PowerShell to malicious ends), the traditional AV sees nothing wrong. It only stops what it already knows.

EDR was invented to solve this. Instead of just looking at what a file looks like, EDR looks at what the system is doing.

### How EDR Works: The Three Core Pillars

An EDR system generally consists of a lightweight piece of software installed on the device (the agent) and a centralized analysis platform that processes the data. Its job can be broken down into three main phases:

#### 1. Continuous Monitoring and Recording (Detection)

The EDR agent sits deep within the operating system kernel. It constantly records system behavior, acting like a security camera for the computer. It watches:

- What processes are running

- What registry keys are being modified

- Which files are being opened or deleted

- What network connections the computer is making

#### 2. Advanced Analysis (The Brains)

The agent sends this stream of behavioral data to a centralized analysis engine. Instead of just checking for signatures, the engine uses Machine Learning and Behavioral Analytics to look for suspicious patterns.

- Example: A standard user opens a PDF file. Suddenly, Adobe Reader launches PowerShell, which then attempts to download a file from an unknown IP address in a foreign country and alter the computer’s boot settings.

- The EDR doesn't care if the file has a "virus signature" or not; it recognizes that Adobe Reader should never trigger that sequence of events. It flags this behavior as a threat.

#### 3. Automated Isolation and Remediation (Response)

In the past, if a computer got infected, an IT admin had to physically run to the desk and unplug the network cable. EDR automates this.

- Network Isolation: The moment a severe threat is detected, the EDR can "sandbox" the machine. It cuts off internet and local network access to limit the spread of the malware, but keeps the connection to the cybersecurity team open.

- Process Killing: It automatically terminates the malicious process.

- Rollback: Some advanced EDRs can automatically reverse the changes made by ransomware, restoring encrypted files to their original state.

#### Why it is needed

If an adversary manages to compromise a network, they often try to mimic regular human activity to avoid detection. Because EDR records everything, corporate Security Operations Centers (SOC) can perform threat hunting. They can look back at weeks of data to trace how an intruder broke in, what files they touched, and work to purge them from the system.

---

## Operational Notes Of The Project

### Storage Visibility Risk

By default, the device (regardless of it being the Waveshare RP2350-One, a Raspberry Pi Pico or Pico W) acts as both a mouse and a flash drive (CIRCUITPY folder). An IT department looking closely at device logs will see a "Composite Device" (Mouse + Mass Storage). The `storage.disable_usb_drive()` call in boot.py hides the drive, making it look more like a mouse.

### Organic Movement

The Bezier curve algorithm in code.py reduces the patterns that detection software flags. Each movement is a random curved path with variable speed, no two movements are alike. The cursor travels 30–200 pixels along natural arcs, not rigid 1–2 pixel twitches.

### Network Silence

Opt for a device with no network hardware. A Pico W could jeopardize itself if its Wi-Fi or Bluetooth by mistake is activated, in such a situation the IT department's network scanners or the organization's router would pick up an unknown wireless unit in the building. A standard Pico or Waveshare RP2350-One does not have a radio receiver and is silent on the network.

It is also unnecessary hardware for a mouse jiggler that only needs to send coordinates via USB. It doesn't need internet connectivity to complete the task.

`Bear in mind that a modern, strictly configured EDR can still pick up on this.`

Enterprise-grade EDR agents (like CrowdStrike Falcon or SentinelOne) operate deep inside the operating system kernel. They do not just look at the mouse; they analyze the entire system context.

Here is how an EDR can catch this setup:

### USB Stack and Timing Anomalies (Hardware Level)

Spoofing the Vendor ID (VID) and Product ID (PID) is only the first layer of hardware identification.

- **Descriptor Fingerprinting**: When a USB device connects, the OS requests Report Descriptors to know how the device formats its data. A standard corporate mouse uses a specific, mass-produced firmware descriptor. CircuitPython’s USB stack structure leaves distinct structural traces that do not perfectly match a factory Lenovo or Dell mouse.

- Timing and Polling Rate Analysis: An ARM Cortex-M33 processor (like the RP2350) processes and responds to USB host requests with different clock cycles and latencies than a cheap, dedicated mouse controller. Advanced device control tools can fingerprint devices based on these microsecond timing differences.

- Duplicate Identities: If the real corporate mouse is still plugged in, or if the spoofed serial number matches a device already logged in the active directory, the EDR flags a conflict: the same unique hardware identity appearing twice.

### Contextual Telemetry via ETW (Operating System Level)

EDR systems use Event Tracing for Windows (ETW) and Linux Audit Subsystems to correlate multiple data streams simultaneously.

- The "Zero Keyboard" Anomaly: The EDR sees continuous mouse movement for hours, but zero keyboard inputs (no Ctrl, no Backspace, no typing). For a human worker, this is a statistical anomaly.

- System Activity Mismatch: If the mouse is moving across the screen, but the CPU load is at near 0%, no active windows are being switched, no text fields are being focused, and no network traffic is being generated, the EDR’s behavioral engine flags it as artificial. Real human mouse movement correlates with application usage.

### Mathematical Behavioral Analysis (UEBA)

Bézier curves and randomized timers defeat basic "is the pixel moving?" checks, but User and Entity Behavior Analytics (UEBA) look for higher-level patterns.

- Lack of Intention (Entropy): Human mouse movement is driven by intent (the eye sees a button → the hand moves the cursor there → a click occurs). A jiggler moves without a target. Even with randomized Bézier destinations, the overall path lacks the micro-corrections and target-deceleration patterns unique to human muscle control.

- Pseudorandom Bounds: CircuitPython's random module produces pseudorandom numbers within bounds you must define (e.g., wait between 1 and 5 seconds). Over time, behavioral analytics may detect the strict mathematical boundaries of such a script. Human randomness includes sudden 10-minute pauses mixed with millisecond micro-bursts.

---

## Hardware Identification

In network administration, asset tracking, and security auditing, it is necessary to identify the exact hardware devices connected to a system. This process is relevant when verifying the presence of specialized input hardware, such as physical mouse jigglers or custom microcontroller boards, which often masquerade as standard human interface devices to avoid detection. By extracting a device's Vendor ID (VID) and Product ID (PID), administrators can verify the true manufacturer and product model.

### Windows (PowerShell)

Run the following command in a standard PowerShell terminal to list active pointing devices, USB interfaces, and their hardware identifiers:

```powershell
Get-PnpDevice -Class "Mouse", "USBDevice" | Where-Object  { $_.Status -eq "OK" } | Select-Object "FriendlyName", "InstanceId"
```

**How the command works:**

1. **`Get-PnpDevice -Class "Mouse", "USBDevice"`**
   This queries the Windows Plug and Play (PnP) database. By targeting both the "Mouse" and "USBDevice" device classes, the command retrieves standard pointing devices, USB controllers, hubs, and development boards configured as input hardware.
2. **`| Where-Object { $_.Status -eq "OK" }`**
   This filters the pipeline output. It discards historic, disconnected, or non-functional devices, ensuring the final list only contains hardware that is currently connected and operational.
3. **`| Select-Object "FriendlyName", "InstanceId"`**
   This isolates the two parameters required for hardware audit tracking: the human-readable description and the device path string containing the raw hardware identification codes.

#### Expanded Query (All USB Devices)

The command above targets only the "Mouse" and "USBDevice" classes. Some composite USB devices (including mouse jigglers that present multiple interfaces) may not appear under "USBDevice". To capture all devices with a USB InstanceId:

```powershell
Get-PnpDevice -Class "Mouse", "USB" | Where-Object {
  $_.Status -eq "OK" -and ($_.InstanceId -like "USB*")
} | Select-Object "FriendlyName", "InstanceId"
```

This queries both "Mouse" and "USB" classes, then filters for InstanceIds starting with "USB*", which captures composite USB devices that may otherwise be missed.

#### Decoding VID and PID from the Output

The command generates a table containing the device name and its instance path:

| FriendlyName | InstanceId |
| :--- | :--- |
| HID-compliant mouse | `HID\VID_093A&PID_2510&MI_01\7&8A9B0C1D&0&0000` |
| USB Input Device | `USB\VID_2341&PID_8037\6492014383535110A0B0` |

To identify the hardware type, parse the alphanumeric string inside the InstanceId column:

* **VID (Vendor ID):** The 4-character hexadecimal code following `VID_`. This identifies the hardware manufacturer.
  * *Example 1:* `093A` corresponds to PixArt.
  * *Example 2:* `2341` corresponds to Arduino, which may indicate a custom-built hardware device rather than a standard commercial mouse.
* **PID (Product ID):** The 4-character hexadecimal code following `PID_`. This identifies the specific product model.
  * *Example 1:* `2510` corresponds to the standard PixArt mouse ID.

---

### macOS

On macOS, the operating system relies on the I/O Kit registry or the system profiler to manage hardware tracking. The most effective terminal utility to pull active USB configurations natively is system_profiler.

```bash
system_profiler SPUSBDataType | grep -E "Product ID|Vendor ID|Manufacturer" -B 2
```

**How the command works:**

1. **`system_profiler SPUSBDataType`**: Queries the core macOS hardware registry for all connected USB interfaces, hubs, controllers, and composite input mechanisms.

2. **`grep -E "Product ID|Vendor ID|Manufacturer"`**: Employs an extended regular expression filter to screen out telemetry data, displaying only lines containing specific hardware identification values.

3. **`-B 2`**: Appends the two preceding contextual lines to each match. This design inclusion ensures that the human-readable product identifier string (the device's friendly name) remains joined to its associated technical registry properties.

Example output:

```text
Apple Optical USB Mouse:
  Product ID: 0x0307
  Vendor ID: 0x05ac (Apple Inc.)
```

- Wired and Wireless Dongles: macOS prints the values as standardized hexadecimal entries prefixed by 0x. Commercial components and input emulators present explicit data matching their firmware descriptions.

- Pure Bluetooth Mice: For mice linked over standard Bluetooth rather than physical dongles, substitute the query target with SPBluetoothDataType.

---

### Linux

On Linux distributions, hardware mapping resides within the /sys/ virtual file system and the udev device manager subsystem. The standard native package for hardware inventorying is usbutils.

```bash
lsusb
```

Refining for Verification Profiles — To filter out non-input components and focus specifically on identifying human interface hardware profiles, append specific parameter attributes:

```bash
lsusb -v | grep -E "idVendor|idProduct|iProduct"
```

**How the command works:**

1. **`lsusb -v`**: Directs the utility to generate a verbose description tree of every subsystem profile active on the internal USB buses.

2. **`grep -E "idVendor|idProduct|iProduct"`**: Filters out raw interface endpoints, endpoint descriptors, configurations, and current limitations, capturing only product definitions and manufacturer strings.

Example output: Bus 001 Device 004: ID 093A:2510 PixArt, USB Optical Mouse

- Format: The basic lsusb execution presents information in a standardized ID [VID]:[PID] structure. In this case, 093A is the Vendor ID and 2510 is the Product ID.

- Input Architecture: Wired installations and wireless dongle receivers communicate directly through internal input drivers. Emulated inputs or microcontroller boards register with their defined firmware definitions (such as Arduino or custom HID device IDs).


---

## Technical Use Cases

### 1. Verification of Hardware Profiles
Dedicated mouse jigglers simulate hardware inputs to prevent a computer from entering an idle state. In the standard Windows Device Manager interface, these devices often display the generic label "HID-compliant mouse". Extracting the VID and PID allows administrators to audit the underlying registry footprint and determine if the device matches known commercial or programmable jiggler hardware profiles.

### 2. Analysis of Cable versus Wireless Form Factors
* **Wired Devices:** These pass their hardware profile directly through the `USB\` or `HID\` subsystem, displaying the manufacturer's true VID and PID.

* **Wireless USB Receivers:** The operating system interacts with the physical USB dongle plugged into the port rather than the wireless mouse shell over the air. The command extracts the ID of the receiver, which provides the necessary data for asset tracking.

* **Bluetooth Connections:** When a device connects via built-in Bluetooth, the `InstanceId` string prefix changes to `BTHENUM\`. The relative structural placement of the `VID_` and `PID_` segments remains identical to USB-connected hardware.

### 3. Application of Device Whitelisting Policies
Once the authorized VIDs and PIDs for an organization have been inventoried, these values can be imported into Group Policy Objects (GPO) or Mobile Device Management (MDM) platforms like Microsoft Intune. This data allows the operating system to restrict unauthorized USB hardware classes from initializing on the network.

---

## Red Teaming and physical penetration testing perspective

From a Red Teaming and physical penetration testing perspective, bypassing modern EDRs and Device Control solutions using BadUSB or emulated HID devices is a classic cat-and-mouse game. If you are developing a payload or testing a client's defenses against physical drops or rogue hardware, relying on standard microcontrollers running default firmware stacks is a high-risk approach.


### Stripping the Microcontroller's Firmware Fingerprint

If an EDR or a dedicated hardware security solution (like Sepio Systems) is active, default CircuitPython or Arduino code can get flagged because of how the USB stack is initialized.

- The Problem: The default USB device descriptors for CircuitPython include specific strings, endpoints, and bootloader configurations that give away that the device is a development board, regardless of the spoofed VID/PID.

- The Red Team Approach: Move away from high-level runtimes. Write bare-metal C or use low-level frameworks (like the Pico SDK for the RP2350) where you can manually define every single byte of the USB Device Descriptor, Configuration Descriptor, and HID Report Descriptor. The goal is to clone the descriptor block of a specific, ubiquitous office mouse down to the endpoint polling intervals.

### Solving the "Zero Intent" Behavioral Problem

When testing a mature SOC (Security Operations Center), generating mouse movement without context triggers alerts. To make the emulated traffic look like an actual employee working, the automation must interact with the operating system realistically.

- Simulating Keyboard & Focus: Instead of just moving the cursor, the payload must simulate an active workflow. This includes sending benign keystrokes (like tapping Shift or Ctrl), opening harmless native applications (like Notepad), and clicking into fields to generate focus change events in ETW (Event Tracing for Windows). While combining mouse and keyboard inputs on a single development board usually triggers EDR anomalies due to generic descriptor blueprints, it can be bypassed if the Red Team successfully spoofs a legitimate multi-device composite dongle. However, this requires bypassing high-level frameworks like CircuitPython in favor of bare-metal firmware modifications to clone the device’s specific endpoint descriptors and report maps.

While the concept is legitimate, doing this through a standard code.py script on CircuitPython without deep modification will likely still trigger a modern EDR. Here is why:

**The CircuitPython Descriptor Blueprint**

By default, when you enable both mouse and keyboard in CircuitPython (via usb_hid.enable((usb_hid.Device.MOUSE, usb_hid.Device.KEYBOARD))), CircuitPython builds a specific, generic USB composite descriptor.

- The Trap: This descriptor contains specific strings and configurations unique to Adafruit/CircuitPython. Even if you spoof the VID/PID in boot.py to look like Logitech, the underlying Report Descriptor map still broadcasts the default CircuitPython footprint.

- Advanced EDRs or Device Control solutions look past the VID/PID. They check if a "Logitech Dongle" is using a generic open-source descriptor layout. If it is, it gets flagged as a spoofing attempt (often classified as a "BadUSB" anomaly).

**The Multi-Device "Endpoint" Structure**

Common corporate multi-device dongles (like Logitech) do not just register as a mouse and keyboard. They often register as a USB Hub or use proprietary encapsulation to handle up to 6 devices on a single USB endpoint.

- If you plug in an RP2350, it presents itself as a standard composite device on a single endpoint.

- If the EDR has a database of how the spoofed device behaves at the firmware level, it will notice that the RP2350's endpoint configuration does not match the real hardware's architecture. This applies regardless of which VID/PID is spoofed — the endpoint structure is a separate layer of identification beyond the vendor and product IDs.

**Behavioral Correlation (The Software Trap)**

Even if you forge the hardware descriptors (which requires writing bare-metal C/C++ using the Pico SDK rather than CircuitPython), you still face the behavioral telemetry mentioned earlier.

- If the emulated keyboard sends a stroke (like tapping Shift), and the emulated mouse moves at the exact same millisecond, or follows a synchronized loop, the EDR's behavioral engine will flag it. Humans cannot physically move a mouse and tap a key at the exact same microsecond because they are limited by human anatomy and separate hardware matrices.

- Contextual Timing: The script must map to an expected human schedule. For example, generating highly active, complex Bézier curves at 3:00 AM on a workstation that historically only sees traffic between 8:00 AM and 5:00 PM stands out in UEBA (User and Entity Behavior Analytics) dashboards.

### Evading Advanced Device Control Policies

Many strict environments utilize explicit whitelisting via Group Policy (GPO) or EDR Device Control modules (like CrowdStrike's Device Control).

- The Problem: If the organization has a "Block all unapproved HID devices" policy, even a perfectly spoofed VID/PID will fail if that specific ID isn't on the corporate whitelist. Furthermore, if you spoof a whitelisted ID but the original device is already plugged into another port, the EDR flags a duplicate device conflict.

- The Red Team Approach: Reconnaissance is required. Physical testers look for the exact make and model of the peripherals standard in that office (e.g., standard Dell KB216 keyboards or Logitech B100 mice). The implant must then replace the target peripheral (unplugging the original and plugging the implant into that exact port) rather than adding a second device to the system.

### Hardware-Level Electrical Fingerprinting

In rare, high-security environments, security teams look at physical layer properties.

- The Problem: Development boards like the RP2350 draw a different amount of current, handle power management states differently, and respond to USB bus resets with different electronic latencies compared to a passive, cheap optical mouse chip.

- The Red Team Approach: For high-assurance testing, teams use specialized commercial hardware implants (like those from Hak5 or custom-etched PCBs) that utilize identical low-power microcontrollers found in consumer mice, or they physically solder an implant inside a legitimate corporate mouse chassis, tapping directly into the existing USB lines to use the real hardware's descriptors.