#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <SPI.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <esp_system.h>
#include <esp_timer.h>

#if defined(__has_include)
#if __has_include("wifi_config.h")
#include "wifi_config.h"
#endif
#endif

#ifndef STRATATWIN_USE_PHYSICAL_ADXL345
#define STRATATWIN_USE_PHYSICAL_ADXL345 0
#endif

#if STRATATWIN_USE_PHYSICAL_ADXL345 && \
    (!defined(STRATATWIN_WIFI_SSID) || !defined(STRATATWIN_WIFI_PASSWORD))
#error "Physical mode requires a local Firmware/wifi_config.h."
#endif

#ifndef STRATATWIN_WIFI_SSID
#define STRATATWIN_WIFI_SSID "Wokwi-GUEST"
#endif

#ifndef STRATATWIN_WIFI_PASSWORD
#define STRATATWIN_WIFI_PASSWORD ""
#endif

// MQTT Broker configuration
const char* mqtt_server = "broker.hivemq.com";
const char* mqtt_topic = "strata-twin/bridge/sensors/telemetry";
const uint16_t MQTT_PORT = 1883;

const unsigned long WIFI_RETRY_INTERVAL_MS = 5000;
const unsigned long MQTT_RETRY_INTERVAL_MS = 5000;
const unsigned long MQTT_PUBLISH_INTERVAL_MS = 2000;
const unsigned long MQTT_BUFFER_RETRY_INTERVAL_MS = 5000;
const uint16_t MQTT_SOCKET_TIMEOUT_SEC = 2;

const unsigned long VIRTUAL_SAMPLING_RATE_HZ = 50;
const unsigned long VIRTUAL_SAMPLE_INTERVAL_US = 1000000UL / VIRTUAL_SAMPLING_RATE_HZ;
const uint16_t VIRTUAL_READINGS_PER_BATCH = 100;
const unsigned long SENSOR_RETRY_INTERVAL_MS = 5000;
const char* TELEMETRY_CLOCK_MODEL = "esp32_boot_relative";
const char* PHYSICAL_BRIDGE_STATE = "UNCLASSIFIED";

const int ADXL345_SCK_PIN = 18;
const int ADXL345_MISO_PIN = 19;
const int ADXL345_MOSI_PIN = 23;
const int ADXL345_CS_PIN = 27;

const uint8_t ADXL345_DEVID_REG = 0x00;
const uint8_t ADXL345_DEVID = 0xE5;
const uint8_t ADXL345_BW_RATE_REG = 0x2C;
const uint8_t ADXL345_POWER_CTL_REG = 0x2D;
const uint8_t ADXL345_INT_ENABLE_REG = 0x2E;
const uint8_t ADXL345_INT_SOURCE_REG = 0x30;
const uint8_t ADXL345_DATA_FORMAT_REG = 0x31;
const uint8_t ADXL345_DATAX0_REG = 0x32;
const uint8_t ADXL345_BW_RATE_50_HZ = 0x09;
const uint8_t ADXL345_DATA_FORMAT_FULL_RES_2G = 0x08;
const uint8_t ADXL345_POWER_CTL_MEASURE = 0x08;
const uint8_t ADXL345_DATA_READY = 0x80;
const int16_t ADXL345_CLIPPING_RAW_THRESHOLD = 510;
const float ADXL345_G_PER_LSB = 0.0039f;

const int16_t ADXL345_OFFSET_X_RAW = 0;
const int16_t ADXL345_OFFSET_Y_RAW = 0;
const int16_t ADXL345_OFFSET_Z_RAW = 0;

enum BridgeState {
  STATE_NORMAL,
  STATE_TRAFFIC,
  STATE_CRACK_STRESS,
  STATE_LOOSE_BOLT
};

struct Adxl345RawSample {
  int16_t x;
  int16_t y;
  int16_t z;
};

// The modeled 100-reading JSON payload is below 9 KB; topic/header overhead
// remains far below this 16 KB packet buffer.
const uint16_t MQTT_BUFFER_SIZE = 16384;
const size_t MQTT_PACKET_OVERHEAD_MARGIN = 64;

WiFiClient espClient;
PubSubClient client(espClient);

const char* ssid = STRATATWIN_WIFI_SSID;
const char* password = STRATATWIN_WIFI_PASSWORD;

