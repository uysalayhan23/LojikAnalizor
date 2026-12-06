# Logic Analyzer LA02 — User manual (EN)
## Setup
No standalone EXE yet. Windows Python 3.10+ with Tcl/Tk and pyserial is required. Extract repository ZIP. Run `python -m pip install pyserial` and `python host/gui.py` from the repository root. Use the adapter manufacturer's driver if necessary. Do not connect to industrial machinery before hardware acceptance.
## Operation
Simulation shows synthetic traces and is labeled Simulation. Choose TR or EN, Refresh COM ports, choose the correct port, Capture. Check power, port ownership and LA01 firmware on errors. Each channel supports visibility and name editing. Voltage selection is only an informational label; set the physical switch with power off.
## Measurements
Choose 1–16× zoom, pan with the horizontal slider, left-click A and right-click B. Select measurement channel. Frequency and period need two rising edges; duty is measured over complete cycles. Static inputs do not produce frequency. Sampling interval is nominal and optocoupler delay affects measurements.
## Recording
Save CSV exports the displayed block. Long recording writes JSONL with host timestamps; Stop requests termination after the current block. Open recording displays only the last block. Gaps are not measured, so this is not continuous acquisition. Windows runtime, AVR compilation and physical hardware acceptance remain pending.
