# Chrome Strokes — Autonomous ArUco Path-Tracing Robot (Team NEXORA)

**1st Place Winner — Chrome Strokes | Avishkar, MNNIT Allahabad**

An autonomous, vision-guided 2WD differential-drive robot built to decode an input pattern of connected **ArUco markers**, extract exact turn sequences and real-world segment lengths, and physically trace the geometry onto a cloth arena using an onboard marker.

---

## Visual Pipeline

| 1. Input Pattern | 2. OpenCV Solved Topology | 3. Winning Arena Trace |
| :---: | :---: | :---: |
| ![Input Pattern](assets/input_pattern.png) | ![Solved Overlay](assets/solved_overlay.png) | ![Arena Result](assets/arena_result.jpg) |

*(Upload your three images into the `assets/` folder with these filenames so they render automatically above.)*

---

## How It Works

1. **ArUco & Topology Detection (`vision/aruco_path_solver.py`):**
   - Detects ArUco markers and computes each marker's centroid and bounding polygon.
   - Masks out the marker squares to isolate connecting line segments (`-` and `|`) and builds a 4-way orthogonal graph.
   - Runs Dijkstra's shortest-path algorithm from the start marker to the end marker.
2. **Pixel-to-Centimeter Scaling & Turn Extraction:**
   - Renders 1-pixel center-to-center segments (`cv2.line` + `cv2.countNonZero`) and multiplies pixel counts by `SCALE_CM_PER_PIXEL` to obtain physical distances in centimeters.
   - Computes cross/dot products across consecutive node vectors to generate navigation primitives (`S`, `SF`, `R`, `L`, `SB`, `F`).
3. **UART Serial Execution (`firmware/serial_path_follower/`):**
   - Streams `CMD:DIST_CM` pairs over 9600 baud UART (e.g., `S:20.6,R:20.5,L:20.6,F:0.0`) to the Arduino Uno, followed by a startup countdown allowing safe USB disconnection for untethered runs.

---

## Hardware & Pinout

- **Microcontroller:** Arduino Uno
- **Motor Driver:** L298N Dual H-Bridge
- **Actuation:** 2WD Differential Drive + Caster Wheel + Rear/Top Marker Mount

| L298N Pin | Arduino Uno Pin | Function |
| :--- | :---: | :--- |
| `ENA` | `D6` (PWM) | Left motor speed control |
| `IN1` | `D2` | Left motor direction A |
| `IN2` | `D3` | Left motor direction B |
| `IN3` | `D4` | Right motor direction A |
| `IN4` | `D5` | Right motor direction B |
| `ENB` | `D9` (PWM) | Right motor speed control |

---

## Real-World Arena Calibration

Deploying on a **wrinkled cloth arena** introduced significant rolling resistance and static pivot friction compared to a smooth floor. Key firmware calibrations used in the winning run:

- **Asymmetric Straight-Line PWM Trim:** `SPEED_LEFT = 85`, `SPEED_RIGHT = 95` (+10 PWM compensation to eliminate rightward mechanical drift).
- **High-Torque Kickstart Pivots:** Each 90° and 180° turn opens with a `40 ms` pulse at `TURN_KICK_PWM = 210` to break static tire and caster friction over fabric creases before cruising at `TURN_SPEED = 155`.
- **Cloth Distance & Angle Constants:**
  - `MS_PER_CM = 31.5`
  - `TURN_LEFT_90_MS = 510` | `TURN_RIGHT_90_MS = 515` | `TURN_180_MS = 980`

---

## Quick Start

### 1. Flash the Arduino Firmware
1. Open `firmware/serial_path_follower/serial_path_follower.ino` in the Arduino IDE.
2. Select **Board:** `Arduino Uno` and your COM port, then click **Upload**.

### 2. Run the OpenCV Path Solver
```bash
pip install -r requirements.txt
python vision/aruco_path_solver.py assets/input_pattern.png
```
Set `SEND_OVER_SERIAL = True` and update `SERIAL_PORT` in `aruco_path_solver.py` to stream the solved path directly to the robot.

---

## Team NEXORA

- **Software & Circuital:** [Om GUPTA](https://github.com/omgupta63)
- **Teammates:** Shivang Gupta, Anay Srivastava, Sarthak Malik

*Built for **Chrome Strokes** at **Avishkar**, MNNIT Allahabad.*
