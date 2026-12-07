#include <WiFi.h>
#include <AsyncMqttClient.h>
#include <DFRobot_mmWave_Radar.h>

// Cấu hình mạng & MQTT (thay bằng thông tin thực tế khi chạy)
#define WIFI_SSID       "YOUR_WIFI_SSID"
#define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"
#define MQTT_SERVER     "test.mosquitto.org"
#define MQTT_PORT       1883

#define MQTT_DATA_TOPIC "/dpeeroedata"
#define MQTT_CTRL_TOPIC "/dpeeroectrl"

#define STATE_IDLE        0
#define STATE_CONNECTED   1
#define NO_ONE_DETECTED   0
#define PRESENCE_DETECTED 1
#define RELAY             4  // GPIO4 điều khiển Relay

volatile int g_state = STATE_IDLE;
volatile int humanPresenseDectVal = NO_ONE_DETECTED;
int msgCount = 0;

char mmWaveSensorDataBuffer[50];
char ctrlMessageDataBuffer[50];

DFRobot_mmWave_Radar mmWaveSensor(&Serial2);
AsyncMqttClient mqttClient;
TimerHandle_t wifiReconnectTimer;
TimerHandle_t mqttReconnectTimer;

void connectToWifi();
void connectToMqtt();
void WiFiEvent(WiFiEvent_t event);
void onMqttConnect(bool sessionPresent);
void onMqttDisconnect(AsyncMqttClientDisconnectReason reason);
void onMqttSubscribe(uint16_t packetId, uint8_t qos);
void onMqttUnsubscribe(uint16_t packetId);
void onMqttPublish(uint16_t packetId);
void onMqttMessage(char *topic, char *payload, AsyncMqttClientMessageProperties properties, size_t len, size_t index, size_t total);
void mqtt_mmWaveRadar_Public(void *pvParameter);
void onControlMessage(char *ctrlMsg, uint16_t len);

void setup() {
  pinMode(BUILTIN_LED, OUTPUT);
  pinMode(RELAY, OUTPUT);
  digitalWrite(RELAY, LOW);

  Serial.begin(115200);
  Serial2.begin(115200);

  mmWaveSensor.factoryReset();
  mmWaveSensor.DetRangeCfg(0, 4);
  mmWaveSensor.OutputLatency(0, 0);

  wifiReconnectTimer = xTimerCreate(
      "wifiTimer", pdMS_TO_TICKS(2000), pdFALSE, (void *)0,
      reinterpret_cast<TimerCallbackFunction_t>(connectToWifi));
  WiFi.onEvent(WiFiEvent);
  connectToWifi();

  mqttReconnectTimer = xTimerCreate(
      "mqttTimer", pdMS_TO_TICKS(2000), pdFALSE, (void *)0,
      reinterpret_cast<TimerCallbackFunction_t>(connectToMqtt));
  mqttClient.onConnect(onMqttConnect);
  mqttClient.onDisconnect(onMqttDisconnect);
  mqttClient.onSubscribe(onMqttSubscribe);
  mqttClient.onUnsubscribe(onMqttUnsubscribe);
  mqttClient.onMessage(onMqttMessage);
  mqttClient.onPublish(onMqttPublish);
  mqttClient.setServer(MQTT_SERVER, MQTT_PORT);

  xTaskCreate(mqtt_mmWaveRadar_Public, "RadarMQTTTask", 4096, NULL, 1, NULL);
}

void loop() {
  // Các tác vụ chạy qua FreeRTOS task và sự kiện bất đồng bộ
}

void mqtt_mmWaveRadar_Public(void *pvParameter) {
  (void)pvParameter;
  for (;;) {
    if (g_state == STATE_CONNECTED) {
      if (humanPresenseDectVal == NO_ONE_DETECTED) {
        digitalWrite(RELAY, LOW);
        snprintf(mmWaveSensorDataBuffer, sizeof(mmWaveSensorDataBuffer),
                 "[mmWaveMsg%d] No one detected!", msgCount);
      } else {
        digitalWrite(RELAY, HIGH);
        snprintf(mmWaveSensorDataBuffer, sizeof(mmWaveSensorDataBuffer),
                 "[mmWaveMsg%d] Human Presence detected!", msgCount);
      }
      mqttClient.publish(MQTT_DATA_TOPIC, 2, true, mmWaveSensorDataBuffer);
      msgCount++;
    }
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

void onControlMessage(char *ctrlMsg, uint16_t len) {
  Serial.println("\non Control message");
  size_t copyLen = (len < sizeof(ctrlMessageDataBuffer) - 1) ? len : (sizeof(ctrlMessageDataBuffer) - 1);
  memcpy(ctrlMessageDataBuffer, ctrlMsg, copyLen);
  ctrlMessageDataBuffer[copyLen] = '\0';
  Serial.println(ctrlMessageDataBuffer);

  if (strcmp(ctrlMessageDataBuffer, "toggleled") == 0) {
    digitalWrite(BUILTIN_LED, !digitalRead(BUILTIN_LED));
  }
}

void connectToWifi() {
  Serial.println("Connecting to Wi-Fi...");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

void connectToMqtt() {
  Serial.println("Connecting to MQTT...");
  mqttClient.connect();
}

void WiFiEvent(WiFiEvent_t event) {
  if (event == SYSTEM_EVENT_STA_GOT_IP) {
    connectToMqtt();
  } else if (event == SYSTEM_EVENT_STA_DISCONNECTED) {
    g_state = STATE_IDLE;
    xTimerStop(mqttReconnectTimer, 0);
    xTimerStart(wifiReconnectTimer, 0);
  }
}

void onMqttConnect(bool sessionPresent) {
  (void)sessionPresent;
  g_state = STATE_CONNECTED;
  mqttClient.subscribe(MQTT_CTRL_TOPIC, 2);
}

void onMqttDisconnect(AsyncMqttClientDisconnectReason reason) {
  (void)reason;
  g_state = STATE_IDLE;
  if (WiFi.isConnected()) {
    xTimerStart(mqttReconnectTimer, 0);
  }
}

void onMqttSubscribe(uint16_t packetId, uint8_t qos) {
  (void)packetId;
  (void)qos;
}

void onMqttUnsubscribe(uint16_t packetId) {
  (void)packetId;
}

void onMqttPublish(uint16_t packetId) {
  (void)packetId;
}

void onMqttMessage(char *topic, char *payload, AsyncMqttClientMessageProperties properties, size_t len, size_t index, size_t total) {
  (void)properties;
  (void)index;
  (void)total;
  if (strcmp(topic, MQTT_CTRL_TOPIC) == 0) {
    onControlMessage(payload, static_cast<uint16_t>(len));
  }
}