### Hardware Research Findings & Documentation

I have completed the research for the hardware components required for the **StrataTwin** physical prototype. Below is the detailed breakdown fulfilling all tasks and acceptance criteria.

#### 1. ESP32 Boards Comparison
We need a board that handles sensor data acquisition and MQTT streaming efficiently.

| Board Model | Core / Speed | Connectivity | GPIOs | Pros | Cons |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ESP32-WROOM-32** | Dual-core 240MHz | Wi-Fi + BLE | ~25 | Standard, highly supported, cheap | No native AI acceleration |
| **ESP32-S3** | Dual-core 240MHz | Wi-Fi + BLE 5.0 | ~36 | Vector instructions (Good for Edge AI) | More expensive |
| **ESP8266 (NodeMCU)**| Single-core 80MHz| Wi-Fi only | ~11 | Very cheap | Too slow for high-freq vibration data |

#### 2. Accelerometer Options
For Structural Health Monitoring (SHM), we need sensors capable of detecting subtle vibrations.

- **MPU6050 (6-DOF):** Very common, combines accelerometer and gyroscope.
- **ADXL345 (3-Axis):** Dedicated accelerometer, highly favored for vibration analysis due to its flexible digital filters.
- **SW-420:** Simple vibration sensor (Digital output: Yes/No) - *Discarded as it doesn't provide analog structural frequencies.*

#### 3. Sensor Accuracy, Sampling Rate, and Bandwidth
| Specification | MPU6050 | ADXL345 |
| :--- | :--- | :--- |
| **Resolution / Accuracy**| 16-bit ADC | 13-bit ADC (at $\pm 16g$) |
| **Max Sampling Rate** | 1000 Hz | 3200 Hz |
| **Bandwidth** | 260 Hz | 1600 Hz |
| **Interface** | I2C | I2C & SPI |
| **Verdict** | Good for general tilt/rotation. | **Better for pure vibration/frequency.** |

#### 4. Sensor Placement Strategy
For a scaled bridge prototype, optimal sensor placement is crucial to capture accurate mode shapes and anomalies:
1. **Mid-Span (Center):** To capture maximum deflection and primary natural frequency ($f_1$).
2. **Quarter-Spans ($L/4$ & $3L/4$):** To detect asymmetrical damage or secondary mode shapes ($f_2$).
3. **Near Supports/Joints:** To monitor for bolt loosening or bearing displacement.

#### 5. Component Prices in Egypt (Estimated Market Prices)
*Based on current local electronics stores.*

