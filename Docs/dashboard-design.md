# StrataTwin – Dashboard Design Plan

## 1. 3D Technology Comparison

### 1.1. What Is a 3D Library?

A 3D library is a software tool that allows developers to display and interact with 3D models, such as the bridge structure, directly within a web application.

It provides the functionality required to render 3D objects, manage lighting and cameras, handle user interactions, and visualize real-time data.

### 1.2. Available Technologies

- **Three.js:** One of the most widely used JavaScript 3D libraries. It has a large community, extensive documentation, and numerous tutorials. It offers significant flexibility for custom 3D scenes but requires developers to implement many features themselves.
- **Babylon.js:** A comprehensive 3D engine with built-in development tools, including a scene inspector, physics support, and UI integration. It provides more ready-made functionality and can simplify development.
- **CesiumJS:** A specialized 3D geospatial platform designed for real-world maps, geographic data, terrain visualization, and location-based applications.

### 1.3. Technology Comparison

| Criteria | Three.js | Babylon.js | CesiumJS |
|---|---|---|---|
| Ease of Learning | Medium | Relatively Easy | More Difficult |
| Main Purpose | Custom 3D Scenes | Interactive 3D Applications | Geographic Visualization |
| Flexibility | High | High | Specialized for Geospatial Data |
| Built-in Tools | Limited | Extensive | Geospatial Tools |
| Best Use Case | Custom 3D Bridge Models | Feature-Rich 3D Dashboards | Real-World Geographic Models |

### 1.4. Recommendation

**Recommended Technology: Three.js**

Three.js is the preferred option for the StrataTwin dashboard, particularly when combined with React Three Fiber if the frontend is developed using React.

The main reasons are:

- A large developer community and extensive learning resources.
- High flexibility when creating custom bridge models and sensor markers.
- Support for real-time scene updates and interactive visualizations.
- Compatibility with React through React Three Fiber.
- A suitable foundation for highlighting abnormal bridge regions and visualizing sensor data.

Babylon.js remains a strong alternative if the project requires more built-in development tools and functionality.

---

## 2. Bridge 3D Model Design

### 2.1. Available Approaches

There are two main approaches to creating the bridge model.

**Approach 1: Procedural Modeling Using Code**

Build the bridge using basic 3D geometries, such as boxes, cylinders, and other geometric shapes.

These components can represent:

- Bridge deck.
- Support pillars.
- Structural cables.
- Main towers.
- Other structural elements.

Advantages:
- Fast to implement.
- Easy to modify programmatically.
- Suitable for the initial prototype.
- Allows direct control over individual bridge components.

**Approach 2: External Modeling Using Blender**

Create a detailed bridge model using Blender, then export it in glTF or GLB format for integration into the web application.

Advantages:
- More realistic appearance.
- Greater control over structural details.
- Better visual quality.
- Easier to work with complex geometry and materials.

### 2.2. Recommendation

Start with a simple procedural bridge model for the initial prototype.

Once the dashboard functionality and sensor visualization are stable, replace it with a more detailed Blender model exported in glTF/GLB format.

The model should maintain identifiable structural sections so that abnormal regions can be highlighted independently.

---

## 3. Sensor Visualization

### 3.1. Sensor Representation

Each physical sensor is represented by a small 3D marker, such as a sphere or an icon, positioned according to its actual location on the bridge model.

Each marker corresponds to a specific sensor registered in the StrataTwin system.

### 3.2. Sensor Status Indicators

Sensors use a consistent color-coding system to communicate their operational status.

| Color | Status | Description |
|---|---|---|
| Green | Normal | Sensor is online and readings are within acceptable limits. |
| Yellow | Warning | Readings are approaching or exceeding the warning threshold. |
| Red | Alert | Readings have exceeded the critical threshold. |
| Gray | Offline | Sensor is disconnected or has stopped transmitting data. |

### 3.3. Sensor Interaction

When the operator clicks a sensor marker, a details panel appears containing:

- Sensor name and unique identifier.
- Sensor type.
- Physical location on the bridge.
- Latest recorded reading.
- Current operational status.
- Mini vibration graph showing recent measurements.

The selected sensor should also be highlighted in the sensor list to maintain consistency between the 3D view and dashboard controls.

---

