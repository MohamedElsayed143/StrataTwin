# StrataTwin – Bridge Prototype Design & Simulation Research

**Project Phase:** Phase 0 – Research & Planning  
**Document Type:** Bridge Design, Material Selection & Simulation Research  
**Status:** Proposed Design and Technical Approach

---

## 1. Suitable Bridge Design and Dimensions

To demonstrate structural vibration monitoring and modal analysis, a **Simply Supported Truss Bridge** or a **Straight Beam Bridge** is a practical choice for the initial physical prototype.

### Proposed Dimensions

| Parameter | Proposed Dimension |
|---|---:|
| Length | 100 cm (1 meter) |
| Width | 15 cm |
| Height | 15–20 cm (for truss design) |

### Design Rationale

A 1-meter span provides enough room to demonstrate measurable structural vibrations while remaining compact enough for a laboratory desk presentation.

The expected natural frequency range should be determined through structural calculations or experimental testing rather than assumed from the dimensions alone. The ADXL345 can capture vibration signals within an appropriate configured sampling rate and measurement bandwidth.

**Design Considerations:**
- The bridge should have clearly defined support conditions.
- Sensor mounting points should be accessible.
- The structure should allow repeatable vibration tests.
- The design should provide accessible locations for introducing controlled defects.
- The bridge should be rigid enough to maintain its shape while allowing measurable vibration.

---

## 2. Construction Materials Comparison & Estimated Costs

The following materials were compared based on cost, stiffness, vibration behavior, availability, and ease of fabrication in Egypt.

| Material | Advantages | Limitations | Estimated Cost (EGP) |
|---|---|---|---:|
| **MDF Wood (5mm)** | Affordable and easy to cut and assemble. | Material damping may reduce vibration amplitude; stiffness depends on geometry and construction. | 150–200 |
| **Acrylic (5mm)** | Professional appearance, relatively stiff, and suitable for laser cutting. | Brittle and may crack around holes or concentrated loads. | 300–450 |
| **3D-Printed PLA** | Highly customizable geometry and easy integration of mounting features. | A full 1-meter structure may require substantial printing time and material. | 600+ |

*Prices are preliminary estimates and may vary depending on dimensions, fabrication method, supplier, and material availability.*

### Recommendation: 5mm Laser-Cut Acrylic

Acrylic is recommended for the initial prototype because it offers:
- A clean and professional appearance.
- Accurate fabrication through laser cutting.
- Relatively high stiffness for a lightweight prototype.
- Convenient integration of sensor mounting points and structural joints.

However, the final material choice should consider the desired vibration response. Material stiffness, damping, joint design, and support conditions all influence the measured natural frequencies.

---

## 3. Suitable Simulation Software – The Digital Twin Architecture

StrataTwin will use a combination of 3D visualization and numerical simulation to represent the physical bridge and its structural behavior.

### 3.1 Frontend – 3D Visualization

**Recommended Technology: Three.js / React Three Fiber**

This technology will provide the interactive 3D environment for the StrataTwin dashboard.

**Planned Capabilities:**
- Render the bridge as an interactive 3D model.
- Display sensor locations on the bridge.
- Represent ESP32 devices and sensor connections where useful.
- Display live telemetry and sensor information through interactive elements.
- Highlight structural regions when abnormal behavior is detected.
- Visualize vibration measurements and historical data.

### 3.2 Backend – Telemetry and Data Simulation

**Recommended Technology: Python (NumPy / SciPy)**

Python will be used to generate synthetic vibration signals while the physical hardware is unavailable.

The simulation can generate signals using:
- Sine waves representing vibration components.
- Random noise to approximate measurement noise.
- Configurable frequency and amplitude parameters.
- Different signal conditions representing healthy and damaged states.

The generated telemetry can then be transmitted to the backend and displayed through the StrataTwin dashboard.

**Purpose:** This approach allows frontend and backend development to continue before the physical bridge and sensor hardware are completed.

---

## 4. Understanding Modal Analysis

**Modal Analysis** is the study of a structure's dynamic characteristics, including its natural frequencies, mode shapes, and damping ratios.

