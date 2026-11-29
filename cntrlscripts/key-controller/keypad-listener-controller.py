import threading
import evdev
from evdev import ecodes

# Replace with your actual path from /dev/input/by-id/
DEVICE_PATH = "/dev/input/by-id/usb-YOUR_MACRO_PAD-event-kbd"

# Map hardware keycodes to your animation states
KEY_MAP = {
    ecodes.KEY_F13: "anim_1",
    ecodes.KEY_F14: "anim_2",
    ecodes.KEY_F15: "anim_3",
    ecodes.KEY_F16: "anim_4",
}

current_animation = "idle"

def listen_for_buttons():
    global current_animation
    try:
        device = evdev.InputDevice(DEVICE_PATH)
        # Optional: device.grab() prevents the keys from also typing into other windows
        for event in device.read_loop():
            # event.value == 1 means Key Down (0 = Up, 2 = Hold/Repeat)
            if event.type == ecodes.EV_KEY and event.value == 1:
                if event.code in KEY_MAP:
                    current_animation = KEY_MAP[event.cdode]
                    print(f"Animation changed to: {current_animation}")
    except FileNotFoundError:
        print(f"Macro pad not found at {DEVICE_PATH}")
    except PermissionError:
        print("Permission denied: ensure your user is in the 'input' group.")

# Start listener as a daemon thread so it closes automatically when the app exits
listener_thread = threading.Thread(target=listen_for_buttons, daemon=True)
listener_thread.start()
