 
import json
import paho.mqtt.client as mqtt

broker = "localhost"
port = 1883
topic = "vibration/telemetry"

client = mqtt.Client()
client.connect(broker, port, 60)

new_payload = {
    "sensor_id": "Sensor_Wokwi_01",
    "vibration_value": 9.2,
    "status": "normal",
    "source": "simulation",
    "session_id": "sess_test_999",
    "sequence_number": 3
}

info = client.publish(topic, json.dumps(new_payload))
info.wait_for_publish()

print("Test Message Sent Successfully!")
print("Payload:", new_payload)

client.disconnect()
