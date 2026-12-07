# mmWave Radar Motion & Presence Detection System

Academic project (PET00001 – HCMUS) building a human motion and presence detection model using a 24 GHz mmWave radar sensor (SEN0395) and an ESP32S microcontroller, with relay load switching and MQTT messaging.

## Hardware & Software
- **Sensor:** 24 GHz mmWave Radar (SEN0395, FMCW/CW, UART 115200 bps)
- **MCU:** ESP32S (ESP-WROOM-32S)
- **Actuator:** 5V Relay Module (GPIO4)
- **Frameworks / Protocols:** Arduino, FreeRTOS, MQTT (Publish/Subscribe)

## Wiring Overview
- SEN0395 `TX` / `RX` <-> ESP32S `Pin 16` / `Pin 17` (Serial2)
- SEN0395 `VCC` / `GND` <-> `5V` / `GND`
- Relay control input <-> ESP32S `GPIO4`