Every physical structure has natural frequencies determined by its mass distribution, stiffness, geometry, and boundary conditions.

For a simplified single-degree-of-freedom system, the natural frequency can be approximated by:

\[
f_n = \frac{1}{2\pi}\sqrt{\frac{k}{m}}
\]

Where:

- \(f_n\) = Natural frequency in Hz.
- \(k\) = Effective stiffness.
- \(m\) = Effective mass.

### Application in StrataTwin

The Python simulator will initially represent the bridge using configurable vibration parameters.

- **Healthy Condition:** The simulation generates signals using a baseline natural frequency.
- **Damaged Condition:** The simulation reduces the effective stiffness parameter, producing a lower natural frequency.
- **Detection:** The backend analyzes the signal and identifies changes in its frequency characteristics.

A reduction in stiffness can cause a decrease in natural frequency, assuming the effective mass and other relevant conditions remain approximately unchanged.

**Important:** Real structural damage does not always produce a simple or easily detectable frequency shift. Temperature, sensor placement, support conditions, and measurement noise can also affect the observed results.

---

## 5. Simulating Structural Defects – Digital Trigger

The initial development phase will focus on software-based damage simulation before introducing physical defects.

### 5.1 Digital Simulation (Current Focus)

The Python backend will include a mechanism for triggering a simulated structural defect.

This can be implemented through:
- A dedicated API endpoint.
- A `Trigger Damage` button in the dashboard.
- A configurable damage parameter in the simulation engine.

When triggered, the simulator will:
1. Reduce the effective stiffness parameter.
2. Generate a corresponding change in the simulated vibration frequency.
3. Optionally introduce additional noise or abnormal vibration components.
4. Send the updated telemetry to the backend.
5. Allow the dashboard to identify and highlight the affected structural region.

The Three.js frontend will visually represent the affected region using a red highlight or another clearly distinguishable warning state.

### 5.2 Physical Simulation (Future Phase)

The physical bridge can later include removable or adjustable structural connections to introduce controlled changes in stiffness.

Possible approaches include:
- Removable bolts at selected joints.
- Adjustable connections.
- Replaceable structural members.

These modifications will allow the team to compare simulated damage with experimentally measured structural responses.

---

## 6. Future Hardware Synchronization – Digital vs. Physical

The initial development stage will use synthetic data. Physical synchronization will be introduced after the bridge prototype and sensor hardware are ready.

### Planned Synchronization Workflow

1. **Build the Physical Prototype:** Construct the bridge using the selected material and dimensions.
2. **Install Sensors:** Mount the ADXL345 at the selected measurement locations and connect it to the ESP32.
3. **Collect Real Measurements:** Capture acceleration data while applying controlled vibration tests.
4. **Process Sensor Data:** Apply filtering and FFT (Fast Fourier Transform) to identify dominant frequency components.
5. **Compare Results:** Compare the measured frequency characteristics with the Python simulation.
6. **Calibrate the Simulator:** Adjust the simulation parameters to better represent the measured behavior of the physical bridge.
7. **Synchronize the Dashboard:** Display physical sensor measurements and simulated structural behavior through the same StrataTwin interface.

### Important Technical Considerations

- FFT estimates the frequency components present in sampled measurements.
- The sampling frequency must be sufficiently high for the frequency range being analyzed.
- Sensor calibration and mounting quality affect measurement reliability.
- A single sensor may not capture every vibration mode effectively.
- Exact 1:1 synchronization is a target for calibration, not something that can be guaranteed without experimental validation.

---

## 7. Conclusion

The proposed bridge prototype and simulation architecture provide a practical foundation for developing StrataTwin in stages.

The initial approach combines a compact physical bridge design, accessible construction materials, Python-based synthetic vibration generation, and an interactive Three.js dashboard.

This allows the team to develop and test the Digital Twin software before completing the physical prototype. Once the hardware is available, real ADXL345 measurements can be integrated and compared with the simulated data to improve synchronization and structural condition monitoring.

**Document Status:** Proposed bridge design and simulation approach. Material selection, dimensions, frequency characteristics, and damage-detection behavior remain subject to practical testing and validation.
