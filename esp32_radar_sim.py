import time
import json
import random
import paho.mqtt.client as mqtt

# Cấu hình MQTT khớp với firmware ESP32
BROKER = "test.mosquitto.org"
PORT = 1883
TOPIC_STATUS = "hcmus/iot/radar/status"
TOPIC_CONTROL = "hcmus/iot/radar/control"

relay_state = False
led_state = False
msg_count = 0

def on_connect(client, userdata, flags, rc):
    print(f"[Simulator] Đã kết nối MQTT Broker (Mã: {rc})")
    client.subscribe(TOPIC_CONTROL)

def on_message(client, userdata, msg):
    global relay_state, led_state
    cmd = msg.payload.decode("utf-8").strip()
    print(f"\n[Lệnh nhận từ Dashboard] -> {cmd}")
    
    if cmd == "toggleled":
        led_state = not led_state
        print(f" -> Đèn LED tích hợp trên ESP32: {'BẬT' if led_state else 'TẮT'}")
    elif cmd == "relay_on":
        relay_state = True
        print(" -> Ép buộc BẬT Relay (Đèn phòng)")
    elif cmd == "relay_off":
        relay_state = False
        print(" -> Ép buộc TẮT Relay (Đèn phòng)")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, 60)
client.loop_start()

print("Đang chạy giả lập cảm biến Radar mmWave SEN0395 + ESP32S... (Nhấn Ctrl+C để dừng)\n")

try:
    while True:
        # Giả lập ngẫu nhiên có người đi vào hoặc rời đi
        presence = random.choice([True, False])
        relay_state = presence  # Tự động bật đèn khi có người
        
        payload = {
            "id": msg_count,
            "presence": presence,
            "relay": relay_state,
            "type": "simulated_event"
        }
        
        client.publish(TOPIC_STATUS, json.dumps(payload), qos=1)
        print(f"[Gửi đi] {json.dumps(payload)}")
        msg_count += 1
        time.sleep(4)  # Cứ 4 giây đổi trạng thái 1 lần
except KeyboardInterrupt:
    print("\nĐã dừng bộ giả lập.")
    client.loop_stop()
    client.disconnect()
