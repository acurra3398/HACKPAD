# code.py - KMK macropad with rotary volume & SSD1306 display
# Maps:
#  PINS[0] (Top-Left  / SM1) -> Copy (Ctrl+C)
#  PINS[1] (Top-Right / SM3) -> Paste (Ctrl+V)
#  PINS[2] (Bottom-Left / SM2) -> Undo (Ctrl+Z)
#  PINS[3] (Bottom-Right / SM4) -> Snip (Win+Shift+S)
#
# Rotary encoder:
#  CLK / A  -> ENC_CLK_PIN
#  DT  / B  -> ENC_DT_PIN
#  (optional) ENC_BTN_PIN for push-button on encoder
#
# SSD1306 I2C OLED:
#  SDA -> I2C_SDA_PIN
#  SCL -> I2C_SCL_PIN
#
# Adjust pins below to match your hardware!

import board
import digitalio
import time

from kmk.kmk_keyboard import KMKKeyboard
from kmk.scanners.keypad import KeysScanner
from kmk.keys import KC
from kmk.modules.macros import Press, Release, Tap, Macros
from kmk.modules import Module

keyboard = KMKKeyboard()
macros = Macros()
keyboard.modules.append(macros)

# ----------------------------
# Hardware pin configuration
# ----------------------------
# Keys (change to your wiring if needed)
PINS = [
    board.GP26,  # Top-Left  -> Copy
    board.GP27,  # Top-Right -> Paste
    board.GP28,  # Bottom-Left -> Undo
    board.GP29,  # Bottom-Right -> Snip
]

# Encoder pins (change if different)
ENC_CLK_PIN = board.GP14  # A / CLK
ENC_DT_PIN  = board.GP15  # B / DT
ENC_BTN_PIN = None        # e.g., board.GP16 if you have encoder push button

# OLED I2C pins (change if different)
I2C_SDA_PIN = board.GP2
I2C_SCL_PIN = board.GP3
I2C_OLED_ADDR = 0x3C     # common address for SSD1306
OLED_WIDTH = 128
OLED_HEIGHT = 32

# ----------------------------
# Setup key scanner (no matrix)
# ----------------------------
keyboard.matrix = KeysScanner(
    pins=PINS,
    value_when_pressed=False,  # common wiring: pressed connects to GND
)

# ----------------------------
# Keymap
# ----------------------------
keyboard.keymap = [
    [
        # Copy: Ctrl + C
        KC.Macro(
            Press(KC.LCTRL),
            Tap(KC.C),
            Release(KC.LCTRL),
        ),

        # Paste: Ctrl + V
        KC.Macro(
            Press(KC.LCTRL),
            Tap(KC.V),
            Release(KC.LCTRL),
        ),

        # Undo: Ctrl + Z
        KC.Macro(
            Press(KC.LCTRL),
            Tap(KC.Z),
            Release(KC.LCTRL),
        ),

        # Snipping Tool: Win + Shift + S  (LGUI + LSHIFT + S)
        KC.Macro(
            Press(KC.LGUI),
            Press(KC.LSFT),
            Tap(KC.S),
            Release(KC.LSFT),
            Release(KC.LGUI),
        ),
    ]
]

# ----------------------------
# Encoder + OLED module
# ----------------------------
# We'll implement a KMK Module subclass that:
#  - polls the encoder pins in after_matrix_scan()
#  - adjusts a volume variable 0..100
#  - sends KC.VOLU / KC.VOLD taps to the host
#  - updates an SSD1306 display if available (else prints to serial)

try:
    import busio
    import adafruit_ssd1306
    SSD1306_AVAILABLE = True
except Exception:
    SSD1306_AVAILABLE = False

