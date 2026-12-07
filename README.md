# 24GHz mmWave Radar Human Presence & Smart Control System

An embedded IoT system built with a **24 GHz mmWave Radar sensor (DFRobot SEN0395)** and an **ESP32S** microcontroller to detect both moving and stationary human presence, automate AC load switching via a relay, and provide remote monitoring/control over **MQTT**.

> *Academic Project – Introduction to Engineering (PET00001), Faculty of Physics and Engineering Physics, VNUHCM - University of Science.*

---

## Key Features
- **Static & Dynamic Presence Detection:** Uses 24 GHz FMCW/CW millimeter-wave radar (SEN0395) to detect subtle human presence even when stationary, overcoming limitations of traditional PIR sensors.
- **Anti-Flicker Relay Control:** Implements configurable hold-time debouncing (`RELAY_HOLD_TIME_MS`) on GPIO4 to prevent rapid relay switching.
- **Event-Driven MQTT Telemetry:** Publishes structured JSON status payloads on state changes with periodic heartbeats, and supports remote control commands (`toggleled`, `relay_on`, `relay_off`).
- **Non-Blocking Architecture:** Uses FreeRTOS tasks and hardware timers for automatic Wi-Fi and MQTT reconnection.

## Hardware & Wiring

| SEN0395 Radar Pin | ESP32S Pin | Description |
| :--- | :--- | :--- |
| `VCC` | `5V` | Power supply (3.6V – 5V) |
| `GND` | `GND` | Common ground |
| `TX` | `GPIO 16 (RX2)` | UART data from radar to ESP32S |
| `RX` | `GPIO 17 (TX2)` | UART configuration from ESP32S to radar |

| Peripheral | ESP32S Pin | Description |
| :--- | :--- | :--- |
| `5V Relay IN` | `GPIO 4` | Active-HIGH load switching control |
| `Onboard LED` | `GPIO 2` | Remote status indicator |

## Project Structure
```text
mmwave-radar-motion-detector/
├── firmware/
│   ├── config.example.h         # Template for Wi-Fi, MQTT, and pin settings
│   └── radar_mqtt_control.ino   # FreeRTOS + MQTT firmware for ESP32S
├── docs/
│   └── PET00001_mmWave_Radar_Report.pdf
├── images/                      # Wiring diagrams & hardware prototype photos
└── README.md

## Quick Start 
Install required libraries in Arduino IDE / PlatformIO:

DFRobot_mmWave_Radar

AsyncMqttClient & AsyncTCP

Copy firmware/config.example.h to firmware/config.h and fill in your Wi-Fi credentials and MQTT broker details.

Flash firmware/radar_mqtt_control.ino to your ESP32S (NodeMCU-32S) board at 115200 baud.