   
StrataTwin       Data Architecture & Database Design Plan

Phase: 0 is Research & Planning  
Issue: Database Schema & Data Architecture Design  
Status: Architecture proposal (not yet fully implemented)  
Related hardware & backend:** ESP32 Microcontrollers, FastAPI Backend Engine, Relational Storage  



1. Purpose
The purpose of the data architecture in StrataTwin is to establish a robust, scalable, and structured environment for storing, querying, and managing high-frequency sensor streams alongside persistent device metadata.

The system must efficiently capture telemetry logs without locking core registry tables.
The system **must not** compromise data integrity or introduce significant write latencies during peak sensor transmission intervals. The primary goal is to maintain a reliable, query-optimized persistence layer.



2. Core Architecture & Communication Protocols
To establish a seamless data pipeline, the architecture evaluates and incorporates two primary communication methodologies:
MQTT Protocol: Utilized for lightweight, asynchronous, high-frequency telemetry streaming from distributed ESP32 nodes.
REST API:Utilized for synchronous operations, device onboarding, authentication handshakes, and system configuration fallbacks.



3. End-to-End Data Flow Pipeline
The data flows sequentially and securely from the hardware layer down to the persistent database:
1. Physical Sensing Layer: ESP32 microcontrollers capture real-time environmental metrics (temperature, humidity, vibration).
2. Edge Transmission Layer: Data packets are serialized into a standardized JSON structure and transmitted securely over Wi-Fi via MQTT.
3. Backend Ingestion Layer: The FastAPI backend asynchronously captures incoming telemetry messages via an active broker subscription.
4. Persistence Layer: The backend validates and commits the records into the database storage engine.

- Pipeline Flow Representation:
[ESP32 Microcontrollers]
│ (Wi-Fi / MQTT)
▼
[Central MQTT Broker]
│ (Async Subscription)
▼
[FastAPI Backend Engine]
│ (Validation & Processing)
▼
[Database Storage Engine]




 4. Standardized Sensor JSON Payload Structure
To ensure data uniformity and seamless parsing across microservices, all incoming telemetry payloads adhere to the following schema:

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
5. Database Schema Design
To balance write performance for continuous telemetry with structural integrity for static entities, the database is split into two core entities:

Devices Table (Static Metadata):

Manages permanent device registry information.

Contains fields such as device_id (Primary Key), device name, physical deployment location, registration timestamp, and operational status flags.

Sensor Readings Table (Time-Series Log):

Acts as an optimized high-frequency log table.

Contains fields such as reading_id, device_id (Foreign Key), timestamp indices, and individual metric columns to ensure fast historical aggregation.

6. Main Backend API Endpoints
The backend engine exposes a well-defined set of RESTful endpoints:

POST /api/v1/devices/register - Registers a new ESP32 hardware board into the system database.

GET /api/v1/telemetry/latest/{device_id} - Fetches the most recent snapshot reading for a specific device.

GET /api/v1/telemetry/history - Queries historical telemetry metrics filtered by date ranges, device identifiers, and metric types.

7. Connection Failure & Recovery Strategy
To ensure high resilience against unstable network conditions:

Local Flash Caching: When Wi-Fi connectivity drops, the ESP32 redirects telemetry logging to local flash memory using LittleFS storage.

Exponential Backoff: Reconnection attempts use an intelligent backoff algorithm with randomized jitter to prevent server congestion.

Queue Syncing & QoS: Implements MQTT QoS Level 1 to guarantee at-least-once message delivery, alongside Last Will & Testament (LWT) configurations for offline detection.
