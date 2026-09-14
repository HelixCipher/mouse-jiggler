import usb_hid
import usb_cdc
import usb_midi
import supervisor
import storage

# Disable the storage drive to mitigate the risk IT/Security software will see it as a USB flash drive.
# WARNING: To edit code later, we will have to bypass this (see README).
#storage.disable_usb_drive() # uncomment this line to disable the USB storage drive

# Disable CDC serial so the device presents as a pure HID mouse (single interface)
usb_cdc.disable()

# Disable MIDI/Audio so the device presents as a pure HID mouse (single interface)
usb_midi.disable()

# Configure the USB Gadget name and Manufacturer
usb_hid.enable((usb_hid.Device.MOUSE,))

# CircuitPython automatically transmits background status strings (like terminal connection data and version updates) over its hidden interfaces. We will need to disable this explicitly using supervisor
supervisor.status_bar.console = False  # Disable the status bar console output

# Optional: To deeply spoof a specific mouse, we can modify the Vendor ID (VID) and Product ID (PID) in CircuitPython's core, but changing the names below is usually enough to bypass basic device logs.
supervisor.set_usb_identification(
    manufacturer="PixArt",
    product="USB Optical Mouse",
    vid=0x093A,  # PixArt Vendor ID
    pid=0x2510   # Standard PixArt mouse ID
)