unsigned long lastWifiAttempt = 0;
unsigned long lastMqttAttempt = 0;
unsigned long lastMqttBufferAttempt = 0;
unsigned long lastSampleMicros = 0;
uint64_t minSampleIntervalUs = UINT64_MAX;
uint64_t maxSampleIntervalUs = 0;
unsigned long lastSensorAttempt = 0;
unsigned long lastIdentityCheck = 0;
uint64_t lastPhysicalSampleTimeUs = 0;
uint64_t lastMeasuredSampleTimestampUs = 0;
uint32_t missedSamplesInBatch = 0;
uint32_t pendingMissedSamples = 0;
uint32_t droppedSamplesSinceLastPublish = 0;
unsigned long clippedSamplesInBatch = 0;
unsigned long lastPublishAttempt = 0;
uint64_t firstBatchSampleTimestampUs = 0;
uint64_t lastBatchSampleTimestampUs = 0;
uint16_t batchReadingCount = 0;
uint32_t sequenceNumber = 0;
uint32_t virtualSampleIndex = 0;
bool batchReady = false;
bool batchSequenceAssigned = false;
bool batchWaitLogged = false;
bool physicalSensorErrorLogged = false;
bool mqttBufferReady = false;
bool sequenceExhausted = false;
JsonDocument batchDoc;
JsonArray batchReadings;
JsonArray batchSampleTimestamps;
BridgeState batchState = STATE_NORMAL;
bool adxl345Ready = false;
String bootId;
String sessionId;

#if STRATATWIN_USE_PHYSICAL_ADXL345
const char* deviceId = "ESP32_PHYSICAL_01";
const char* telemetrySource = "physical";
const char* telemetrySensor = "ADXL345";
const char* telemetryUnits = "g";
const char* telemetryOrientation = "unknown";
#else
const char* deviceId = "ESP32_VIRTUAL_01";
const char* telemetrySource = "simulation";
const char* telemetrySensor = "ADXL345_Mock";
const char* telemetryUnits = "simulation_units";
const char* telemetryOrientation = "virtual_model_xyz";
#endif

// Variable used to switch between states periodically for testing
BridgeState currentState = STATE_NORMAL;
unsigned long stateTimer = 0;

void addSaturated(uint32_t& value, uint64_t increment);
uint32_t estimateMissedSamples(uint64_t elapsedUs);

void setup_wifi() {
  Serial.println("\n----------------------------------------");
  Serial.println("[WIFI] Connecting to network...");
  Serial.print("[WIFI] SSID: ");
  Serial.println(ssid);

  if (ssid[0] == '\0') {
    Serial.println("[WIFI] SSID is empty; check local wifi_config.h.");
    Serial.println("----------------------------------------\n");
    return;
  }

  WiFi.begin(ssid, password);
  lastWifiAttempt = millis();
  Serial.println("[WIFI] Initial connection started; monitoring in main loop.");
  Serial.println("----------------------------------------\n");
}

void monitor_wifi() {
  static bool wasConnected = false;
  bool isConnected = WiFi.status() == WL_CONNECTED;

  if (isConnected && !wasConnected) {
    Serial.println("[WIFI] Connected successfully.");
    Serial.print("[WIFI] IP Address: ");
    Serial.println(WiFi.localIP());
  } else if (!isConnected && wasConnected) {
    Serial.println("[WIFI] Disconnected.");
  }

  wasConnected = isConnected;

  if (ssid[0] == '\0') {
    return;
  }

  unsigned long now = millis();
  if (!isConnected && now - lastWifiAttempt >= WIFI_RETRY_INTERVAL_MS) {
    lastWifiAttempt = now;
    Serial.println("[WIFI] Reconnection attempt...");
    WiFi.begin(ssid, password);
  }
}

void adxl345WriteRegister(uint8_t address, uint8_t value) {
  SPI.beginTransaction(SPISettings(5000000, MSBFIRST, SPI_MODE3));
  digitalWrite(ADXL345_CS_PIN, LOW);
  SPI.transfer(address & 0x3F);
  SPI.transfer(value);
  digitalWrite(ADXL345_CS_PIN, HIGH);
  SPI.endTransaction();
}

