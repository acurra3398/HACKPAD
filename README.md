# Alex's HackPad

This is a 4 key macropad with 2 LED indicators, an oled screen, and a rotary encoder.

## Features:
- Plastic Case
- Ctrl-C Macro
- Ctrl - V Macro
- GUI+Shift+S Macro (Screenshot)
- Ctrl - Z Macro
- Screen to indicate volume & other quick details!
- Rotary Encoder to change the volume
## CAD Model:
Everything fits together using 4 3m screws.

<img src=assets/cad.png alt="Schematic" width="500"/>

Made in Onshape!


## PCB
Here's my PCB! It was made in KiCad. The silkscreen was imported from Hack Club's Brand Assets!

Schematic
<img src=assets/schematic.png alt="Schematic" width="300"/>

PCB
<img src=assets/pcb.png alt="Schematic" width="300"/>

## Firmware Overview
This hackpad uses KMK firmware for everything. 

- the rotary encoder changes volume. press to mute
- The 4 keys currently act as macros.
- The OLED is a volume display!

## BOM:
Here should be everything to make this hackpad

- 4x Cherry MX Switches
- 4x DSA Keycaps
- 4X M3x12mm SHCS Bolts
- 2x WS2812B LEDs
- 1x 0.91" 128x32 OLED Display
- 1x EC11 Rotary Encoder
- 1x XIAO RP2040
- 1x Case (2 printed parts)