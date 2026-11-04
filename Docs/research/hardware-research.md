# StrataTwin – Hardware Research & Component Selection

**Phase:** 0 – Research & Planning  
**Issue:** Hardware Research, Component Evaluation & Selection  
**Status:** Research Completed – Proposed Hardware Configuration  
**Related Systems:** ESP32 Microcontrollers, Accelerometers, MQTT Communication, FastAPI Backend, Structural Health Monitoring (SHM)

---

## 1. ESP32 Development Boards Comparison

The system requires a microcontroller capable of handling sensor data acquisition, local processing, and wireless MQTT communication efficiently.

Three development board options were evaluated.

| Board Model | Architecture / Speed | Connectivity | Approx. GPIOs | Advantages | Disadvantages |
|---|---|---|---|---|---|
| ESP32-WROOM-32 | Dual-core, up to 240 MHz | Wi-Fi + Bluetooth | ~25 usable, board-dependent | Affordable, widely supported, reliable ecosystem | Limited processing resources compared to newer variants |
| ESP32-S3 | Dual-core, up to 240 MHz | Wi-Fi + BLE 5 | Board-dependent | Vector instructions, improved processing capabilities, suitable for Edge AI | Generally more expensive |
| ESP8266 (NodeMCU) | Single-core, up to 80 MHz | Wi-Fi | ~11 usable, board-dependent | Very affordable and simple to use | More limited processing and connectivity capabilities |

### Recommendation

The **ESP32-WROOM-32** is recommended for the initial physical prototype because it provides a good balance between cost, processing capability, GPIO availability, and wireless connectivity.

The ESP32-S3 remains a potential upgrade if more intensive edge processing or AI workloads are introduced in future development phases.

---

## 2. Accelerometer & Vibration Sensor Comparison

Structural Health Monitoring (SHM) requires sensors capable of detecting small vibrations and changes in the structural response of the bridge.

The following sensors were evaluated.

### 2.1. MPU6050 – 6-DOF Motion Sensor

- Combines a 3-axis accelerometer and a 3-axis gyroscope.
- Measures acceleration and angular velocity.
- Suitable for general motion detection, tilt monitoring, and rotational measurements.
- Supports I2C communication.

### 2.2. ADXL345 – 3-Axis Digital Accelerometer

- Measures acceleration across three axes (X, Y, and Z).
- Supports configurable measurement ranges and digital filtering.
- Offers configurable output data rates up to 3200 Hz, depending on operating mode and measurement configuration.
- Supports both I2C and SPI communication.
- Suitable for vibration measurement and frequency-domain analysis.

### 2.3. SW-420 – Basic Vibration Sensor

- Provides a digital vibration detection output.
- Detects whether vibration exceeds an adjustable sensitivity threshold.
- Does not provide calibrated acceleration measurements or a continuous waveform.
- Not suitable as the primary sensor for detailed vibration analysis or FFT-based frequency extraction.

**Conclusion:** The SW-420 was excluded from the proposed configuration because the project requires quantitative acceleration measurements rather than simple vibration detection.

---

## 3. Sensor Accuracy, Sampling Rate & Bandwidth

The ADXL345 and MPU6050 were compared based on their suitability for structural vibration monitoring.

| Specification | MPU6050 | ADXL345 |
|---|---|---|
| Measurement Type | 3-axis acceleration + 3-axis angular velocity | 3-axis acceleration |
| Resolution | 16-bit output | Up to 13-bit at ±16g |
| Maximum Output Data Rate | 1,000 Hz | 3,200 Hz |
| Configurable Bandwidth | Up to approximately 260 Hz | Up to approximately 1,600 Hz |
| Communication Interface | I2C | I2C and SPI |
| Main Application | Motion, tilt, and rotational measurements | Vibration and acceleration analysis |

### Evaluation

**MPU6050:**

Suitable for general motion monitoring, tilt detection, and rotational measurements. Its integrated gyroscope provides additional information about angular movement.

**ADXL345:**

More suitable for the proposed high-frequency vibration acquisition requirements because it supports higher output data rates and configurable bandwidth.

### Final Verdict

The **ADXL345 is the preferred primary vibration sensor**, while the MPU6050 can serve as a secondary sensor for monitoring motion and rotational behavior around bridge supports and joints.

*Technical note: Resolution, output data rate, and bandwidth are different specifications. The actual usable vibration frequency depends on the sensor configuration, filtering, mounting, sampling implementation, and signal quality.*

---

## 4. Sensor Placement Strategy

For the scaled bridge prototype, sensor placement is essential for capturing structural vibration patterns and identifying potential anomalies.

The proposed placement strategy includes three primary locations.

### 4.1. Mid-Span (Center of the Bridge)

**Purpose:** Capture significant vertical vibration responses and identify dominant structural frequencies.

The center of a simply supported bridge model is generally a useful location for observing the first bending mode because it often experiences significant displacement in that mode.

### 4.2. Quarter-Spans (L/4 and 3L/4)

**Purpose:** Monitor vibration distribution and detect differences in structural behavior.

Placing sensors at these positions helps capture additional vibration patterns and supports the identification of asymmetric responses and higher vibration modes.

