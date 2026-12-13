# StrataTwin

## Hardware & Embedded Systems

The current Hardware firmware, its operating guidance, phase evidence, and
integration blockers are documented here:

- [Hardware remediation report](Docs/Hardware-&-Embedded-Systems-phase-1/HARDWARE_REMEDIATION_REPORT.md)
- [Telemetry contract](Docs/Hardware-&-Embedded-Systems-phase-1/TELEMETRY_CONTRACT.md)
- [Hardware configuration](Docs/Hardware-&-Embedded-Systems-phase-1/HARDWARE_CONFIGURATION.md)
- [Virtual signal model](Docs/Hardware-&-Embedded-Systems-phase-1/VIRTUAL_SIGNAL_MODEL.md)
- [Physical ADXL345 guide](Docs/Hardware-&-Embedded-Systems-phase-1/PHYSICAL_ADXL345_GUIDE.md)
- [MQTT reliability and evidence](Docs/Hardware-&-Embedded-Systems-phase-1/MQTT_RELIABILITY.md)
- [Phase A–F results](file.md)

The Python checks under `Data/` validate the deterministic model and payload
shape. They do not prove firmware compilation, physical acquisition, Wokwi
execution, MQTT broker receipt, or Backend/Signal Processing integration.