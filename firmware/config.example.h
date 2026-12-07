#ifndef CONFIG_H
#define CONFIG_H

// --- Wi-Fi Configuration ---
#define WIFI_SSID           "YOUR_WIFI_SSID"
#define WIFI_PASSWORD       "YOUR_WIFI_PASSWORD"

// --- MQTT Broker Configuration ---
#define MQTT_SERVER         "test.mosquitto.org"
#define MQTT_PORT           1883
#define MQTT_DATA_TOPIC     "hcmus/iot/radar/status"
#define MQTT_CTRL_TOPIC     "hcmus/iot/radar/control"

// --- Hardware Pinout (ESP32S) ---
#define RADAR_RX_PIN        16   // Nối với chân TX của SEN0395
#define RADAR_TX_PIN        17   // Nối với chân RX của SEN0395
#define RELAY_PIN           4    // GPIO4 điều khiển module Relay
#define STATUS_LED_PIN      2    // LED tích hợp trên ESP32

// --- Radar & Control Parameters ---
#define RADAR_MIN_RANGE     0    // Đơn vị: 0.15m (0 = 0m)
#define RADAR_MAX_RANGE     20   // Đơn vị: 0.15m (20 * 0.15m = 3.0m)
#define RELAY_HOLD_TIME_MS  5000 // Giữ đèn sáng thêm 5s sau khi hết phát hiện người
#define HEARTBEAT_MS        30000

#endif // CONFIG_H