uint8_t adxl345ReadRegister(uint8_t address) {
  SPI.beginTransaction(SPISettings(5000000, MSBFIRST, SPI_MODE3));
  digitalWrite(ADXL345_CS_PIN, LOW);
  SPI.transfer(address | 0x80);
  uint8_t value = SPI.transfer(0x00);
  digitalWrite(ADXL345_CS_PIN, HIGH);
  SPI.endTransaction();
  return value;
}

bool adxl345ReadSample(Adxl345RawSample& sample) {
  SPI.beginTransaction(SPISettings(5000000, MSBFIRST, SPI_MODE3));
  digitalWrite(ADXL345_CS_PIN, LOW);
  SPI.transfer(ADXL345_DATAX0_REG | 0xC0);
  uint8_t bytes[6];
  for (uint8_t i = 0; i < sizeof(bytes); ++i) {
    bytes[i] = SPI.transfer(0x00);
  }
  digitalWrite(ADXL345_CS_PIN, HIGH);
  SPI.endTransaction();

  sample.x = (int16_t)((uint16_t)bytes[1] << 8 | bytes[0]);
  sample.y = (int16_t)((uint16_t)bytes[3] << 8 | bytes[2]);
  sample.z = (int16_t)((uint16_t)bytes[5] << 8 | bytes[4]);
  return true;
}

bool initializeAdxl345() {
  pinMode(ADXL345_CS_PIN, OUTPUT);
  digitalWrite(ADXL345_CS_PIN, HIGH);
  SPI.begin(ADXL345_SCK_PIN, ADXL345_MISO_PIN, ADXL345_MOSI_PIN,
            ADXL345_CS_PIN);

  uint8_t deviceIdValue = adxl345ReadRegister(ADXL345_DEVID_REG);
  if (deviceIdValue != ADXL345_DEVID) {
    Serial.print("[ADXL345] Identity check failed; DEVID=0x");
    Serial.println(deviceIdValue, HEX);
    return false;
  }

  adxl345WriteRegister(ADXL345_POWER_CTL_REG, 0x00);
  adxl345WriteRegister(ADXL345_DATA_FORMAT_REG,
                       ADXL345_DATA_FORMAT_FULL_RES_2G);
  adxl345WriteRegister(ADXL345_BW_RATE_REG, ADXL345_BW_RATE_50_HZ);
  adxl345WriteRegister(ADXL345_INT_ENABLE_REG, ADXL345_DATA_READY);
  adxl345WriteRegister(ADXL345_POWER_CTL_REG, ADXL345_POWER_CTL_MEASURE);

  uint8_t configuredFormat =
      adxl345ReadRegister(ADXL345_DATA_FORMAT_REG) & 0x4F;
  uint8_t configuredRate = adxl345ReadRegister(ADXL345_BW_RATE_REG);
  uint8_t configuredPower =
      adxl345ReadRegister(ADXL345_POWER_CTL_REG) & ADXL345_POWER_CTL_MEASURE;

  if (configuredFormat != ADXL345_DATA_FORMAT_FULL_RES_2G ||
      configuredRate != ADXL345_BW_RATE_50_HZ ||
      configuredPower != ADXL345_POWER_CTL_MEASURE) {
    Serial.println("[ADXL345] Register configuration verification failed.");
    return false;
  }

  Serial.println("[ADXL345] Identity verified (DEVID=0xE5).");
  Serial.println("[ADXL345] SPI mode 3, full-resolution +/-2g, 50 Hz ODR.");
  uint64_t initializationTimeUs = esp_timer_get_time();
  if (lastPhysicalSampleTimeUs > 0) {
    addSaturated(pendingMissedSamples,
                 estimateMissedSamples(initializationTimeUs -
                                       lastPhysicalSampleTimeUs));
  }
  lastPhysicalSampleTimeUs = initializationTimeUs;
  lastIdentityCheck = millis();
  return true;
}

bool adxl345HasNewSample() {
  return (adxl345ReadRegister(ADXL345_INT_SOURCE_REG) &
          ADXL345_DATA_READY) != 0;
}

bool adxl345IsClipped(const Adxl345RawSample& sample) {
  return abs(sample.x) >= ADXL345_CLIPPING_RAW_THRESHOLD ||
         abs(sample.y) >= ADXL345_CLIPPING_RAW_THRESHOLD ||
         abs(sample.z) >= ADXL345_CLIPPING_RAW_THRESHOLD;
}

