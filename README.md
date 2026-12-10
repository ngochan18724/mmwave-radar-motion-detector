# 24GHz mmWave Radar Human Presence & Smart Control System

[![Simulator & CI](https://github.com/ngochan18724/mmwave-radar-motion-detector/actions/workflows/run_simulator.yml/badge.svg)](https://github.com/ngochan18724/mmwave-radar-motion-detector/actions/workflows/run_simulator.yml)
[![Platform](https://img.shields.io/badge/Platform-ESP32S-blue.svg)](https://www.espressif.com/)
[![Framework](https://img.shields.io/badge/Framework-Arduino%20%7C%20FreeRTOS-00979D.svg)](https://www.arduino.cc/)
[![Sensor](https://img.shields.io/badge/Sensor-DFRobot%20SEN0395%20(24GHz)-orange.svg)](https://wiki.dfrobot.com/mmWave_Radar_Human_Presence_Detection_SKU_SEN0395)
[![Protocol](https://img.shields.io/badge/Protocol-MQTT%20%7C%20UART-green.svg)](https://mqtt.org/)

An embedded IoT indoor presence detection and smart lighting automation system integrating a **24 GHz mmWave Radar sensor (DFRobot SEN0395)** with an **ESP32S** microcontroller to detect both moving and stationary human presence, automate electrical load switching via a relay, and support real-time telemetry, remote control over **MQTT**, software-defined simulation, and automated CI testing.

> **Academic Project:** Introduction to Engineering (`PET00001`) — Faculty of Physics and Engineering Physics, VNUHCM - University of Science.

---

## Table of Contents
- [1. Overview & Key Features](#1-overview--key-features)
- [2. System Architecture](#2-system-architecture)
- [3. Anti-Flicker & Noise Handling Logic](#3-anti-flicker--noise-handling-logic)
- [4. Hardware Components & Pinout](#4-hardware-components--pinout)
- [5. MQTT Communication Protocol](#5-mqtt-communication-protocol)
- [6. Project Structure](#6-project-structure)
- [7. Getting Started (Hardware & Software Simulation)](#7-getting-started-hardware--software-simulation)
- [8. Demo & Prototype](#8-demo--prototype)
- [9. Validation Scope & Engineering Limitations](#9-validation-scope--engineering-limitations)
- [10. Future Improvements](#10-future-improvements)

---

## 1. Overview & Key Features

Traditional PIR (Passive Infrared) motion sensors often fail when a person remains stationary (e.g., sitting, reading, or sleeping). This project leverages **24 GHz millimeter-wave radar** technology to detect subtle micro-movements and static human presence, paired with edge hold-time logic and a Python simulator/test suite so key behaviors can be verified even without physical hardware on hand.

- **Static & Dynamic Presence Detection:** Senses human presence within a configurable detection range (up to 9 m, $100^\circ \times 40^\circ$ beam angle) without relying on ambient light or thermal contrast alone.
- **Anti-Flicker Relay Control:** Implements configurable hold-time debouncing (`RELAY_HOLD_TIME_MS` in firmware / `RELAY_HOLD_TIME_SEC` in simulator) on `GPIO 4` so connected lighting/appliances do not flicker during brief signal dropouts.
- **Event-Driven JSON Telemetry:** Publishes structured JSON messages over MQTT immediately upon presence/control state changes, supplemented by periodic heartbeat updates in firmware.
- **Remote Override & Control:** Subscribes to a control topic allowing users to toggle onboard status indicators or manually override relay states (`relay_on`, `relay_off`, `auto`, `toggleled`).
- **Software-Defined Simulation & CI:** Includes a Python MQTT simulator (`simulator/esp32_radar_sim.py`), `pytest` unit tests (`tests/test_mqtt_payload.py`), and a GitHub Actions workflow (`.github/workflows/run_simulator.yml`).

---

## 2. System Architecture

The system decouples sensing, edge debounce control, and remote MQTT telemetry so the lighting load responds immediately to human presence while remaining resilient to transient micro-motion dropouts.

```mermaid
flowchart LR
    subgraph Edge ["Edge Node (ESP32S / Python Digital Twin)"]
        A[24GHz mmWave Radar<br/>SEN0395] -->|UART 115200 bps<br/>TX/RX| B(Presence Parser &<br/>Noise Scenario Engine)
        B --> C{RelayHoldController<br/>Hold-Time Debouncer}
        C -->|GPIO 4 Active-HIGH| D[5V Relay Module /<br/>AC Lighting Load]
        C -->|GPIO 2| E[Onboard Status LED]
    end

    C <-->|Wi-Fi / MQTT QoS 1| F((MQTT Broker))
    F <-->|JSON Telemetry & Control| G[Remote Client &<br/>GitHub Actions CI]
```

---

## 3. Anti-Flicker & Noise Handling Logic

24 GHz mmWave sensors detect subtle micro-motions (such as breathing), but real-world deployments face brief signal dropouts when a person sits completely still (`micro_motion_dropout`) or spurious triggers from ceiling fans/curtains (`fan_interference`).

### Control State Machine

```mermaid
stateDiagram-v2
    [*] --> Idle_Off : System Boot (Relay OFF)
    Idle_Off --> Active_On : Presence == True / Start Hold Timer
    Active_On --> Active_On : Presence == True / Refresh Hold Timer
    Active_On --> Hold_Delay : Presence == False (Dropout or Exit)
    Hold_Delay --> Active_On : Presence == True before Timeout
    Hold_Delay --> Idle_Off : Elapsed >= Hold Time
    Active_On --> Manual_Override : MQTT cmd (relay_on / relay_off)
    Hold_Delay --> Manual_Override : MQTT cmd (relay_on / relay_off)
    Idle_Off --> Manual_Override : MQTT cmd (relay_on / relay_off)
    Manual_Override --> Idle_Off : MQTT cmd (auto)
```

### Hold-Time Debouncing Behavior

```mermaid
sequenceDiagram
    participant Radar as SEN0395 Radar
    participant Ctrl as RelayHoldController (4s Hold)
    participant Relay as Lighting Relay (GPIO 4)

    Radar->>Ctrl: presence = true (t = 0.0s)
    Ctrl->>Relay: Turn ON (relay = true)
    Note over Radar,Ctrl: Person sits still -> brief micro-motion dropout
    Radar->>Ctrl: presence = false (t = 1.5s)
    Ctrl-->>Relay: Keep ON (1.5s < 4.0s hold window)
    Radar->>Ctrl: presence = true (t = 2.5s)
    Ctrl-->>Relay: Keep ON & reset timer
    Note over Radar,Ctrl: Person leaves room
    Radar->>Ctrl: presence = false (t = 5.0s)
    Ctrl-->>Relay: Keep ON until t = 9.0s
    Ctrl->>Relay: Turn OFF (t = 9.0s >= 4.0s elapsed)
```

---

## 4. Hardware Components & Pinout

### Bill of Materials (BOM)
1. **Microcontroller:** NodeMCU-32S (ESP-WROOM-32S, Dual-Core Xtensa 32-bit LX6)
2. **Sensor:** DFRobot 24 GHz mmWave Human Presence Detection Sensor (`SEN0395`)
3. **Actuator:** 1-Channel 5V Optocoupler Relay Module (`SRD-05VDC-SL-C`)
4. **Power Supply:** 5V DC Regulated Power Supply & AC Lamp Load

### Wiring Connections

| SEN0395 Radar Pin | ESP32S Pin | Function |
| :--- | :--- | :--- |
| `VCC` | `5V` | Power Supply (3.6V – 5V DC) |
| `GND` | `GND` | Common Ground |
| `TX` | `GPIO 16 (RX2)` | UART Data Transmit (Radar -> MCU) |
| `RX` | `GPIO 17 (TX2)` | UART Configuration Receive (MCU -> Radar) |

| Peripheral | ESP32S Pin | Function |
| :--- | :--- | :--- |
| `Relay DC+` | `5V` | Relay module power |
| `Relay DC-` | `GND` | Common ground |
| `Relay IN` | `GPIO 4` | Active-HIGH AC Load Switching |
| `Onboard LED` | `GPIO 2` | Remote Indicator / Diagnostic Output |

---

## 5. MQTT Communication Protocol

### 1. Status Telemetry (Publish)
- **Topic:** `hcmus/iot/radar/status` *(configurable in `config.h` or `MQTT_TOPIC_STATUS`)*
- **Trigger:** Published on presence/state updates with `QoS 1` (and periodic heartbeat updates in firmware).
- **Payload Format (JSON):**
  ```json
  {
    "id": 2,
    "presence": false,
    "relay": true,
    "type": "simulated_event",
    "signal_quality": "micro_motion_dropout"
  }
  ```

### 2. Remote Control (Subscribe)
- **Topic:** `hcmus/iot/radar/control` *(configurable via `MQTT_TOPIC_CONTROL`)*
- **Supported Payloads:**
  - `toggleled` — Toggles the ESP32 onboard LED (`GPIO 2`) for connectivity verification.
  - `relay_on` — Forces manual relay ON (`GPIO 4` HIGH) and overrides automatic radar switching.
  - `relay_off` — Forces manual relay OFF (`GPIO 4` LOW) and overrides automatic radar switching.
  - `auto` — Releases manual override and returns control to radar + hold-time logic.

---

## 6. Project Structure

```text
mmwave-radar-motion-detector/
├── .github/
│   └── workflows/
│       └── run_simulator.yml          # Automated pytest + simulator workflow
├── docs/
│   └── PET00001_mmWave_Radar_Report.pdf
├── firmware/
│   ├── config.example.h               # Template for Wi-Fi, MQTT, GPIO, and radar parameters
│   └── radar_mqtt_control.ino         # Main ESP32S firmware
├── images/
│   ├── wiring_diagram.png             # Hardware interconnection schematic
│   └── prototype_demo.jpg             # Assembled hardware prototype in operation
├── simulator/
│   └── esp32_radar_sim.py             # Python MQTT radar & relay hold-time simulator
├── tests/
│   └── test_mqtt_payload.py           # Pytest unit tests for payload & hold-time logic
├── .gitignore
└── README.md
```

---

## 7. Getting Started (Hardware & Software Simulation)

### Option A: Run Without Hardware (Python Simulator & `pytest`)

```bash
pip install paho-mqtt pytest
pytest -v tests/test_mqtt_payload.py
SIM_SCENARIO=mixed SIM_MAX_MESSAGES=5 python simulator/esp32_radar_sim.py
```

Supported `SIM_SCENARIO` modes: `normal`, `fan_interference`, `dropout_jitter`, and `mixed`. You can also trigger or inspect runs directly on GitHub via **Actions -> Run mmWave Radar MQTT Simulator**.

### Option B: Flash Physical Hardware (ESP32S)
1. **Prerequisites:** Install **Arduino IDE (v2.x)** or **PlatformIO** with the **ESP32 Board Support Package** and libraries: `DFRobot_mmWave_Radar`, `AsyncMqttClient`, and `AsyncTCP`.
2. **Clone & Configure:**
   ```bash
   git clone [https://github.com/ngochan18724/mmwave-radar-motion-detector.git](https://github.com/ngochan18724/mmwave-radar-motion-detector.git)
   cd mmwave-radar-motion-detector
   ```
   Copy `firmware/config.example.h` to `firmware/config.h` and set `WIFI_SSID`, `WIFI_PASSWORD`, `MQTT_SERVER`, `RADAR_MAX_RANGE`, and `RELAY_HOLD_TIME_MS`.
3. **Upload & Monitor:** Open `firmware/radar_mqtt_control.ino`, select **NodeMCU-32S** (or **ESP32 Dev Module**) at `115200` baud, upload, and monitor telemetry/control topics using an MQTT client.

---

## 8. Demo & Prototype

| Wiring Schematic | Working Hardware Prototype |
| :---: | :---: |
| ![Wiring Diagram](images/wiring_diagram.png) | ![Hardware Prototype](images/prototype_demo.jpg) |

---

## 9. Validation Scope & Engineering Limitations

To maintain clear engineering traceability between physical prototyping and software simulation:
- **Hardware-Verified:** Physical wiring, UART communication between SEN0395 and ESP32S, relay load switching, and MQTT broker connectivity were validated on the assembled prototype.
- **Software-Simulated:** The Python digital twin (`simulator/esp32_radar_sim.py`) and `pytest` suite verify JSON payload contracts, command normalization, and `RelayHoldController` hold-time behavior under synthetic noise patterns (`micro_motion_dropout`, `fan_interference`). Software simulation does not model physical 24 GHz RF multipath reflections, room geometry, or sensor cross-section physics.

---

## 10. Future Improvements
- **Smart Dimming & Energy Metering:** Integrate PWM dimming or current sensing (e.g., ACS712 / PZEM-004T) to quantify energy savings.
- **TLS Security:** Migrate from plain MQTT (port `1883`) to MQTTS over TLS (port `8883`) with token/credential authentication.
- **Custom PCB Enclosure:** Design a compact 2-layer PCB and 3D-printed ceiling/wall mount housing for real-world deployment.