## 4. Abnormal Region Detection & Visualization

### 4.1. Overview

When sensor readings indicate abnormal structural behavior, the corresponding section of the 3D bridge model is highlighted.

This allows operators to identify potentially affected areas without manually examining individual sensor readings.

### 4.2. Highlighting Methods

The dashboard can use several visual techniques to communicate abnormal conditions.

**1. Color Highlighting**

The affected bridge section changes color according to the severity of the detected condition:

- Yellow: Warning condition.
- Red: Critical condition.

**2. Glow or Pulse Effects**

Abnormal regions can use a subtle glowing or pulsing animation to attract the operator's attention.

**3. Heatmap Visualization**

A heatmap can represent the distribution and severity of vibration measurements across the bridge.

Colors transition from green to yellow and red according to the configured thresholds.

### 4.3. Interaction & Behavior

- Clicking a highlighted region displays the associated sensors and their latest readings.
- The dashboard identifies which sensors contributed to the abnormal condition.
- The affected region returns to its normal appearance once the associated readings return within acceptable limits and the recovery condition is satisfied.
- Historical alerts remain available for review even after the condition has been resolved.

**Implementation Consideration:** Abnormal region highlighting should be based on predefined sensor-to-structure mappings and configured thresholds rather than arbitrary visual changes.

---

## 5. Dashboard Layout & User Experience

### 5.1. General Overview

The StrataTwin dashboard is designed as a centralized monitoring interface built around an interactive 3D bridge model.

The main objective is to allow operators to understand the overall bridge condition immediately while providing access to detailed sensor information when needed.

### 5.2. Main Layout Components

**1. Top Navigation Bar**

Displays the main system information:

- Project name (StrataTwin).
- Overall bridge condition (Normal / Warning / Alert).
- System and network connection status.
- Last data update timestamp.

**2. Left Sidebar – Sensor Management**

Contains:

- Registered sensor list.
- Individual sensor status indicators.
- Sensor type filters.
- Operational status filters.
- Sensor selection controls.

**3. Center Area – 3D Bridge Visualization**

Occupies approximately 60% of the main dashboard area.

Displays:

- Interactive 3D bridge model.
- Sensor markers and their status colors.
- Highlighted abnormal structural regions.
- Camera controls for zooming, rotating, and navigating the model.

**4. Right Sidebar – Details Panel**

Displays contextual information about the currently selected sensor or structural region.

Information includes:

- Name and identifier.
- Sensor type or structural region.
- Latest readings.
- Operational status.
- Mini vibration graph.
- Related alerts, when applicable.

**5. Bottom Panel – Graphs & Recent Alerts**

Contains two main sections:

- Live vibration graphs.
- Recent system alerts and notifications.

### 5.3. Layout Sketch

```text
+------------------------------------------------------+
| StrataTwin | Status: Normal | Online | Last Update   |
+------------+----------------------------+------------+
|            |                            |            |
|  Sensors   |                            | Selected   |
|  & Filters |       3D Bridge View        | Sensor /   |
|            |                            | Region     |
|  S1 Green  |     (Markers + Highlights)  | Details    |
|  S2 Green  |                            |            |
|  S3 Gray   |                            |            |
|            |                            |            |
+------------+----------------------------+------------+
| Live Vibration Graphs       | Recent Alerts          |
+-----------------------------+------------------------+
```

### 5.4. Dashboard Interaction Behavior

- Selecting a sensor marker in the 3D view automatically selects the corresponding sensor in the sidebar.
- Selecting a sensor from the sidebar highlights its marker in the 3D view.
- A new alert automatically highlights the affected structural region.
- Clicking an alert focuses the 3D camera on the corresponding sensor or affected region.
- Selecting a structural region displays its associated sensors and readings.
- On smaller screens, the side panels collapse into expandable drawers to preserve visibility of the 3D bridge model.

---

## 6. Graphs & Alert Management

### 6.1. Real-Time Graphs

The dashboard provides interactive graphs to monitor vibration measurements and identify abnormal patterns.

**Live Vibration Graph**

Displays the latest vibration readings for the selected sensor and updates as new telemetry data arrives.

**Time Range Selection**

Operators can switch between the following time ranges:

- Last 5 minutes.
- Last 1 hour.
- Last 24 hours.