float adxl345RawToG(int16_t rawValue, int16_t rawOffset) {
  return (rawValue - rawOffset) * ADXL345_G_PER_LSB;
}

void startNewSession() {
  uint64_t macAddress = ESP.getEfuseMac();
  uint64_t bootNonce =
      ((uint64_t)esp_random() << 32) | (uint64_t)esp_random();
  char bootBuffer[40];
  snprintf(bootBuffer, sizeof(bootBuffer), "%012llx-%016llx",
           (unsigned long long)macAddress, (unsigned long long)bootNonce);
  bootId = bootBuffer;
  sessionId = bootId + "-session-1";
  sequenceNumber = 0;
  Serial.print("[SESSION] Boot ID: ");
  Serial.println(bootId);
  Serial.print("[SESSION] New boot session: ");
  Serial.println(sessionId);
}

void startTelemetryBatch() {
  missedSamplesInBatch = pendingMissedSamples;
  pendingMissedSamples = 0;
  batchDoc.clear();
  batchDoc["device_id"] = deviceId;
  batchDoc["sensor"] = telemetrySensor;
  batchDoc["source"] = telemetrySource;
  batchDoc["boot_id"] = bootId;
  batchDoc["session_id"] = sessionId;
  batchDoc["timestamp"] = millis();
  batchDoc["clock_model"] = TELEMETRY_CLOCK_MODEL;
  batchDoc["sampling_rate_hz"] = VIRTUAL_SAMPLING_RATE_HZ;
  batchDoc["batch_publish_interval_ms"] = MQTT_PUBLISH_INTERVAL_MS;
  batchDoc["missed_samples"] = missedSamplesInBatch;
  batchDoc["dropped_samples"] = droppedSamplesSinceLastPublish;
  batchDoc["units"] = telemetryUnits;
  batchDoc["axis_orientation"] = telemetryOrientation;
  batchReadings = batchDoc.createNestedArray("readings");
  batchSampleTimestamps = batchDoc.createNestedArray("sample_timestamps_us");
  batchState = currentState;
  batchReady = false;
  batchSequenceAssigned = false;
  batchWaitLogged = false;
  clippedSamplesInBatch = 0;
  firstBatchSampleTimestampUs = 0;
  lastBatchSampleTimestampUs = 0;
  minSampleIntervalUs = UINT64_MAX;
  maxSampleIntervalUs = 0;
}

void discardIncompleteBatch(const char* reason);

void addSaturated(uint32_t& value, uint64_t increment) {
  if (increment > UINT32_MAX - value) {
    value = UINT32_MAX;
  } else {
    value += (uint32_t)increment;
  }
}

uint32_t estimateMissedSamples(uint64_t elapsedUs) {
  uint64_t expectedIntervals =
      (elapsedUs + VIRTUAL_SAMPLE_INTERVAL_US / 2) /
      VIRTUAL_SAMPLE_INTERVAL_US;
  if (expectedIntervals <= 1) {
    return 0;
  }
  uint64_t missing = expectedIntervals - 1;
  return missing > UINT32_MAX ? UINT32_MAX : (uint32_t)missing;
}

bool appendSampleTimestamp(int64_t timestampUs) {
  if (timestampUs < 0 ||
      (batchReadingCount > 0 &&
       (uint64_t)timestampUs <= lastBatchSampleTimestampUs)) {
    Serial.println("[SAMPLING] Non-monotonic sample timestamp; dropping incomplete batch.");
    discardIncompleteBatch("non-monotonic sample timestamp");
    addSaturated(droppedSamplesSinceLastPublish, 1);
    return false;
  }

  uint64_t timestamp = (uint64_t)timestampUs;
  if (batchReadingCount == 0) {
    firstBatchSampleTimestampUs = timestamp;
  }
  lastBatchSampleTimestampUs = timestamp;
  batchSampleTimestamps.add(timestamp);
  return true;
}

void configureMqttBuffer() {
  lastMqttBufferAttempt = millis();
  mqttBufferReady = client.setBufferSize(MQTT_BUFFER_SIZE);
  if (mqttBufferReady) {
    Serial.print("[MQTT] Packet buffer allocation succeeded: ");
    Serial.print(MQTT_BUFFER_SIZE);
    Serial.println(" bytes.");
  } else {
    Serial.print("[MQTT] ERROR: packet buffer allocation failed at ");
    Serial.print(MQTT_BUFFER_SIZE);
    Serial.println(" bytes; publishing is disabled until retry succeeds.");
  }
}

