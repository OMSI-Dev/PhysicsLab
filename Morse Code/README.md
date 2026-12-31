# Telegraph AV Controller (ver 2)

## Power Distribution
### 5V Supply (to 3.3V) 

```
Power Decoupling
1. 5V -> 100nF (C3) -> GND
2. 3.3V -> 10uF (C2) -> GND
```

```
Reverse-Polarity Protection
1. 5V VIN -> TSM7P06CP PCH Mosfet -> 5V -> 3.3V Regulator
2. VIN GND -> GND
```

```
5V Power Indicator
1. 5V -> 150Ω -> RED LED -> GND
```

### 12V Supply
```
Power Decoupling
1. 12V -> 10uF (C1) -> GND
```

```
Reverse-Polarity Protection
1. 12V VIN -> TSM7P06CP PCH Mosfet -> 12V 
2. VIN GND -> GND
```

```
12V Power Indicator
1. 12V -> 500Ω (R1) -> RED LED -> GND
```

## Input & Output: Components
### OUTPUT: LED Dome
```
2-PIN Phoenix Terminal (X1)
[X1-2] -> 12V
[X1-1] -> LED OUT -> PQFN N-Mosfet (Drain)

PQFN N-Mosfet (Gate)   <- LED_DATA (Teensy Pin 3)
PQFN N-Mosfet (Drain)  <- [X1-1]
PQFN N-Mosfet (Source) -> GND
```

### INPUT: 12V Telegraph key
```
4-PIN Phoenix Terminal (X4)
[X4-2] -> TELE_OUT (key positive lead, fed 12V from C1, see Hardwired Connections)
[X4-1] -> GND
```
```
Telegraph Input Indicator
TELE_OUT -> 500Ω (R7) -> GREEN LED -> GND
```

## Controller: Teensy 4.0 
```
3.3V -> 3.3V
Pin 14 -> DATA_IN
Pin 3 -> LED_DATA
GND -> GND
```
```
PT2811 Audio Hat (Mounted) -> Audio Amp -> Speaker
```

## Input & Output: Connection to & from Ethernet

### Terminals
```
[J1] RJ45 Ethernet Port: Input/Output Terminal
7- CH2(1)
5- CH2(2)
3- CH1(2)
1- CH1(2)
8- CH2
6- GND
4- MISC(1)
2- CH1(1)
```
```
[J2] Input/Output signal: Channel 1
3- CH1(2)
2- CH1
1- CH1(1)
```
```
[J3] Input/Output signal: Channel 2
3- CH2(2)
2- CH2
1- CH2(1)
```
```
[J4] Misc Connections
2- GND
1- MISC(1)
```
```
[J5] "TRANSMITTING AS:" (JST jumper for Telegraph A/B Designation)
3- CH1
2- TELE_OUT
1- CH2
```

### Signal Junctures
```
"RECIEVING AS:" (Bridged resistor for Telegraph A/B Designation)
CH2 -> R6 -> DATA_CHANNEL
CH1 -> R8 -> DATA_CHANNEL
```

```
Voltage Divider (Between telegraph input & Teensy data in)
DATA_CHANNEL-> 560Ω (R2) -> DATA_IN -> 220Ω -> GND
```

# Hardwired Connections
*...Oopsies!*

```
C1 [Positive] -> Resistor Pair [100Ω + 100Ω]*

*Resistor Pair Leg [1] -> C1
*Resistor Pair Leg [2] -> 12V Telegraph Key Positive Lead [X4-2]
```

# PARTS LIST

### SMD (Surface-mounted)
[TSM7P06CP PCH Mosfet](https://www.digikey.com/en/products/detail/taiwan-semiconductor-corporation/TSM7P06CP-ROG/7360568)

Red LED Indicator

Green LED Indicator

### THT (Through-hole)

#### Capacitors

C1 10uF

C2 10uF

C3 100nF

#### Resistors

R1 500Ω

R2 560Ω

R3 N/A (jumper)

R4 150Ω

R5 10KΩ

R6 N/A (jumper)

R7 500Ω

# Microcontroller

Teensy 4.0

[PT28211 Audio Hat](https://www.pjrc.com/teensy/gui/index.html)