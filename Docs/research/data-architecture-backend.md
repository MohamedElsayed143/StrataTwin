# StrataTwin Data Architecture & Database Design Plan

**Phase:** 0 Research & Planning  
**Issue:** Database Schema & Data Architecture Design  
**Status:** Architecture proposal (not yet fully implemented)  
**Related hardware & backend:** ESP32 Microcontrollers, FastAPI Backend Engine, Relational Storage  

---

## 1. Purpose
The purpose of the data architecture in StrataTwin is to establish a robust, scalable, and structured environment for storing, querying, and managing high-frequency sensor streams alongside persistent device metadata. 
The system must efficiently capture telemetry logs without locking core registry tables. 
The system must not compromise data integrity or introduce significant write latencies during peak sensor transmission intervals. The primary goal is to maintain a reliable, query-optimized persistence layer.

---

## 2. Core Architecture & Communication Protocols
To establish a seamless data pipeline, the architecture evaluates and incorporates two primary communication methodologies:
* **MQTT Protocol:** Utilized for lightweight, asynchronous, high-frequency telemetry streaming from distributed ESP32 nodes.
* **REST API:** Utilized for synchronous operations, device onboarding, authentication handshakes, and system configuration fallbacks.

---

## 3. End-to-End Data Flow Pipeline
The data flows sequentially and securely from the hardware layer down to the persistent database:
1. **Physical Sensing Layer:** ESP32 microcontrollers capture real-time environmental metrics (temperature, humidity, vibration).
2. **Edge Transmission Layer:** Data packets are serialized into a standardized JSON structure and transmitted securely over Wi-Fi via MQTT.
3. **Backend Ingestion Layer:** The FastAPI backend asynchronously captures incoming telemetry messages via an active broker subscription.
4. **Persistence Layer:** The backend validates and commits the records into the database storage engine.

### Pipeline Flow Representation
```text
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
