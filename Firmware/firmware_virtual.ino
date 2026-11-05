#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// Wokwi virtual network settings
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// MQTT Broker configuration
const char* mqtt_server = "broker.hivemq.com";

WiFiClient espClient;
PubSubClient client(espClient);

unsigned long lastMsg = 0;
unsigned long sequenceNumber = 0;
const char* deviceId = "ESP32_VIRTUAL_01";
const char* sessionId = "SESSION_2026_01";

// Define different bridge states for simulation
enum BridgeState {
  STATE_NORMAL,
  STATE_TRAFFIC,
  STATE_CRACK_STRESS,
  STATE_LOOSE_BOLT
};

// Variable used to switch between states periodically for testing
BridgeState currentState = STATE_NORMAL;
unsigned long stateTimer = 0;

void setup_wifi() {
  delay(10);
  Serial.println("\n----------------------------------------");
  Serial.println("[WIFI] Connecting to network...");
  Serial.print("[WIFI] SSID: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[WIFI] Connected successfully!");
    Serial.print("[WIFI] IP Address: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n[WIFI] Connection timed out! Check your diagram.json for the internet gateway.");
  }
  Serial.println("----------------------------------------\n");
}
void reconnect() {
  while (!client.connected()) {
    Serial.print("[MQTT] Attempting connection to broker...");
    String clientId = "StrataTwin-Client-";
    clientId += String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {
      Serial.println(" [CONNECTED]");
      Serial.println("----------------------------------------\n");
    } else {
      Serial.print(" [FAILED] rc=");
      Serial.print(client.state());
      Serial.println(" | Retrying in 5 seconds...");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  setup_wifi();
  client.setServer(mqtt_server, 1883);
  stateTimer = millis();
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  unsigned long now = millis();

  // Switch bridge states approximately every 15 seconds to test all scenarios
  if (now - stateTimer > 15000) {
    stateTimer = now;
    if (currentState == STATE_NORMAL) currentState = STATE_TRAFFIC;
    else if (currentState == STATE_TRAFFIC) currentState = STATE_CRACK_STRESS;
    else if (currentState == STATE_CRACK_STRESS) currentState = STATE_LOOSE_BOLT;
    else currentState = STATE_NORMAL;
  }

  if (now - lastMsg > 2000) { // Publish a telemetry batch every 2 seconds
    lastMsg = now;
    sequenceNumber++;

    // Define the bridge state name and its corresponding anomaly status
    String stateName = "";
    String anomalyStatus = "HEALTHY";

    switch(currentState) {
      case STATE_NORMAL:
        stateName = "NORMAL (Normal condition - No external loads)";
        anomalyStatus = "HEALTHY";
        break;
      case STATE_TRAFFIC:
        stateName = "TRAFFIC (Normal vehicle traffic)";
        anomalyStatus = "NORMAL_LOAD";
        break;
      case STATE_CRACK_STRESS:
        stateName = "CRACK/STRESS (Potential stress or structural crack)";
        anomalyStatus = "WARNING_STRESS";
        break;
      case STATE_LOOSE_BOLT:
        stateName = "LOOSE BOLT (Loose bolt / Unusual vibration)";
        anomalyStatus = "CRITICAL_ANOMALY";
        break;
    }

    // Create the JSON data structure according to the Data Contract
    JsonDocument doc;
    doc["device_id"] = deviceId;
    doc["sensor"] = "ADXL345_Mock";
    doc["session_id"] = sessionId;
    doc["sequence"] = sequenceNumber;
    doc["timestamp"] = millis();
    doc["sampling_rate_hz"] = 50;
    doc["bridge_state"] = anomalyStatus;

    JsonArray readings = doc.createNestedArray("readings");

    // Generate sensor readings based on the current simulation scenario
    for (int i = 0; i < 5; i++) {
      JsonObject reading = readings.createNestedObject();

      if (currentState == STATE_NORMAL) {
        // Generate very low vibration levels
        reading["x"] = random(-10, 10) / 100.0;
        reading["y"] = random(-10, 10) / 100.0;
        reading["z"] = 1.0 + (random(-5, 5) / 100.0);
      }
      else if (currentState == STATE_TRAFFIC) {
        // Generate moderate vibrations caused by passing vehicles
        reading["x"] = random(-40, 40) / 100.0;
        reading["y"] = random(-40, 40) / 100.0;
        reading["z"] = 1.0 + (random(-25, 25) / 100.0);
      }
      else if (currentState == STATE_CRACK_STRESS) {
        // Generate axis deviations and unbalanced vibration patterns
        reading["x"] = random(-80, 90) / 100.0;
        reading["y"] = random(-70, 75) / 100.0;
        reading["z"] = 1.15 + (random(-40, 60) / 100.0);
      }
      else if (currentState == STATE_LOOSE_BOLT) {
        // Generate intense and rapid vibrations with high noise levels
        reading["x"] = random(-150, 150) / 100.0;
        reading["y"] = random(-150, 150) / 100.0;
        reading["z"] = 1.0 + (random(-90, 90) / 100.0);
      }
    }

    String jsonString;
    serializeJson(doc, jsonString);

    // Print a structured output showing the current bridge state
    Serial.println("==================================================");
    Serial.print("[TELEMETRY] Seq #");
    Serial.print(sequenceNumber);
    Serial.print(" | State: ");
    Serial.println(stateName);
    Serial.println("--------------------------------------------------");

    serializeJsonPretty(doc, Serial);
    Serial.println("\n==================================================\n");

    client.publish("strata-twin/bridge/sensors/telemetry", jsonString.c_str());
  }
}
