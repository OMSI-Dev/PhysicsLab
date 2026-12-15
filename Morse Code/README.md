# Telegraph station for OMSI's Physics Lab

## Summary of interactives
The `morse code` project emulates an analog system with a digital system. 

Two identical telegraph stations are present; two circuit boards, firmware copies, speaker systems, LED domes, etc. 

## Objectives of interactives
Two stations will each host a telegraph input. A station will trigger its' opposing station's output components: an LED dome and speaker. 

The LED dome will output high-resolution fades to emulate an old incadescent light bulb. 

## Checkpoints
1. Read inbound short & long analog signals from the opposing button
2. Output short & long sine-wave audio to the `PT8211`, depending on the received input
3. Output short & long visual pulses on the LED dome, depending on the recieved input
4. Emulate comunication between two systems: activate light and sound of opposite system from a local system.

# Hardware Assembly

**LED domes**
LED domes are internally illuminated by the module [Z-G4-9WW](https://www.digikey.com/en/products/detail/jkl-components-corp/Z-G4-9WW/22677423), G-4 TWO-PIN 12V-24VDC WARM. 

An onboard N-channel mosfet drives the LED's PWM pulses, controlled by Pin 3 on the `Teensy 4.0` controller. 

**Telegraph Inputs**
The telegraph inputs are 12V manual momentary contact switches.

The telegraph works in a series of resistors to bring the logic level voltage down to 3.3V, which can be read by the `Teensy 4.0`. 

```
12V -> 560 Ω -> Pin 14 of Teensy 4.0 -> 220 Ω -> GND
                                          |
                                          V
                                         GND
```

**PT8211 and the Teensy 4.0**
A `PT8211` audio shield [from PJRC](https://www.pjrc.com/store/pt8211_kit.html) is mounted on a `Teensy 4.0`, hosted on a custom circuit board.

PRJC's original `PT8211` shield design is for the `Teensy 3.x` footprint. The `Teensy 4.0` is used in this project to fit this requirement. 

Physical modifications are needed if a `Teensy 4.1` board is used. 

### Assembling the PT8211 shield
PRJC's `PT8211 T4` variation is used for  `morse code`. 

Refer to [this guide](https://www.pjrc.com/store/pt8211_kit.html), and ensure the `T4` variation is used. 

***
**Note:** Information below will become outdated! Modifications needed to the circuit board:

- Direct-routed 500 Ohm resistor to signal out

- Jumper header for telegraph A/B designation 

- GND and 3.3V connected to Teensy 

- Labels on Phoenix Connector terminals 

- Rereouted signal in/out to pins 14 and 15

Modifications needed to the firmware:

- Self-identifying telegraph A/B 

- New pinouts for telegraph A/B

```
if i am telegraph A, I recieve via pin 14, and transmit via pin 15

if i am telegraph B, I recieve via pin 15, and tranmit via pin 14
```

***

# Component Specifications

Referencing documentation found in `/Manufacturing`: `V1_Teensy 4.0 - Main Controller PCB.pdf` & `V1_Teensy 4.0 - Main Controller Schematic.pdf`

**Custom circuit board components**
    (*)= mounted, not soldered on

```
    a) (*) Teensy 4.0 w/ PT8211 header to amp 
    b) (X1) terminal for LED output 
        - (R5) 10K resistor
        - (Q5) N-Channel mosfet
    c) (X2) terminal for 12V 
        - (C1) 10uF capacitor 
        - (D2) RED LED 
        - (R1) 500 Ohm resistor
        - (Q2) P-Channel mosfet
    d) (X3) terminal for 5V 
        - (C2) 10uF capacitor to 3.3V
        - (C3) 100nF capacitor to 5V
        - (D3) Red LED
        - (R4) 150 Ohm resistor 
        - (Q3) P-Channel mosfet
        - (CR1) 3.3V contage regulator
    e) (X4) Terminal for button output connection 
        - (D4) Green LED 
        - (R6) 10K Ohm resistor to 3.3V
        - (R7) 150 Ohm resistor 
        - (Q6) P-Channel mosfet
    c) (J1) terminal for button input/output line
        - (J2) JST connection 
        - (J3) JST connection
```
    
2. Audio output parts:
```
    a) ZK-502T amplifier to speaker
    b) speaker
    c) 24V 5A power supply
```

3. Interactives:
```
    a) 2x buttons
    b) 2x LED fixtures
```

# Circuit Pinout

Teensy 4.0 telegraph interface board. Transcribed from the schematic (single page).

---

## 1. Power

| Rail | Source | Protection | Notes |
|------|--------|-----------|-------|
| 12 V | Terminal `X2` (3-pin) | P-MOSFET reverse-voltage protection (`Q2`, TSM7P06CP) | 10 µF bulk cap (`C1`); indicator LED `D2` + `R1` (~680 Ω?) |
| 5 V | Terminal `X3` (Phoenix 5.00 mm, 2-pin) | P-MOSFET reverse-voltage protection (`Q3`, TSM7P06CP) | 100 nF cap (`C3`); red LED `D3` + `R4` 150 Ω |
| 3.3 V | LDO from 5 V | Fed from the protected 5 V rail | 10 µF output cap (`C2`) |

### Power connectors

| Ref | Pin | Net |
|-----|-----|-----|
| `X3` | 1 | 5V |
| `X3` | 2 | GND |
| `X2` | 1–3 | 12V |

### 3.3 V regulator pins

| Pin | Net |
|-----|-----|
| VIN | 5V (protected) |
| ADJ/GND | GND |
| VOUT, VOUT_2, VOUT_3, VOUT_4 | 3.3V |
| NC, NC_2 | Not connected |

---

## 2. Teensy 4.0 Pin Map

### Used

| Teensy Pin | Function (per symbol) | Net | Direction | Connects To |
|-----------:|-----------------------|-----|-----------|-------------|
| 14 | A0 / TX3 / S/PDIF_IN | `DATA_IN` | Input | Voltage divider (R2/R3) from `DATA_CHANNEL` |
| 3 | LRCLK2 | `LED_DATA` | Output | Gate of `Q5` (LED dome driver) |
| VIN / 3V3 | Supply | 3.3V | Power in | 3.3 V rail (? see notes) |
| GND1–3 | Ground | GND | Power | Ground |

### Unused

0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23. USB (D+, D−), 5V, VBAT, ON/OFF, PROGRAM are not used.

---

## 3. Inputs & Outputs

### LED dome output

| Item | Detail |
|------|--------|
| Connector | Phoenix 5.00 mm, 2-pin |
| Driver | `Q5`, low-side N-MOSFET (marked 316 mA / 60 V / 1.6 Ω) |
| Gate drive | `LED_DATA` (Teensy pin 3) via `R5` |
| Load path | `LED_OUT` → load → 12 V (? see notes) |

| Pin | Net |
|-----|-----|
| 1 | 12V (?) |
| 2 | `LED_OUT` (switched to GND by `Q5`) |

### Telegraph button output

| Item | Detail |
|------|--------|
| Connector | Phoenix 5.00 mm, 2-pin |
| Indicator | Green LED + `R7` (~500 Ω) to GND |
| Signal net | `TELE_OUT` |

| Pin | Net |
|-----|-----|
| 1 | `TELE_OUT` |
| 2 | GND |

---

## 4. Ethernet / Channel Terminals

### `J1`: RJ45 (8-pin)

| Pin | Net |
|----:|-----|
| 1 | `CH2(1)` |
| 2 | `CH2(2)` |
| 3 | `CH1(2)` |
| 4 | `CH1` |
| 5 | `GND` (?) |
| 6 | `CH2` (?) |
| 7 | `CH1(2)` (?) |
| 8 | `CH1(1)` |

### `J2`: Channel 1 (3-pin)

| Pin | Net |
|----:|-----|
| 1 | `CH1(2)` |
| 2 | `CH1` |
| 3 | `CH1(1)` |

### `J3`: Channel 2 (3-pin)

| Pin | Net |
|----:|-----|
| 1 | `CH2(2)` |
| 2 | `CH2` |
| 3 | `CH2(1)` |

### `J4`: Misc (2-pin)

| Pin | Net |
|----:|-----|
| 1 | `GND` |
| 2 | `MISC(1)` |

### `J5`: Transmit jumper (3-pin, JST)

Selects which channel the telegraph transmit signal drives.

| Pin | Net |
|----:|-----|
| 1 | `CH1` |
| 2 | `TELE_OUT` |
| 3 | `CH2` |

Jumper `1–2` = transmit on CH1 (A/B designation). Jumper `2–3` = transmit on CH2. 

---

## 5. Receive Path

Receive designation is set by which bridge resistor is populated.

```
CH2 ──[R6]──┐
            ├── DATA_CHANNEL ──[R2]──┬── DATA_IN ──► Teensy pin 14
CH1 ──[R8]──┘                        │
                                    [R3]
                                     │
                                    GND
```

| Ref | Function | Value |
|-----|----------|-------|
| `R6` | Bridge CH2 → `DATA_CHANNEL` | not legible |
| `R8` | Bridge CH1 → `DATA_CHANNEL` | not legible |
| `R2` | Divider, upper leg | not legible |
| `R3` | Divider, lower leg | not legible |

---

## 6. Other

- Five round pads/holes (labeled `PE1`–`PE5`), each tied to GND for mounting

---


# Notes for future development

from autumn: I tested both systems on one shared power supply. On final install, each system had its' separate power supply. A `GND` connection is not shared on board-to-board, which may have caused some transmission issues that needed to be corrected in the second iteration of the PCB design.


