# Dashboard Design

## 1. Tech Comparison

### What is a 3D library?
A 3D library is a ready-made tool that lets us show 3D models (like our bridge) inside a web page.

### Options
- **Three.js**: the most popular. Huge community and many tutorials. Flexible, but we build many things ourselves.
- **Babylon.js**: more built-in tools (inspector, UI). Easier to start with.
- **CesiumJS**: made for real-world maps and locations.

### Comparison Table

| Criteria | Three.js | Babylon.js | CesiumJS |
|---|---|---|---|
| Ease of learning | Medium | Easier | Harder |
| Best for | Custom 3D scenes | Quick dashboards | Real-world maps |

### Recommendation
We recommend Three.js (with React Three Fiber if the frontend uses React).
Reasons: largest community, flexible for custom bridge models and sensor markers, and supports real-time updates.
Babylon.js is a good alternative if we want built-in tools.

## 2. Bridge Model

### Approaches
1. **Build with code**: use simple shapes (boxes, cylinders) to form the deck, pillars and cables. Fast, good for a first prototype.
2. **Model in Blender**: design a detailed bridge, export it as a glTF file, and load it in the web page. Looks more realistic.

### Recommendation
Start with a simple model built from code for the prototype, then move to a glTF model made in Blender for a more realistic look.

## 3. Sensors Display


### Approach
Each sensor is shown as a small marker (a sphere or icon) placed at its real position on the 3D bridge model.

### Status Colors
- **Green**: sensor is working and values are normal.
- **Yellow**: values are close to the limit (warning).
- **Red**: values are abnormal (alert).
- **Gray**: sensor is offline.

### Interaction
Clicking a marker opens a small panel with the sensor name, type, latest reading, and a mini vibration graph.


## 4. Abnormal Regions


### Approach
When sensor readings become abnormal, the affected part of the 3D bridge is highlighted so the operator can see the problem location immediately.

### Highlighting Methods
- **Color change**: the bridge section turns yellow (warning) or red (alert).
- **Glow or pulse**: the abnormal area blinks softly to attract attention.
- **Heatmap**: colors fade from green to red based on vibration level across the bridge.

### Behavior
- Clicking a highlighted region shows which sensors are affected and their readings.
- The region returns to normal color once readings are back within limits.

## 5. Dashboard Layout

### Overview
The dashboard is a single screen built around the 3D bridge model. The operator sees the bridge state first, and details only when needed.

### Layout Areas
- **Top bar**: project name, overall bridge status (Normal / Warning / Alert), connection status, and last update time.
- **Center (about 60% of the screen)**: the 3D bridge view with sensor markers and highlighted abnormal regions.
- **Right panel**: details for the selected sensor or region (name, type, latest reading, mini vibration graph).
- **Bottom panel**: live vibration graphs and the recent alerts list (see Section 6).
- **Left sidebar**: sensor list with status colors, plus filters (sensor type, status).

### Layout Sketch
+--------------------------------------------------+
| StrataTwin | Status: Normal | Online | 12:30:05  |
+----------+---------------------------+-----------+
| Sensors  |                           | Selected  |
| list &   |      3D Bridge View       | sensor /  |
| filters  |   (markers + highlights)  | region    |
|          |                           | details   |
+----------+---------------------------+-----------+
| Vibration graphs          | Recent alerts         |
+--------------------------------------------------+

### Behavior
- Clicking a marker or a sensor in the list selects it in both places and fills the right panel.
- A new alert appears in the alerts list and highlights the affected region in the 3D view.
- Clicking an alert focuses the camera on the affected region.
- On small screens, the side panels collapse into drawers so the 3D view stays visible.


## 6. Graphs & Alerts
### Graphs
- **Live vibration graph**: shows the latest readings of the selected sensor, updated in real time.
- **Time range**: the operator can switch between last 5 minutes, 1 hour, and 24 hours.
- **Threshold lines**: warning (yellow) and alert (red) limits are drawn on the graph so the operator sees how close the reading is.
- **Multi-sensor view**: the operator can compare up to 3 sensors on the same graph.

### Alerts
- **Warning**: reading passes the warning limit. Shown in yellow.
- **Alert**: reading passes the critical limit. Shown in red.
- **Offline**: sensor stopped sending data. Shown in gray.

Each alert shows:
- Sensor name and location
- Alert level
- Reading value and time

### Alert Behavior
- New alerts appear at the top of the recent alerts list.
- The affected region is highlighted in the 3D view (see Section 4).
- Clicking an alert selects the sensor and focuses the camera on it.
- An alert is marked as resolved automatically once readings return to normal.
- The operator can acknowledge an alert so it stops blinking.

## 7. Wireframes
### Main Dashboard

```
+------------------------------------------------------+
| StrataTwin | Status: Normal | Online | 12:30:05      |
+------------+----------------------------+------------+
| Sensors    |                            | Selected   |
| [Filter v] |                            | Sensor     |
| o S1 Green |      3D Bridge View        | ---------- |
| o S2 Green |                            | Name: S2   |
| o S3 Gray  |    (o)       (o)           | Type: Vib  |
|            |        (o)                 | Reading:   |
|            |                            |  0.4 mm/s  |
|            |                            | [mini      |
|            |                            |  graph]    |
+------------+----------------------------+------------+
| Vibration Graph (5m | 1h | 24h)  | Recent Alerts     |
| ~~~~~~~~~/\~~~~~~~~~~~~~~~~~~~~  | ! S4 Warning 12:10|
| ---- warning limit ----          | ! S2 Alert   11:55|
+------------------------------------------------------+
```

### Alert State

```
+----------------------------------------
