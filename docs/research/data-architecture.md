  Data Architecture & Communication Strategy

 1. Protocol Comparison & Recommendation
We evaluated REST API and MQTT for our IoT communication. REST API uses a request-response model with high header overhead, making it heavy and poor for real-time streams. MQTT uses a lightweight publish-subscribe model with a tiny 2-byte header, ultra-low power consumption, and instant delivery. Therefore, MQTT is selected for primary sensor telemetry, while REST API is kept for initial device registration and fallback.

2. Data Flow Pipeline
The data flows sequentially from the physical hardware to the database. The ESP32 sensors capture metrics and transmit them via Wi-Fi using MQTT to a central broker. The FastAPI backend engine listens to the broker to ingest incoming messages instantly and persist them into storage.
Flow: [ESP32 Sensors] -> [MQTT Broker] -> [Backend Engine] -> [Database]

 3. Sensor JSON Payload Structure
All telemetry data sent by the ESP32 follows a standardized JSON format containing device identification, timestamps, metrics, and hardware health status.
json
{
  "device_id": "ESP32-STRATA-01",
  "timestamp": 1772476800,
  "readings": {
    "temperature": 24.5,
    "humidity": 60.2,
    "vibration_x": 0.012
  },
  "status": {
    "battery_level": 88,
    "rssi": -65
  }
}
4. Database Schema Design
To optimize database performance, data is split into two structures. The devices table handles static metadata like ID, name, location, and status. The sensor readings table acts as a time-series log to store high-frequency metric records efficiently.

5. REST API Endpoints
The backend exposes specific REST routes to manage the system and feed the frontend applications. These include endpoints for registering new ESP32 boards, fetching the latest sensor reading snapshot, and querying historical telemetry analytics.

6. Failure & Recovery Strategy
To ensure network resilience and prevent data loss, the ESP32 uses local flash caching via LittleFS when Wi-Fi drops. Reconnection relies on an exponential backoff strategy to prevent network flooding, followed by automatic queue syncing once connectivity is restored. Additionally, MQTT QoS 1 and Last Will & Testament are implemented for reliable delivery and instant offline detection.