- **ESP32-WROOM-32 Dev Board:** ~ 350 - 450 EGP [link](https://www.amazon.eg/-/en/HiLetgo-ESP-WROOM-32-Development-Microcontroller-Integrated/dp/B0718T232Z/ref=sr_1_5?crid=1YG18RLK3MYQ2&dib=eyJ2IjoiMSJ9.jmgFkFaoFfAkgCNNkgTglMQqVk1KdC2TusUaRBnYuMvPzSvxXxR44Wl3AX4CgdZLtibjSxG0vYNd733NCV-6KppBGi88DqaPfJ_nyygXXFqqJFfk82rWv5Lb-pdLIb8HJi9uCXTXNGg06PuBF9GCCnNB7ceM77IxkOpf7fiFcrI_lBU-Ajz7upiVjcHEvgSmDg36V2GHLaVOjZtHY-IJJRqUPIlmPFpqhVebTgmjAepRc2vMrNbi-4fiMKQHWgq_5wNv5cyz_h4MNg7niWxJSVbcKjYWRnUCp0T-RunaLks.tlkVX2quHpZImbyT4BObwhqz2RfRr_VHwhGwwY8msY4&dib_tag=se&keywords=esp32&qid=1793479786&sprefix=esp32%2Caps%2C229&sr=8-5) <br> <img src="https://microohm-eg.com/wp-content/uploads/2024/02/ESP-WROOM-32-WIFI-Bluetooth-Networking-Smart-Component-Development-Board-3.webp" width="150">    
   * *Role:* Main edge node for sensor data acquisition and MQTT Wi-Fi streaming.
- **ADXL345 Module:** ~ 400 - 500 EGP [link](https://www.amazon.eg/-/en/Arduino-ADXL345-Digital-Acceleration-Transmission/dp/B091JC974Q/ref=sr_1_1?crid=2K42HJYLXOPS5&dib=eyJ2IjoiMSJ9.dYJytjgGHtXbkWXyxbniG1I5vuXthwf2a6KqZJI9ZvsrJcLYJ1g0wvIVHOXnh3zDbm5jOOHXCrd3T0N60d0l72DrZHmghbGX2WGap3P6ZqiJN9eefIOt9R8M20lblKr3.JJOFonUFn6P9_obe6TeCcHXUaVdfxWMcY1-ZT_yz2Xc&dib_tag=se&keywords=ADXL345&qid=1793479777&sprefix=adxl345%2Caps%2C199&sr=8-1) <br> <img src="https://m.media-amazon.com/images/I/71YGnIBrVXL._AC_SX679_.jpg" width="150">
   * *Role:* Placed at the **mid-span** of the bridge. Handles high-frequency vibration sampling (up to 3200Hz) required for Fast Fourier Transform (FFT) and Natural Frequency extraction.
- **MPU6050 Module:** ~ 120 - 200 EGP [link](https://www.amazon.eg/-/en/Neuftech-MPU-6050-Gyroscope-Accelerometer-Raspberry/dp/B00PIMRJX6/ref=sr_1_3?crid=2H5CU1EGZUJ32&dib=eyJ2IjoiMSJ9.g25lbbkbqXkhr-JU3jltbawjHJ4La6MU04mA05PRNYAyKpQ-jGgjwgjNrdptytnlbTEy-uwA6TLekRtKPIpMJpRIPo7IcKG1dasQ_lQ8FO737xsBdofuMPGtI6cOJbvQXIYkbA0tEEYNHvzjdEiG1suRpDTB4jkXkMGym0S8wM-Za8h35Upu8LWL4OEHYPkcgQRkrdUjw-j6EHkWq9zGdIyikQz168TInYI5rpo8WZw.f-IPXL-GVB5OwYu7z8dBIsJA-lpTqaKrUrO4IUKXV_U&dib_tag=se&keywords=MPU6050&qid=1793480308&sprefix=mpu6050%2Caps%2C221&sr=8-3) <br> <img src="https://m.media-amazon.com/images/I/71f0b1cAs8L._AC_SX679_.jpg" width="150">
   * *Role:* Placed at a **bridge support/joint**. Acts as a secondary sensor to monitor localized structural tilt, rotation, and 
- **Breadboard & Jumper Wires:** ~ 100 EGP [link](https://www.amazon.eg/-/en/Jumper-Dupont-Cable-2-54mm-Pieces/dp/B091BSMJFB/ref=sr_1_5?crid=2DBO2JTS4THVM&dib=eyJ2IjoiMSJ9.FFdRtABQ3Bv7KwTKN6AxPTahvtRdIZpWg7uCSxk6y_okA6BtIN4hnUHeI_k_xqgW22hIkbiI8vUDvAYGao7m2h1rAlosYC4ecnLDkkzTqAZ33WRJWGOE9k7dZRv6nop99AuxjLKuvE_7PeLfgXiBdrOrEvSbQSmDcfhxUDz3p1kkAxw1UlbOdAlCyrfRAiibSSl8rrRNX1nePj-OYrXBgXm8-CfvwrFCFYxtmFg1j4A2HbMUtL8mXKMytVGuQp7P8Jxj0odgUWV74yIzPayWct7UeI2KfO6yFurnaxe0u2M.CDSgJm-w4tJlPQKYUAoGv7RF72FOSpeMYF9-uq4H9ns&dib_tag=se&keywords=Jumper+Wires&qid=1793480830&sprefix=jumper+wires%2Caps%2C179&sr=8-5) <br> <img src="https://m.media-amazon.com/images/I/61qxpP6M+-L._SX522_.jpg" width="150">
- **Total Prototype Cost (1 Node: ESP32 + ADXL345 + MPU6050 + Wires):** **~ 1000 - 1600 EGP**

#### 6. Final Recommendation
✅ **Hardware Setup Recommendation:** 
I recommend proceeding with the **ESP32-WROOM-32** paired with the **ADXL345** via **SPI interface**. 
- **Why?** The ADXL345 offers a higher sampling rate (up to 3200 Hz) which is critical for vibration frequency analysis (FFT), and the ESP32-WROOM provides the perfect balance of cost and performance to stream this data over MQTT.

---
### Hardware Components Breakdown & Roles

To ensure clarity on how the physical prototype captures and transmits structural data to the Digital Twin, here is a detailed breakdown of each component's role in the **StrataTwin** architecture:

#### 1. ESP32-WROOM-32 (The Brain & Edge Communicator)
* **Role:** The core microcontroller (Edge Node) attached to the bridge model.
* **How it works:** It continuously fetches raw data from the sensors and packages it into JSON payloads. Using its built-in Wi-Fi, it streams this telemetry data via the **MQTT protocol** to the backend server.
* **Why we chose it:** It features a **Dual-Core architecture**. Core 0 can be dedicated to maintaining the Wi-Fi/MQTT connection, while Core 1 handles uninterrupted, high-speed sensor sampling. This prevents data loss or latency bottlenecks.

#### 2. ADXL345 (The Primary Vibration Sensor)
* **Role:** The "Pulse Monitor" of the bridge.
* **How it works:** It uses MEMS technology to measure micro-accelerations in 3 axes (X, Y, Z). When a dynamic load hits the bridge, the internal proof-mass shifts, altering capacitance and outputting digital acceleration values. 
* **Why we chose it:** It supports a high sampling rate (up to **3200 Hz**) via the SPI bus. This high frequency is critical because the backend AI relies on **FFT (Fast Fourier Transform)** to convert these time-domain vibrations into the bridge's **Natural Frequency**. Shifts in this natural frequency trigger the anomaly alerts in our 3D Digital Twin.

#### 3. MPU6050 (The Secondary Joint/Tilt Sensor)
* **Role:** Structural displacement and joint integrity monitor.
* **How it works:** In addition to an accelerometer, it includes a **Gyroscope** that measures rotational angles and tilt (Pitch, Roll, Yaw).
* **Why we chose it:** Placed strategically at bridge supports or connection joints, it detects minute angular changes. If a bolt loosens or a foundation settles, the MPU6050 registers the tilt angle, allowing the system to identify localized displacement.

#### 4. Breadboard & Jumper Wires (The Prototyping Infrastructure)
* **Role:** Circuit testing and structural placement flexibility.
* **How it works:** Allows solderless connection between the ESP32 and the sensors. 
* **Why we use it for the prototype:** It gives the team the flexibility to easily move the sensors across different segments of the scaled bridge model (e.g., Mid-span vs. Quarter-span) to find the optimal data collection points before committing to a soldered PCB.

---
*This setup ensures a seamless pipeline: 
Vibration (ADXL345) ➔ Edge Processing (ESP32) ➔ Wireless Streaming (MQTT) ➔ Frequency Analysis (AI) ➔ 3D Dashboard.*