class EncoderDisplayModule(Module):
    def __init__(self, clk_pin, dt_pin, btn_pin=None,
                 i2c_sda=None, i2c_scl=None,
                 oled_addr=0x3C, oled_w=128, oled_h=32):
        super().__init__()
        # Encoder pins (digitalio)
        self.clk = digitalio.DigitalInOut(clk_pin)
        self.clk.direction = digitalio.Direction.INPUT
        self.clk.pull = digitalio.Pull.UP

        self.dt = digitalio.DigitalInOut(dt_pin)
        self.dt.direction = digitalio.Direction.INPUT
        self.dt.pull = digitalio.Pull.UP

        self.btn = None
        if btn_pin:
            self.btn = digitalio.DigitalInOut(btn_pin)
            self.btn.direction = digitalio.Direction.INPUT
            self.btn.pull = digitalio.Pull.UP

        # state for rotation detection
        self._last_clk = self.clk.value
        self._last_dt = self.dt.value

        # volume (0-100)
        self.volume = 50

        # OLED
        self.oled = None
        if SSD1306_AVAILABLE and i2c_sda and i2c_scl:
            try:
                i2c = busio.I2C(i2c_scl, i2c_sda)
                # Wait a moment for I2C to settle
                t0 = time.monotonic()
                while not i2c.try_lock() and (time.monotonic() - t0) < 0.5:
                    pass
                # instantiate SSD1306 (CircuitPython adafruit_ssd1306 style)
                self.oled = adafruit_ssd1306.SSD1306_I2C(oled_w, oled_h, i2c, addr=oled_addr)
                self.oled.fill(0)
                self.oled.show()
            except Exception as e:
                # If OLED fails, we'll fallback to serial prints
                self.oled = None

        # initial display update
        self._last_display_text = None
        self.update_display()

    def after_matrix_scan(self, keyboard):
        # Poll encoder - simple edge detect on CLK
        clk_val = self.clk.value
        dt_val = self.dt.value

        # detect rising edge on clk
        if clk_val != self._last_clk:
            # rotation happened
            if dt_val != clk_val:
                # clockwise
                self.volume = min(100, self.volume + 2)
                # Send volume up HID event
                try:
                    keyboard.tap_key(KC.VOLU)
                except Exception:
                    # fallback: try alternative key name
                    try:
                        keyboard.tap_key(KC.RAUD)
                    except Exception:
                        pass
            else:
                # counter-clockwise
                self.volume = max(0, self.volume - 2)
                try:
                    keyboard.tap_key(KC.VOLD)
                except Exception:
                    try:
                        keyboard.tap_key(KC.RAUD)
                    except Exception:
                        pass

            # Update display every change
            self.update_display()

        # store last states
        self._last_clk = clk_val
        self._last_dt = dt_val

        # optional: check button press on encoder and show mute toggle
        if self.btn:
            # active low button: pressed when value == False
            if not self.btn.value:
                # simple debounce - wait for release
                time.sleep(0.05)
                if not self.btn.value:
                    # toggle mute (send KC.MUTE)
                    keyboard.tap_key(KC.MUTE)
                    # optional: show 'Muted' text briefly
                    self.show_temporary("Muted", 0.8)

    def update_display(self):
        text = f"Volume: {self.volume}%"
        # Compose speaker icon (simple ASCII fallback)
        speaker = "🔊"
        display_text = f"{speaker} {text}"

        # If OLED available, draw to it (ssd1306 CircuitPython API)
        if self.oled:
            try:
                self.oled.fill(0)
                # small fonts; coordinates tuned for 128x32 or 128x64
                # text(x, y, color) - color=1 for white
                # Top-left icon (if font supports unicode it may render)
                # If unicode glyphs don't show, the user will see a box or blank.
                self.oled.text(speaker, 0, 0, 1)
                self.oled.text(text, 22, 0, 1)
                self.oled.show()
            except Exception:
                # fallback to serial print
                print(display_text)
        else:
            # no oled - print to serial console
            # avoid printing too often
            if display_text != self._last_display_text:
                print(display_text)
                self._last_display_text = display_text

    def show_temporary(self, msg, seconds=1.0):
        if self.oled:
            try:
                self.oled.fill(0)
                self.oled.text(msg, 0, 0, 1)
                self.oled.show()
                time.sleep(seconds)
                self.update_display()
            except Exception:
                print(msg)
        else:
            print(msg)

# append the module to keyboard
enc_module = EncoderDisplayModule(
    clk_pin=ENC_CLK_PIN,
    dt_pin=ENC_DT_PIN,
    btn_pin=ENC_BTN_PIN,
    i2c_sda=I2C_SDA_PIN,
    i2c_scl=I2C_SCL_PIN,
    oled_addr=I2C_OLED_ADDR,
    oled_w=OLED_WIDTH,
    oled_h=OLED_HEIGHT,
)
keyboard.modules.append(enc_module)

# small debounce setting
keyboard.debounce = 5

# ----------------------------
# Run
# ----------------------------
if __name__ == '__main__':
    keyboard.go()
