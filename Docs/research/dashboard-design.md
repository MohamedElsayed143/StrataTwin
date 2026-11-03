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
## 3. Sensors Display
## 4. Abnormal Regions
## 5. Dashboard Layout
## 6. Graphs & Alerts
## 7. Wireframes