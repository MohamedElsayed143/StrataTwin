&#x20;StrataTwin - Vibration Monitoring Backend

==========================================



1\. Project Overview

\-------------------

This backend is part of the StrataTwin vibration monitoring system.

It receives vibration data through MQTT, validates the data, stores readings in PostgreSQL, and provides REST APIs using FastAPI.



2\. Technologies Used

\--------------------

\- Python

\- FastAPI

\- PostgreSQL

\- SQLAlchemy

\- MQTT (Mosquitto)

\- Paho MQTT

\- Uvicorn



3\. Project Structure

\--------------------

backend/

&#x20;   app/

&#x20;       core/

&#x20;           config.py

&#x20;       main.py

&#x20;       mqtt\_client.py

&#x20;       mqtt\_subscriber.py

&#x20;       schemas.py

&#x20;   models/

&#x20;       entities.py

&#x20;       vibration.py

&#x20;   database.py

&#x20;   requirements.txt

&#x20;   run.py

&#x20;   test\_publisher.py



4\. Requirements

\---------------

Install Python, PostgreSQL, and Mosquitto MQTT Broker.



5\. Installation

\---------------

Open PowerShell inside the backend folder and run:



python -m venv venv

.\\venv\\Scripts\\Activate.ps1

pip install -r requirements.txt



6\. Environment Configuration

\----------------------------

Create a file named .env inside the backend folder.



Add your own database connection string:



DATABASE\_URL=postgresql+psycopg2://USERNAME:PASSWORD@localhost:5432/vibration\_db



Replace USERNAME and PASSWORD with your PostgreSQL credentials.



Do not upload the .env file to GitHub.



7\. MQTT Configuration

\---------------------

Broker: 127.0.0.1

Port: 1883

Topic: vibration/telemetry



Example telemetry message:



{

&#x20; "sensor\_id": "Sensor\_Wokwi\_01",

&#x20; "vibration\_value": 9.2,

&#x20; "status": "normal",

&#x20; "source": "simulation",

&#x20; "session\_id": "sess\_test\_999",

&#x20; "sequence\_number": 3

}



8\. Data Validation

\------------------

The subscriber checks:

\- Required fields.

\- Sensor and session IDs.

\- Numeric vibration values.

\- Source values: simulation or physical.

\- Positive sequence numbers.

\- Duplicate messages using sensor\_id, session\_id, and sequence\_number.



Missing sequence numbers are detected and logged.



9\. Running the Backend

\----------------------

Run the API in one terminal:



python -m uvicorn app.main:app --reload



Run the MQTT subscriber in another terminal:



python run.py



10\. API Documentation

\---------------------

After starting FastAPI, open this address in your browser:



http://127.0.0.1:8000/docs



11\. REST API Endpoints

\----------------------

GET  /

POST /vibrations/

GET  /vibrations/latest

GET  /vibrations/

GET  /sessions/

POST /sessions/

GET  /api/sessions

GET  /api/telemetry/history

GET  /api/analysis/results

GET  /analysis-results/

GET  /api/alerts

GET  /alerts/

GET  /alerts/unacknowledged

POST /api/process-signal



12\. Database Entities

\--------------------

\- Devices

\- Sensors

\- Test Sessions

\- Vibration Batches

\- Vibration Readings

\- Analysis Results

\- Alerts



13\. Testing

\-----------

The backend has been tested with:

\- Wokwi MQTT simulation data.

\- Telemetry validation.

\- Duplicate MQTT message handling.

\- Missing sequence number detection.

\- MQTT broker reconnection.

\- REST API requests.

\- Simulation and physical source labels.



The physical source was tested using a sample payload. Actual physical ESP32 hardware telemetry has not yet been verified.



14\. Implementation Notes

\------------------------

\- The process-signal endpoint is currently a temporary mock endpoint.

\- Actual Pair 2 signal processing integration is pending.

\- Full physical hardware integration and complete batch storage and retrieval require further testing.

\- Analysis results and alerts endpoints are available, but actual analysis and alert generation integration is pending.

\- The MQTT subscriber uses Paho MQTT callbacks and its network loop.

