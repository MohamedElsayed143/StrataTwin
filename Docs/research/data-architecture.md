# StrataTwin – Data Architecture & Database Design Plan

**Phase:** 0 – Research & Planning  
**Issue:** Database Schema & Data Architecture Design  
**Status:** Architecture Proposal (Not Yet Fully Implemented)  
**Related Hardware & Backend:** ESP32 Microcontrollers, FastAPI Backend Engine, Relational Database Storage

---

## 1. Purpose

The purpose of the data architecture in StrataTwin is to establish a robust, scalable, and structured environment for storing, querying, and managing high-frequency sensor data streams alongside persistent device metadata.

The system must efficiently capture telemetry logs without locking or affecting core device registry tables.

Furthermore, the architecture must maintain data integrity and avoid introducing significant write latency during peak sensor transmission intervals. The primary objective is to provide a reliable, scalable, and query-optimized persistence layer.

## 2. Core Architecture & Communication Protocols

To establish a seamless data pipeline, the architecture incorporates two primary communication methodologies:

- **MQTT Protocol:** Used for lightweight, asynchronous, and high-frequency telemetry streaming from distributed ESP32 nodes.
- **REST API:** Used for synchronous operations, including device registration, authentication, device onboarding, and system configuration.

These two communication methods complement each other, ensuring efficient telemetry transmission while maintaining reliable device management and backend communication.

## 3. End-to-End Data Flow Pipeline

Data flows sequentially from the hardware layer to the persistent database through the following stages:

1. **Physical Sensing Layer:** ESP32 microcontrollers capture real-time environmental metrics, including temperature, humidity, and vibration.
2. **Edge Transmission Layer:** Sensor readings are serialized into a standardized JSON structure and transmitted securely over Wi-Fi using MQTT.
3. **Backend Ingestion Layer:** The FastAPI backend asynchronously receives incoming telemetry messages through an active MQTT broker subscription.
4. **Persistence Layer:** The backend validates, processes, and commits the received records to the database storage engine.

### Pipeline Flow Representation

```text
[ESP32 Microcontrollers]
          |
     (Wi-Fi / MQTT)
          |
          v
   [Central MQTT Broker]
          |
   (Asynchronous Subscription)
          |
          v
   [FastAPI Backend Engine]
          |
   (Validation & Processing)
          |
          v
   [Database Storage Engine]
```

## 4. Standardized Sensor JSON Payload Structure

To ensure data consistency and seamless parsing across backend services, all incoming telemetry payloads must follow a standardized JSON structure.

### Example Payload

```json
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
```

**Payload Field Descriptions:**

- `device_id`: Unique identifier assigned to the ESP32 device.
- `timestamp`: Unix timestamp indicating when the sensor readings were captured.
- `readings`: Contains the environmental measurements collected by the device.
- `status`: Contains device health and connectivity information, including battery level and Wi-Fi signal strength (RSSI).

## 5. Database Schema Design

To balance high-frequency telemetry write performance with the structural integrity of persistent device information, the database is organized around two core entities.

### 5.1. Devices Table (Static Metadata)

Responsible for managing the permanent device registry and associated metadata.

**Proposed Fields:**
- `device_id` – Primary Key and unique device identifier.
- `device_name` – Human-readable device name.
- `deployment_location` – Physical location where the device is installed.
- `registration_timestamp` – Date and time the device was registered.
- `operational_status` – Current operational state of the device.

### 5.2. Sensor Readings Table (Time-Series Log)

Designed to store continuous, high-frequency telemetry data while supporting efficient historical queries and aggregation.

**Proposed Fields:**
- `reading_id` – Primary Key for each recorded reading.
- `device_id` – Foreign Key referencing the Devices table.
- `timestamp` – Timestamp indicating when the reading was captured.
- `temperature` – Recorded temperature value.
- `humidity` – Recorded humidity value.
- `vibration_x` – Recorded vibration measurement.

**Database Optimization Considerations:**

- Indexing `device_id` and `timestamp` to accelerate historical queries.
- Keeping telemetry records separate from static device metadata to reduce unnecessary contention.
- Optimizing time-based queries and aggregations for historical sensor analysis.

## 6. Main Backend API Endpoints

The FastAPI backend exposes a set of RESTful endpoints to support device management and telemetry retrieval.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/devices/register` | Registers a new ESP32 hardware device in the system database. |
| GET | `/api/v1/telemetry/latest/{device_id}` | Retrieves the most recent telemetry snapshot for a specific device. |
| GET | `/api/v1/telemetry/history` | Retrieves historical telemetry data filtered by date range, device identifier, and metric type. |

## 7. Connection Failure & Recovery Strategy

To maintain system reliability and prevent data loss during unstable network conditions, the architecture incorporates the following recovery mechanisms.

### 7.1. Local Flash Caching

When Wi-Fi connectivity is interrupted, the ESP32 temporarily stores telemetry records in its local flash memory using the LittleFS file system.

Once connectivity is restored, the device can transmit the cached records to the backend.

### 7.2. Exponential Backoff

The device uses an exponential backoff algorithm with randomized jitter when attempting to reconnect to the MQTT broker.

This prevents excessive reconnection requests and reduces the risk of server congestion when multiple devices experience simultaneous network failures.

### 7.3. Message Delivery & Offline Detection

- **MQTT QoS Level 1:** Provides at-least-once message delivery, ensuring that messages are acknowledged by the broker, although duplicate delivery may occur.
- **Last Will and Testament (LWT):** Allows the MQTT broker to automatically publish a predefined offline status message if a device unexpectedly disconnects.

Together, these mechanisms improve fault tolerance, support automatic recovery, and help maintain telemetry continuity during temporary network interruptions.

---

**Document Status:** Architecture Proposal – Phase 0 (Research & Planning)

**Implementation Note:** The architecture, database schema, and communication mechanisms described in this document represent the proposed system design and should not be considered fully implemented until verified against the actual backend and hardware implementation.
