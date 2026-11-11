 
from app.mqtt_subscriber import client, MQTT_BROKER, MQTT_PORT


if __name__ == "__main__":

    print("Starting MQTT Subscriber via run.py...")

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)

        print("Waiting for MQTT messages...")

        client.loop_forever()

    except KeyboardInterrupt:
        print("\nMQTT Subscriber stopped.")

    except Exception as e:
        print(f"MQTT Connection Error: {e}")

    finally:
        client.disconnect()