**Threshold Visualization**

The graph displays predefined threshold lines:

- Yellow line: Warning threshold.
- Red line: Critical threshold.

This allows operators to understand how current measurements compare with the configured limits.

**Multi-Sensor Comparison**

The dashboard supports comparing up to three sensors on the same graph to identify differences and potential correlations between structural locations.

### 6.2. Alert Classification

The system categorizes notifications into three primary alert levels.

| Alert Type | Color | Description |
|---|---|---|
| Warning | Yellow | A reading has reached or exceeded the warning threshold. |
| Critical Alert | Red | A reading has reached or exceeded the critical threshold. |
| Offline | Gray | A sensor has stopped transmitting data. |

### 6.3. Alert Information

Each alert entry contains:

- Sensor name and identifier.
- Physical sensor location.
- Alert severity.
- Recorded measurement value.
- Timestamp of the event.

### 6.4. Alert Behavior

- Newly generated alerts appear at the top of the recent alerts list.
- The affected structural region is highlighted in the 3D view.
- Clicking an alert selects the corresponding sensor and focuses the camera on its location.
- Alerts are automatically marked as resolved when the associated readings return to acceptable levels and satisfy the configured recovery conditions.
- Operators can acknowledge alerts to indicate that they have been reviewed.
- Acknowledging an alert stops its attention-grabbing animation without automatically resolving the underlying condition.

---

## 7. Dashboard Wireframes

The following wireframes illustrate the proposed dashboard structure and its main interaction states.

### 7.1. Main Dashboard – Normal State

```text
+------------------------------------------------------+
| StrataTwin | Status: Normal | Online | 12:30:05      |
+------------+----------------------------+------------+
| Sensors    |                            | Selected   |
|            |                            | Sensor     |
| [Filter v] |                            |            |
|            |                            | ---------- |
| o S1 Green |       3D Bridge View        | Name: S2   |
| o S2 Green |                            | Type: Vib  |
| o S3 Gray  |      (o)       (o)          | Status:    |
|            |          (o)                | Normal     |
|            |                            | Reading:   |
|            |                            | 0.4 mm/s   |
|            |                            |            |
|            |                            | [Mini      |
|            |                            |  Graph]    |
+------------+----------------------------+------------+
| Vibration Graph (5m | 1h | 24h) | Recent Alerts      |
| ~~~~~~~~~/\~~~~~~~~~~~~~~~~~~~~|                    |
| ---- Warning Threshold ------- | ! S4 Warning 12:10 |
|                                | ! S2 Alert 11:55   |
+------------------------------------------------------+
```

### 7.2. Alert State – Abnormal Region Detected

```text
+------------------------------------------------------+
| StrataTwin | Status: ALERT | Online | 12:31:10       |
+------------+----------------------------+------------+
| Sensors    |                            | Alert      |
|            |       3D Bridge View        | Details    |
| o S1 Green |                            |            |
| o S2 Red   |        (o)                 | Sensor: S2 |
| o S3 Green |      [RED REGION]          | Type: Vib  |
|            |          (o)               |            |
|            |                            | Reading:   |
|            |                            | Critical   |
|            |                            |            |
|            |                            | [Acknowledge]
+------------+----------------------------+------------+
| Live Vibration Graph          | Recent Alerts        |
| ~~~~~~~~~~~~~/\_______________| ! S2 Critical 12:31 |
| ---- Warning Threshold ------ | ! S4 Warning 12:10  |
| ---- Critical Threshold ----- |                    |
+------------------------------------------------------+
```

### 7.3. Design Objective

The proposed dashboard aims to provide a clear and interactive monitoring environment where operators can:

1. Monitor the overall structural condition of the bridge.
2. Identify abnormal sensor readings and affected regions.
3. Inspect individual sensors and their historical measurements.
4. Track real-time vibration data through interactive graphs.
5. Review, acknowledge, and monitor alerts.
6. Navigate the bridge model to investigate potential structural problems.

**Document Status:** Dashboard Design Proposal – Phase 0 (Research & Planning)

**Implementation Note:** All layouts, interactions, and visualization features described in this document represent the proposed dashboard design. Their implementation and integration with the actual backend and sensor data pipeline will be addressed during subsequent development phases.
