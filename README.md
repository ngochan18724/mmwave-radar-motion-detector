# 24GHz mmWave Radar Human Presence & Smart Control System

[![Platform](https://img.shields.io/badge/Platform-ESP32S-blue.svg)](https://www.espressif.com/)
[![Framework](https://img.shields.io/badge/Framework-Arduino%20%7C%20FreeRTOS-00979D.svg)](https://www.arduino.cc/)
[![Sensor](https://img.shields.io/badge/Sensor-DFRobot%20SEN0395%20(24GHz)-orange.svg)](https://wiki.dfrobot.com/mmWave_Radar_Human_Presence_Detection_SKU_SEN0395)
[![Protocol](https://img.shields.io/badge/Protocol-MQTT%20%7C%20UART-green.svg)](https://mqtt.org/)

An embedded IoT system integrating a **24 GHz mmWave Radar sensor (DFRobot SEN0395)** with an **ESP32S** microcontroller to detect both moving and stationary human presence, automate electrical load switching via a relay, and support real-time telemetry and remote control over **MQTT**.

> **Academic Project:** Introduction to Engineering (`PET00001`) — Faculty of Physics and Engineering Physics, VNUHCM - University of Science.

---

## Table of Contents
- [Overview & Key Features](#overview--key-features)
- [System Architecture](#system-architecture)
- [Hardware Components & Pinout](#hardware-components--pinout)
- [MQTT Communication Protocol](#mqtt-communication-protocol)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Demo & Prototype](#demo--prototype)
- [Future Improvements](#future-improvements)

---

## Overview & Key Features

Traditional PIR (Passive Infrared) motion sensors often fail when a person remains stationary (e.g., sitting, reading, or sleeping). This project leverages **24 GHz FMCW/CW millimeter-wave radar** technology to detect subtle micro-movements and static human presence with high reliability.

- **Static & Dynamic Presence Detection:** Accurately senses human presence within a configurable detection range (up to 9 m, $100^\circ \times 40^\circ$ beam angle) without being affected by ambient temperature or lighting.
- **Anti-Flicker Relay Control:** Implements configurable hold-time debouncing (`RELAY_HOLD_TIME_MS`) on `GPIO4` so connected lighting/appliances do not flicker during brief pauses in movement.
- **Event-Driven JSON Telemetry:** Publishes structured JSON messages over MQTT immediately upon presence state changes, supplemented by periodic heartbeat updates.
- **Remote Override & Control:** Subscribes to a control topic allowing users to remotely toggle onboard status indicators or manually override relay states.
- **Non-Blocking FreeRTOS Design:** Separates radar polling/control logic from asynchronous Wi-Fi and MQTT event handling with automatic reconnection timers.

---

## System Architecture

```mermaid
flowchart LR
    A[24GHz mmWave Radar<br/>SEN0395] -->|UART 115200 bps<br/>TX/RX| B[ESP32S MCU<br/>FreeRTOS Task]
    B -->|GPIO 4<br/>Digital Out| C[5V Relay Module]
    C -->|AC Switching| D[Electrical Load / Lamp]
    B <-->|Wi-Fi / MQTT<br/>JSON Telemetry & Cmds| E((MQTT Broker))
    E <-->|Publish / Subscribe| F[Mobile / Desktop Client]
```

---

## Hardware Components & Pinout

### Bill of Materials (BOM)
1. **Microcontroller:** NodeMCU-32S (ESP-WROOM-32S, Dual-Core Xtensa 32-bit LX6)
2. **Sensor:** DFRobot 24 GHz mmWave Human Presence Detection Sensor (`SEN0395`)
3. **Actuator:** 1-Channel 5V Optocoupler Relay Module (`SRD-05VDC-SL-C`)
4. **Power Supply:** 5V DC Regulated Power Supply & AC Lamp Load

### Wiring Connections

| SEN0395 Radar | ESP32S (NodeMCU-32S) | Signal / Function |
| :--- | :--- | :--- |
| `VCC` | `5V` | Power input (3.6V – 5V DC) |
| `GND` | `GND` | Common ground |
| `TX` | `GPIO 16 (RX2)` | UART sensor data output to MCU |
| `RX` | `GPIO 17 (TX2)` | UART configuration input from MCU |

| Peripheral | ESP32S (NodeMCU-32S) | Signal / Function |
| :--- | :--- | :--- |
| `Relay DC+` | `5V` | Relay module power |
| `Relay DC-` | `GND` | Common ground |
| `Relay IN` | `GPIO 4` | Active-HIGH switching control signal |
| `Onboard LED` | `GPIO 2` | Visual status / remote test indicator |

---

## MQTT Communication Protocol

### 1. Status Telemetry (Publish)
* **Topic:** `hcmus/iot/radar/status` *(configurable in `config.h`)*
* **Trigger:** Published immediately when human presence changes, or every `30s` as a heartbeat.
* **Payload Format (JSON):**
  ```json
  {
    "id": 14,
    "presence": true,
    "relay": true,
    "type": "event"
  }
  ```

### 2. Remote Control (Subscribe)
* **Topic:** `hcmus/iot/radar/control`
* **Supported Payloads:**
  * `toggleled` — Toggles the ESP32 onboard LED (`GPIO 2`) for connectivity verification.
  * `relay_on` — Manually energizes the relay (`GPIO 4` HIGH) and resets the hold timer.
  * `relay_off` — Manually turns off the relay (`GPIO 4` LOW).

---

## Project Structure

```text
mmwave-radar-motion-detector/
├── firmware/
│   ├── config.example.h         # Template for Wi-Fi, MQTT, GPIO, and radar range parameters
│   └── radar_mqtt_control.ino   # Main ESP32S firmware (FreeRTOS + UART + AsyncMQTT)
├── docs/
│   └── PET00001_mmWave_Radar_Report.pdf  # Detailed project report & hardware analysis
├── images/
│   ├── wiring_diagram.png       # Hardware interconnection schematic
│   └── prototype_demo.jpg       # Assembled hardware prototype in operation
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites
* **IDE:** Arduino IDE (v2.x) or PlatformIO with **ESP32 Board Support Package** installed.
* **Libraries:**
  * `DFRobot_mmWave_Radar`
  * `AsyncMqttClient`
  * `AsyncTCP`

### Setup & Flashing
1. **Clone the repository:**
   ```bash
   git clone https://github.com/ngochan18724/mmwave-radar-motion-detector.git
   cd mmwave-radar-motion-detector
   ```
2. **Configure credentials & parameters:**
   * Duplicate `firmware/config.example.h` and rename it to `firmware/config.h`.
   * Update `WIFI_SSID`, `WIFI_PASSWORD`, and `MQTT_SERVER` with your network details.
   * *(Optional)* Adjust `RADAR_MAX_RANGE` (in increments of `0.15 m`) and `RELAY_HOLD_TIME_MS`.
3. **Upload firmware:**
   * Open `firmware/radar_mqtt_control.ino` in Arduino IDE.
   * Select board **NodeMCU-32S** (or **ESP32 Dev Module**), set upload speed to `115200`, and click **Upload**.
4. **Monitor & Test:**
   * Open Serial Monitor at `115200` baud to verify Wi-Fi/MQTT connection logs.
   * Use any MQTT client (e.g., MQTTX, IoT MQTT Panel) to subscribe to `hcmus/iot/radar/status` and test commands on `hcmus/iot/radar/control`.

---

## Demo & Prototype

> *Tip: Save the wiring schematic and hardware prototype photos from the report into the `images/` folder to render them directly here.*

![Wiring Diagram](images/wiring_diagram.png)
![Hardware Prototype](images/prototype_demo.jpg)

---

## Future Improvements
- **Smart Dimming & Energy Metering:** Integrate PWM dimming or current sensing (e.g., ACS712 / PZEM-004T) to quantify energy savings.
- **TLS Security:** Migrate from plain MQTT (port `1883`) to MQTTS over TLS (port `8883`) for encrypted communication.
- **Custom PCB Enclosure:** Design a compact 2-layer PCB and 3D-printed ceiling/wall mount housing for real-world deployment.