void discardIncompleteBatch(const char* reason) {
  if (batchReadingCount > 0) {
    Serial.print("[BATCH] Discarding incomplete batch with ");
    Serial.print(batchReadingCount);
    Serial.print(" samples after ");
    Serial.println(reason);
    addSaturated(droppedSamplesSinceLastPublish, batchReadingCount);
  }
  addSaturated(pendingMissedSamples, missedSamplesInBatch);
  batchReadingCount = 0;
  batchDoc.clear();
  batchReady = false;
  batchSequenceAssigned = false;
  batchWaitLogged = false;
}

bool mqttWasConnected = false;

float virtualNoise(int32_t seed) {
  uint32_t value = (uint32_t)(seed * 1103515245UL + 12345UL);
  value = (value >> 16) & 0x7fff;
  return ((float)value / 16383.5f) - 1.0f;
}

void generateVirtualSample(JsonObject reading, uint32_t sampleIndex,
                           BridgeState sampleState) {
  float baseFrequency = 2.0f;
  float primaryAmplitude = 0.04f;
  float secondaryAmplitude = 0.0f;
  float secondaryFrequency = 0.0f;
  float noiseLevel = 0.008f;

  if (sampleState == STATE_TRAFFIC) {
    baseFrequency = 2.5f;
    primaryAmplitude = 0.12f;
    secondaryFrequency = 6.0f;
    secondaryAmplitude = 0.025f;
    noiseLevel = 0.018f;
  } else if (sampleState == STATE_CRACK_STRESS) {
    baseFrequency = 3.5f;
    primaryAmplitude = 0.28f;
    secondaryFrequency = 8.0f;
    secondaryAmplitude = 0.08f;
    noiseLevel = 0.035f;
  } else if (sampleState == STATE_LOOSE_BOLT) {
    baseFrequency = 4.5f;
    primaryAmplitude = 0.45f;
    secondaryFrequency = 10.0f;
    secondaryAmplitude = 0.16f;
    noiseLevel = 0.08f;
  }

  float timeSeconds = (float)sampleIndex / VIRTUAL_SAMPLING_RATE_HZ;
  float phase = 2.0f * PI * baseFrequency * timeSeconds;
  float primary = primaryAmplitude * sinf(phase);

  float secondary = 0.0f;
  if (secondaryFrequency > 0.0f) {
    secondary = secondaryAmplitude *
                sinf(2.0f * PI * secondaryFrequency * timeSeconds);
  }

  float noiseSeed = virtualNoise((int32_t)sampleIndex +
                                  (int32_t)sampleState * 10000);
  float x = primary * 0.55f + secondary * 0.35f + noiseLevel * noiseSeed;
  float y = primary * 0.35f - secondary * 0.45f +
            noiseLevel * virtualNoise((int32_t)sampleIndex +
                                      (int32_t)sampleState * 10000 + 101);
  float z = 1.0f + primary + secondary * 0.5f +
            noiseLevel * virtualNoise((int32_t)sampleIndex +
                                      (int32_t)sampleState * 10000 + 202);

  reading["x"] = x;
  reading["y"] = y;
  reading["z"] = z;
}

void monitor_mqtt() {
  if (!mqttBufferReady) {
    return;
  }

  bool isConnected = client.connected();

  if (isConnected && !mqttWasConnected) {
    Serial.println("[MQTT] Connected to broker.");
  } else if (!isConnected && mqttWasConnected) {
    Serial.println("[MQTT] Disconnected from broker.");
  }
  mqttWasConnected = isConnected;

  unsigned long now = millis();
  if (!isConnected && WiFi.status() == WL_CONNECTED &&
      now - lastMqttAttempt >= MQTT_RETRY_INTERVAL_MS) {
    lastMqttAttempt = now;
    Serial.print("[MQTT] Reconnection attempt...");

    String clientId = "StrataTwin-Client-";
    clientId += String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {
      Serial.println(" connected.");
    } else {
      Serial.print(" failed; rc=");
      Serial.print(client.state());
      Serial.println(". Next attempt uses the MQTT retry interval.");
    }
  }
}

