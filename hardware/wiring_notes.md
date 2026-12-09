# Hardware & Circuital Setup — Team NEXORA

## Bill of Materials

- **Microcontroller:** Arduino Uno (ATmega328P)
- **Motor Driver:** L298N Dual H-Bridge Module
- **Chassis & Drive:** 2WD Differential Drive DC Geared Motors + Front Swivel Caster
- **Power Supply:** Rechargeable Li-ion / LiPo Battery Pack
- **Drawing Mechanism:** Vertical marker mount aligned near the drive axis

---

## Arduino Uno to L298N Pinout

| L298N Terminal | Arduino Uno Pin | Signal Type | Function |
| :--- | :---: | :---: | :--- |
| `ENA` | `D6` | PWM | Left motor speed control (`SPEED_LEFT = 85`) |
| `IN1` | `D2` | Digital OUT | Left motor direction control A |
| `IN2` | `D3` | Digital OUT | Left motor direction control B |
| `IN3` | `D4` | Digital OUT | Right motor direction control A |
| `IN4` | `D5` | Digital OUT | Right motor direction control B |
| `ENB` | `D9` | PWM | Right motor speed control (`SPEED_RIGHT = 95`) |
| `GND` | `GND` | Ground | Common logic & power ground reference |

### Motor Output Terminals
- **Left Motor:** Connected to `OUT1` and `OUT2`
- **Right Motor:** Connected to `OUT3` and `OUT4`
- *Polarity Check:* If a wheel spins backward during forward commands, swap its two leads at the L298N `OUT` screw terminal.

---

## Power Distribution & Grounding

1. **Motor Power (`12V` / `VMS`):** Connect the battery pack positive terminal to the L298N `12V` input screw terminal.
2. **Mandatory Common Ground:** Connect the battery negative terminal to the L298N `GND` terminal, and run a jumper wire from L298N `GND` to an Arduino Uno `GND` pin so PWM and direction signals share a stable reference.
3. **Arduino Logic Power:** With the L298N onboard `5V-EN` regulator jumper installed, the L298N `5V` terminal can supply regulated `5V` to the Arduino Uno `5V` pin (disconnect when flashing over USB, or power the Arduino separately via `VIN` / barrel jack).

---

## Mechanical & Arena Tuning Notes

- **Weight Distribution:** Position the battery pack slightly toward the rear drive axle to maximize tire grip and prevent the front caster wheel from catching on cloth wrinkles.
- **Marker Contact Pressure:** Allow the marker nib to rest lightly on the sheet rather than rigidly clamped downward so it draws continuous lines without snagging fabric during in-place 90° pivots (`TURN_KICK_PWM = 210` for `40 ms`, followed by `TURN_SPEED = 155`).
