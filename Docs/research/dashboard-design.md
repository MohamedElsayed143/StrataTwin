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
## 6. Graphs & Alerts
## 7. Wireframes