void setup() {
  Serial.begin(115200);
  startNewSession();
  setup_wifi();
  client.setServer(mqtt_server, MQTT_PORT);
  client.setSocketTimeout(MQTT_SOCKET_TIMEOUT_SEC);
  configureMqttBuffer();
  lastSampleMicros = micros();
  Serial.println("[MQTT] PubSubClient publish QoS is 0; broker receipt is not acknowledged.");
  Serial.println("[MQTT] Socket response timeout configured to 2 seconds.");
  stateTimer = millis();

#if STRATATWIN_USE_PHYSICAL_ADXL345
  lastSensorAttempt = millis();
  adxl345Ready = initializeAdxl345();
#endif
}

void loop() {
  monitor_wifi();

  if (WiFi.status() == WL_CONNECTED) {
    monitor_mqtt();
  } else {
    if (mqttWasConnected) {
      mqttWasConnected = false;
      Serial.println("[MQTT] Broker session is not maintained while Wi-Fi is disconnected.");
    }
  }

  if (client.connected()) {
    client.loop();
  }

  unsigned long now = millis();
  if (!mqttBufferReady &&
      now - lastMqttBufferAttempt >= MQTT_BUFFER_RETRY_INTERVAL_MS) {
    configureMqttBuffer();
  }

  unsigned long nowMicros = micros();
#if STRATATWIN_USE_PHYSICAL_ADXL345
  if (!adxl345Ready && now - lastSensorAttempt >= SENSOR_RETRY_INTERVAL_MS) {
    lastSensorAttempt = now;
    Serial.println("[ADXL345] Retrying identity and configuration.");
    adxl345Ready = initializeAdxl345();
  }
  if (adxl345Ready && !batchReady && !sequenceExhausted &&
      now - lastIdentityCheck >= 1000) {
    lastIdentityCheck = now;
    if (adxl345ReadRegister(ADXL345_DEVID_REG) != ADXL345_DEVID) {
      Serial.println("[ADXL345] Runtime identity check failed; acquisition stopped.");
      uint64_t failureTimeUs = esp_timer_get_time();
      if (lastPhysicalSampleTimeUs > 0) {
        addSaturated(
            missedSamplesInBatch,
            estimateMissedSamples(failureTimeUs - lastPhysicalSampleTimeUs));
      }
      lastPhysicalSampleTimeUs = failureTimeUs;
      adxl345Ready = false;
      lastSensorAttempt = now;
      discardIncompleteBatch("sensor identity loss");
    }
  }
#endif

#if !STRATATWIN_USE_PHYSICAL_ADXL345
  // Switch virtual states approximately every 15 seconds.
  if (now - stateTimer >= 15000) {
    stateTimer = now;
    if (currentState == STATE_NORMAL) currentState = STATE_TRAFFIC;
    else if (currentState == STATE_TRAFFIC) currentState = STATE_CRACK_STRESS;
    else if (currentState == STATE_CRACK_STRESS) currentState = STATE_LOOSE_BOLT;
    else currentState = STATE_NORMAL;
  }
#endif

  bool sampleAvailable = false;
  Adxl345RawSample rawSample = {0, 0, 0};
  float sampleX = 0;
  float sampleY = 0;
  float sampleZ = 0;
  int64_t sampleTimestampUs = 0;

#if STRATATWIN_USE_PHYSICAL_ADXL345
  if (adxl345Ready && !batchReady && !sequenceExhausted &&
      adxl345HasNewSample()) {
    sampleTimestampUs = esp_timer_get_time();
    if (adxl345ReadSample(rawSample)) {
      sampleX = adxl345RawToG(rawSample.x, ADXL345_OFFSET_X_RAW);
      sampleY = adxl345RawToG(rawSample.y, ADXL345_OFFSET_Y_RAW);
      sampleZ = adxl345RawToG(rawSample.z, ADXL345_OFFSET_Z_RAW);
      sampleAvailable = true;
      physicalSensorErrorLogged = false;

      Serial.printf("[ADXL_RAW] t=%lldus x=%d y=%d z=%d\n",
                    (long long)sampleTimestampUs, rawSample.x, rawSample.y,
                    rawSample.z);
      if (adxl345IsClipped(rawSample)) {
        clippedSamplesInBatch++;
        Serial.println("[ADXL345] Possible clipping near selected +/-2g range.");
      }
    }
  }

  uint64_t timeSincePhysicalSampleUs =
      (uint64_t)esp_timer_get_time() - lastPhysicalSampleTimeUs;
  if (adxl345Ready && !batchReady && !sampleAvailable &&
      lastPhysicalSampleTimeUs > 0 &&
      timeSincePhysicalSampleUs > 100000 && !physicalSensorErrorLogged) {
    Serial.println("[ADXL345] Sampling gap exceeded 100 ms; recording timing gap.");
    physicalSensorErrorLogged = true;
  }
  if (adxl345Ready && !batchReady && !sampleAvailable &&
      lastPhysicalSampleTimeUs > 0 &&
      timeSincePhysicalSampleUs > 500000) {
    Serial.println("[ADXL345] No fresh sample for 500 ms; marking sensor unavailable.");
    physicalSensorErrorLogged = true;
    addSaturated(missedSamplesInBatch,
                 estimateMissedSamples(timeSincePhysicalSampleUs));
    lastPhysicalSampleTimeUs = esp_timer_get_time();
    adxl345Ready = false;
    lastSensorAttempt = now;
    discardIncompleteBatch("sensor data timeout");
  }
#else
  if (!batchReady && !sequenceExhausted &&
      (unsigned long)(nowMicros - lastSampleMicros) >= VIRTUAL_SAMPLE_INTERVAL_US) {
    lastSampleMicros = nowMicros;
    sampleTimestampUs = esp_timer_get_time();
    if (batchReadingCount == 0) {
      startTelemetryBatch();
    }
    if (appendSampleTimestamp(sampleTimestampUs)) {
      JsonObject reading = batchReadings.createNestedObject();
      generateVirtualSample(reading, virtualSampleIndex, batchState);
      virtualSampleIndex++;
      batchReadingCount++;

      if (lastMeasuredSampleTimestampUs != 0) {
        uint64_t measuredInterval =
            (uint64_t)sampleTimestampUs - lastMeasuredSampleTimestampUs;
        addSaturated(missedSamplesInBatch,
                     estimateMissedSamples(measuredInterval));
        if (measuredInterval < minSampleIntervalUs) {
          minSampleIntervalUs = measuredInterval;
        }
        if (measuredInterval > maxSampleIntervalUs) {
          maxSampleIntervalUs = measuredInterval;
        }
      }
      lastMeasuredSampleTimestampUs = (uint64_t)sampleTimestampUs;
    }
  }
#endif

#if STRATATWIN_USE_PHYSICAL_ADXL345
  if (sampleAvailable && !batchReady && !sequenceExhausted) {
    if (batchReadingCount == 0) {
      startTelemetryBatch();
    }

    if (appendSampleTimestamp(sampleTimestampUs)) {
      if (lastPhysicalSampleTimeUs > 0) {
        uint64_t interval =
            (uint64_t)sampleTimestampUs - lastPhysicalSampleTimeUs;
        addSaturated(missedSamplesInBatch, estimateMissedSamples(interval));
        if (interval < minSampleIntervalUs) {
          minSampleIntervalUs = interval;
        }
        if (interval > maxSampleIntervalUs) {
          maxSampleIntervalUs = interval;
        }
      }
      lastPhysicalSampleTimeUs = sampleTimestampUs;

      JsonObject reading = batchReadings.createNestedObject();
      reading["x"] = sampleX;
      reading["y"] = sampleY;
      reading["z"] = sampleZ;
      batchReadingCount++;
    }
  }
#endif

  if (batchReadingCount == VIRTUAL_READINGS_PER_BATCH && !batchReady &&
      !sequenceExhausted) {
    if (!batchSequenceAssigned) {
      if (sequenceNumber == UINT32_MAX) {
        Serial.println("[BATCH] Sequence exhausted; stopping publication to avoid identity reuse.");
        sequenceExhausted = true;
      } else if (lastBatchSampleTimestampUs <= firstBatchSampleTimestampUs) {
        Serial.println("[BATCH] Invalid sample timestamp span; discarding batch.");
        discardIncompleteBatch("invalid sample timestamp span");
      } else {
        sequenceNumber++;
        batchDoc["sequence"] = sequenceNumber;
        batchDoc["timestamp"] = millis();
        batchDoc["missed_samples"] = missedSamplesInBatch;
        float effectiveRateHz =
            ((float)(batchReadingCount - 1) * 1000000.0f) /
            (float)(lastBatchSampleTimestampUs - firstBatchSampleTimestampUs);
        batchDoc["effective_sampling_rate_hz"] = effectiveRateHz;
#if STRATATWIN_USE_PHYSICAL_ADXL345
        batchDoc["bridge_state"] = PHYSICAL_BRIDGE_STATE;
#else
        const char* stateName = "HEALTHY";
        switch (batchState) {
          case STATE_NORMAL:
            batchDoc["bridge_state"] = "HEALTHY";
            stateName = "NORMAL";
            break;
          case STATE_TRAFFIC:
            batchDoc["bridge_state"] = "NORMAL_LOAD";
            stateName = "TRAFFIC";
            break;
          case STATE_CRACK_STRESS:
            batchDoc["bridge_state"] = "WARNING_STRESS";
            stateName = "CRACK/STRESS";
            break;
          case STATE_LOOSE_BOLT:
            batchDoc["bridge_state"] = "CRITICAL_ANOMALY";
            stateName = "LOOSE BOLT";
            break;
        }
        Serial.print("[SIMULATION] Batch state: ");
        Serial.println(stateName);
#endif
        batchSequenceAssigned = true;
        batchReady = true;
      }
    }

    Serial.print("[SAMPLING] Seq #");
    Serial.print(sequenceNumber);
    Serial.print(" samples=");
    Serial.print(batchReadingCount);
    Serial.print(" interval_min_us=");
    Serial.printf("%llu",
                  (unsigned long long)(minSampleIntervalUs == UINT64_MAX
                                           ? 0
                                           : minSampleIntervalUs));
    Serial.print(" interval_max_us=");
    Serial.printf("%llu", (unsigned long long)maxSampleIntervalUs);
    Serial.print(" missed=");
    Serial.print(missedSamplesInBatch);
    Serial.print(" dropped_since_publish=");
    Serial.print(droppedSamplesSinceLastPublish);
    Serial.print(" clipped=");
    Serial.println(clippedSamplesInBatch);
  }

  if (batchReady && now - lastPublishAttempt >= MQTT_PUBLISH_INTERVAL_MS) {
    lastPublishAttempt = now;
    if (!client.connected()) {
      if (!batchWaitLogged) {
        Serial.print("[PUBLISH] Seq #");
        Serial.print(sequenceNumber);
        Serial.println(" retained; acquisition paused until this batch is sent.");
        batchWaitLogged = true;
      }
    } else {
      String jsonString;
      size_t serializedSize = serializeJson(batchDoc, jsonString);
      if (serializedSize == 0 || jsonString.length() != serializedSize) {
        Serial.print("[JSON] Serialization failed for Seq #");
        Serial.println(sequenceNumber);
      } else {
        size_t estimatedPacketSize =
            serializedSize + strlen(mqtt_topic) + MQTT_PACKET_OVERHEAD_MARGIN;
        Serial.print("[JSON] Seq #");
        Serial.print(sequenceNumber);
        Serial.print(" serialized bytes=");
        Serial.println(serializedSize);
        Serial.print("[MQTT] Estimated packet bytes including topic/header margin=");
        Serial.println(estimatedPacketSize);
        if (estimatedPacketSize > MQTT_BUFFER_SIZE) {
          Serial.print("[MQTT] Packet exceeds configured buffer; retained. Required=");
          Serial.print(estimatedPacketSize);
          Serial.print(" configured=");
          Serial.println(MQTT_BUFFER_SIZE);
        } else if (client.publish(mqtt_topic, jsonString.c_str())) {
          Serial.print("[PUBLISH] API success Seq #");
          Serial.print(sequenceNumber);
          Serial.println("; broker receipt is unverified.");
          batchDoc.clear();
          batchReadingCount = 0;
          batchReady = false;
          batchSequenceAssigned = false;
          batchWaitLogged = false;
          minSampleIntervalUs = UINT64_MAX;
          maxSampleIntervalUs = 0;
          missedSamplesInBatch = 0;
          droppedSamplesSinceLastPublish = 0;
          clippedSamplesInBatch = 0;
        } else {
          Serial.print("[PUBLISH] API failed Seq #");
          Serial.print(sequenceNumber);
          Serial.println("; completed batch retained for retry.");
        }
      }
    }
  }
}