### 4.3. Near Supports & Structural Joints

**Purpose:** Monitor localized structural behavior.

Sensors placed near supports and connection points can help detect:

- Changes in local vibration behavior.
- Rotational movement.
- Potential joint instability.
- Abnormal structural movement.

### Placement Recommendation

For the initial prototype, prioritize:

1. One ADXL345 at the bridge mid-span.
2. One MPU6050 near a bridge support or structural joint.

Additional sensors can be introduced at quarter-span positions as the prototype develops.

---

## 5. Estimated Component Prices in Egypt

The following prices represent estimated research-stage market prices in Egypt. Actual prices may vary depending on the supplier, availability, shipping, and product specifications.

### 5.1. ESP32-WROOM-32 Development Board

**Estimated Price:** 350–450 EGP

**Product Link:** [ESP32-WROOM-32 Development Board – Amazon Egypt](https://www.amazon.eg/-/en/HiLetgo-ESP-WROOM-32-Development-Microcontroller-Integrated/dp/B0718T232Z/)

![ESP32-WROOM-32 Development Board](https://microohm-eg.com/wp-content/uploads/2024/02/ESP-WROOM-32-WIFI-Bluetooth-Networking-Smart-Component-Development-Board-3.webp)

**Role:**
- Main edge processing unit.
- Collects data from connected sensors.
- Packages sensor readings into standardized JSON payloads.
- Transmits telemetry to the backend through Wi-Fi and MQTT.

### 5.2. ADXL345 Accelerometer Module

**Estimated Price:** 400–500 EGP

**Product Link:** [ADXL345 Digital Accelerometer – Amazon Egypt](https://www.amazon.eg/-/en/Arduino-ADXL345-Digital-Acceleration-Transmission/dp/B091JC974Q/)

![ADXL345 Digital Accelerometer Module](https://m.media-amazon.com/images/I/71YGnIBrVXL._AC_SX679_.jpg)

**Role:**
- Primary vibration measurement sensor.
- Installed at the bridge mid-span.
- Captures acceleration across three axes.
- Provides vibration data for signal processing, FFT, and natural frequency analysis.

### 5.3. MPU6050 Accelerometer & Gyroscope Module

**Estimated Price:** 120–200 EGP

**Product Link:** [MPU6050 Motion Sensor Module – Amazon Egypt](https://www.amazon.eg/-/en/Neuftech-MPU-6050-Gyroscope-Accelerometer-Raspberry/dp/B00PIMRJX6/)

![MPU6050 Accelerometer and Gyroscope Module](https://m.media-amazon.com/images/I/71f0b1cAs8L._AC_SX679_.jpg)

**Role:**
- Secondary motion and orientation sensor.
- Installed near a bridge support or structural joint.
- Measures acceleration and angular velocity.
- Provides supplementary information about rotational and motion changes.

### 5.4. Breadboard & Jumper Wires

**Estimated Price:** Approximately 100 EGP

**Product Link:** [Jumper Wires – Amazon Egypt](https://www.amazon.eg/-/en/Jumper-Dupont-Cable-2-54mm-Pieces/dp/B091BSMJFB/)

![Dupont Jumper Wires](https://m.media-amazon.com/images/I/61qxpP6M+-L._SX522_.jpg)

**Role:**
- Connects the ESP32 to the sensor modules.
- Allows solderless circuit assembly.
- Supports flexible sensor positioning during prototype testing.
- Makes it easier to modify and troubleshoot the circuit.

### 5.5. Estimated Total Prototype Cost

| Component | Estimated Cost |
|---|---:|
| ESP32-WROOM-32 | 350–450 EGP |
| ADXL345 | 400–500 EGP |
| MPU6050 | 120–200 EGP |
| Breadboard & Jumper Wires | ~100 EGP |
| **Estimated Total** | **970–1,250 EGP** |

The estimated component cost for one prototype node is approximately **970–1,250 EGP**, excluding shipping, additional power supplies, mounting materials, and other accessories.

---

## 6. Final Hardware Recommendation

### Recommended Configuration

**ESP32-WROOM-32 + ADXL345 (SPI) + MPU6050 (I2C)**

The proposed hardware configuration combines an affordable microcontroller with a primary high-frequency vibration sensor and a secondary motion sensor.

### Why This Configuration?

- **ESP32-WROOM-32:** Provides sufficient processing capability, Wi-Fi connectivity, and support for MQTT communication.
- **ADXL345:** Offers a higher configurable output data rate, making it suitable for the prototype's vibration acquisition and frequency analysis requirements.
- **SPI Interface:** Selected for communication between the ESP32 and ADXL345 to support efficient sensor data acquisition.
- **MPU6050:** Provides supplementary acceleration and angular velocity measurements for monitoring motion and rotational behavior near structural joints.

This configuration provides the required foundation for the initial StrataTwin physical prototype without introducing unnecessary hardware costs.

---

# 7. Hardware Components Breakdown & Functional Roles

This section explains how each hardware component contributes to the overall StrataTwin architecture and how sensor measurements are transferred to the Digital Twin.

## 7.1. ESP32-WROOM-32 – Main Controller & Edge Communication Unit

**Role:** Main microcontroller and edge processing unit attached to the physical bridge prototype.

**How It Works:**

The ESP32 collects raw acceleration and motion data from the connected sensors.

It processes and organizes the measurements into standardized JSON payloads before transmitting them to the FastAPI backend through Wi-Fi using the MQTT protocol.

**Why We Chose It:**

- Dual-core processor operating at up to 240 MHz.
- Built-in Wi-Fi and Bluetooth connectivity.
- Supports SPI and I2C sensor communication.
- Sufficient processing resources for sensor acquisition, data packaging, and network communication.

The ESP32 supports FreeRTOS-based multitasking, allowing sensor acquisition and network communication to be handled through separate tasks.

This helps reduce processing interruptions during continuous sensor acquisition.

## 7.2. ADXL345 – Primary Vibration Measurement Sensor

**Role:** Primary vibration and acceleration monitoring component.

**How It Works:**

The ADXL345 uses Micro-Electro-Mechanical Systems (MEMS) technology to measure acceleration along three axes (X, Y, and Z).

Its internal mechanical structure responds to acceleration, producing electrical signals that are converted into digital acceleration measurements.

When the bridge experiences dynamic loading or vibration, the sensor captures the resulting acceleration changes.

**Why We Chose It:**

- Three-axis acceleration measurement.
- Configurable output data rates up to 3200 Hz.
- SPI communication support.
- Configurable measurement ranges and digital filtering.
- Suitable for vibration signal acquisition and frequency-domain analysis.

The collected acceleration data can be processed using the Fast Fourier Transform (FFT) to identify dominant vibration frequencies and estimate structural natural frequencies.

Changes in these frequency patterns can be used as indicators of potential structural anomalies.

## 7.3. MPU6050 – Secondary Motion & Orientation Sensor

**Role:** Secondary sensor for monitoring acceleration and rotational movement near bridge supports and structural joints.

**How It Works:**

The MPU6050 integrates two measurement components:

- A 3-axis accelerometer that measures linear acceleration.
- A 3-axis gyroscope that measures angular velocity.

These measurements provide additional information about the bridge's movement and rotational behavior.

**Why We Chose It:**

- Provides six degrees of freedom (6-DOF) motion measurements.
- Supports tilt and rotational movement monitoring.
- Provides supplementary data for analyzing localized structural behavior.
- Offers an affordable solution for expanding the prototype's sensing capabilities.

When installed near a bridge support or connection joint, the MPU6050 can help identify changes in rotational behavior that may indicate unusual structural movement.

*Note: The MPU6050 measures acceleration and angular velocity, not direct structural displacement. Accurate displacement estimation requires additional signal processing and sensor calibration.*

## 7.4. Breadboard & Jumper Wires – Prototyping Infrastructure

**Role:** Temporary electrical connection and circuit prototyping components.

**How They Work:**

Breadboards and jumper wires allow the ESP32 and sensor modules to be connected without permanent soldering.

They provide flexibility when testing different circuit configurations and sensor positions.

**Why We Use Them:**

- Enable rapid circuit assembly.
- Simplify hardware troubleshooting.
- Allow sensors to be repositioned across different bridge sections.
- Support testing before designing a permanent PCB.

This flexibility allows the team to experiment with sensor placement, including mid-span, quarter-span, and support locations, before finalizing the physical hardware configuration.

---

## 8. Complete Hardware-to-Digital-Twin Data Pipeline

The selected hardware components form the foundation of the StrataTwin physical monitoring system.

The complete data flow is represented below:

```text
       PHYSICAL BRIDGE MODEL
                |
        Structural Vibrations
                |
        +-------+-------+
        |               |
        v               v
    ADXL345          MPU6050
  (Acceleration)  (Motion / Rotation)
        |               |
        +-------+-------+
                |
                v
        ESP32-WROOM-32
          Edge Node
                |
       Data Acquisition
       & JSON Packaging
                |
                v
          Wi-Fi / MQTT
                |
                v
        MQTT Broker
                |
                v
         FastAPI Backend
                |
       Data Validation
       & Signal Processing
                |
                v
       Database Storage
                |
                v
     FFT / Frequency Analysis
                |
                v
        Structural Analysis
                |
                v
        StrataTwin Digital Twin
                |
                v
       Interactive 3D Dashboard
```

### Final Outcome

This hardware configuration establishes the physical sensing foundation required for StrataTwin.

It enables the system to:

1. Capture real-time structural acceleration and motion measurements.
2. Collect vibration data suitable for frequency-domain analysis.
3. Transmit sensor telemetry wirelessly through MQTT.
4. Process and store measurements through the backend infrastructure.
5. Analyze vibration patterns and identify potential anomalies.
6. Reflect sensor conditions and abnormal structural regions in the interactive 3D Digital Twin.

---

**Document Status:** Hardware Research Completed – Phase 0 (Research & Planning)

**Implementation Note:** The component selection and technical configuration represent the proposed hardware design. Actual sampling performance, communication reliability, sensor calibration, and vibration analysis accuracy must be validated through physical prototype testing.
