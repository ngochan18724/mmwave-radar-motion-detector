#include <WiFi.h>
#include <AsyncMqttClient.h>
#include <DFRobot_mmWave_Radar.h>
#include "config.h"  // Khi chạy thực tế, copy config.example.h thành config.h

// Trạng thái hệ thống
enum SystemState { STATE_IDLE = 0, STATE_CONNECTED = 1 };
volatile SystemState g_mqttState = STATE_IDLE;

bool lastPresenceState = false;
bool relayState = false;
unsigned long lastMotionTime = 0;
unsigned long lastHeartbeatTime = 0;
unsigned long msgCount = 0;

DFRobot_mmWave_Radar mmWaveSensor(&Serial2);
AsyncMqttClient mqttClient;
TimerHandle_t wifiReconnectTimer;
TimerHandle_t mqttReconnectTimer;

// Khai báo hàm
void connectToWifi();
void connectToMqtt();
void WiFiEvent(WiFiEvent_t event);
void onMqttConnect(bool sessionPresent);
void onMqttDisconnect(AsyncMqttClientDisconnectReason reason);
void onMqttMessage(char* topic, char* payload, AsyncMqttClientMessageProperties properties, size_t len, size_t index, size_t total);
void publishPresenceStatus(bool isPresent, bool isHeartbeat = false);
void radarControlTask(void* pvParameter);

void setup() {
  pinMode(STATUS_LED_PIN, OUTPUT);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  digitalWrite(RELAY_PIN, LOW);

  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, RADAR_RX_PIN, RADAR_TX_PIN);

  // Khởi tạo và cấu hình cảm biến radar mmWave SEN0395
  mmWaveSensor.factoryReset();
  mmWaveSensor.DetRangeCfg(RADAR_MIN_RANGE, RADAR_MAX_RANGE);
  mmWaveSensor.OutputLatency(0, 0);

  // Khởi tạo Timer tự động kết nối lại Wi-Fi & MQTT
  wifiReconnectTimer = xTimerCreate("wifiTimer", pdMS_TO_TICKS(2000), pdFALSE, nullptr,
                                    reinterpret_cast<TimerCallbackFunction_t>(connectToWifi));
  mqttReconnectTimer = xTimerCreate("mqttTimer", pdMS_TO_TICKS(2000), pdFALSE, nullptr,
                                    reinterpret_cast<TimerCallbackFunction_t>(connectToMqtt));

  WiFi.onEvent(WiFiEvent);
  mqttClient.onConnect(onMqttConnect);
  mqttClient.onDisconnect(onMqttDisconnect);
  mqttClient.onMessage(onMqttMessage);
  mqttClient.setServer(MQTT_SERVER, MQTT_PORT);

  connectToWifi();

  // Tạo FreeRTOS task đọc cảm biến & điều khiển Relay độc lập
  xTaskCreatePinnedToCore(radarControlTask, "RadarControlTask", 4096, nullptr, 1, nullptr, 1);
}

void loop() {
  // Toàn bộ tác vụ chạy qua FreeRTOS Task và Event-driven callbacks
  vTaskDelay(pdMS_TO_TICKS(1000));
}

void radarControlTask(void* pvParameter) {
  (void)pvParameter;

  for (;;) {
    // Đọc trạng thái hiện diện từ SEN0395 (1: có người/chuyển động, 0: không có)
    int sensorVal = mmWaveSensor.readPresenceDetection();
    bool currentPresence = (sensorVal == 1);
    unsigned long now = millis();

    if (currentPresence) {
      lastMotionTime = now;
      if (!relayState) {
        relayState = true;
        digitalWrite(RELAY_PIN, HIGH);
      }
    } else {
      // Chỉ tắt relay sau khi hết thời gian trễ giữ trạng thái (hold-time)
      if (relayState && (now - lastMotionTime >= RELAY_HOLD_TIME_MS)) {
        relayState = false;
        digitalWrite(RELAY_PIN, LOW);
      }
    }

    // Chỉ gửi MQTT khi trạng thái thay đổi hoặc đến chu kỳ heartbeat
    if (g_mqttState == STATE_CONNECTED) {
      if (currentPresence != lastPresenceState) {
        lastPresenceState = currentPresence;
        publishPresenceStatus(currentPresence, false);
        lastHeartbeatTime = now;
      } else if (now - lastHeartbeatTime >= HEARTBEAT_MS) {
        publishPresenceStatus(currentPresence, true);
        lastHeartbeatTime = now;
      }
    }

    vTaskDelay(pdMS_TO_TICKS(200));  // Chu kỳ quét 200ms (phản hồi nhanh 5 lần/giây)
  }
}

void publishPresenceStatus(bool isPresent, bool isHeartbeat) {
  char payload[128];
  snprintf(payload, sizeof(payload),
           "{\"id\":%lu,\"presence\":%s,\"relay\":%s,\"type\":\"%s\"}",
           msgCount++,
           isPresent ? "true" : "false",
           relayState ? "true" : "false",
           isHeartbeat ? "heartbeat" : "event");

  mqttClient.publish(MQTT_DATA_TOPIC, 1, true, payload);
  Serial.printf("[MQTT Publish] %s\n", payload);
}

void onMqttMessage(char* topic, char* payload, AsyncMqttClientMessageProperties properties,
                   size_t len, size_t index, size_t total) {
  (void)properties;
  (void)index;
  (void)total;

  if (strcmp(topic, MQTT_CTRL_TOPIC) != 0) return;

  char cmd[64];
  size_t copyLen = (len < sizeof(cmd) - 1) ? len : (sizeof(cmd) - 1);
  memcpy(cmd, payload, copyLen);
  cmd[copyLen] = '\0';

  Serial.printf("[MQTT Command] %s\n", cmd);

  if (strcmp(cmd, "toggleled") == 0) {
    digitalWrite(STATUS_LED_PIN, !digitalRead(STATUS_LED_PIN));
  } else if (strcmp(cmd, "relay_on") == 0) {
    relayState = true;
    lastMotionTime = millis();
    digitalWrite(RELAY_PIN, HIGH);
  } else if (strcmp(cmd, "relay_off") == 0) {
    relayState = false;
    digitalWrite(RELAY_PIN, LOW);
  }
}

void connectToWifi() {
  Serial.println("[WiFi] Connecting...");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

void connectToMqtt() {
  Serial.println("[MQTT] Connecting to broker...");
  mqttClient.connect();
}

void WiFiEvent(WiFiEvent_t event) {
  switch (event) {
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      Serial.print("[WiFi] Connected. IP: ");
      Serial.println(WiFi.localIP());
      connectToMqtt();
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      Serial.println("[WiFi] Disconnected.");
      g_mqttState = STATE_IDLE;
      xTimerStop(mqttReconnectTimer, 0);
      xTimerStart(wifiReconnectTimer, 0);
      break;
    default:
      break;
  }
}

void onMqttConnect(bool sessionPresent) {
  (void)sessionPresent;
  Serial.println("[MQTT] Connected.");
  g_mqttState = STATE_CONNECTED;
  mqttClient.subscribe(MQTT_CTRL_TOPIC, 1);
}

void onMqttDisconnect(AsyncMqttClientDisconnectReason reason) {
  (void)reason;
  Serial.println("[MQTT] Disconnected.");
  g_mqttState = STATE_IDLE;
  if (WiFi.isConnected()) {
    xTimerStart(mqttReconnectTimer, 0);
  }
}