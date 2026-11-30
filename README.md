<div align="center">

# ❄️ AI-Based Smart Refrigeration System

**A low-cost retrofit kit that makes a commercial freezer smarter: it defrosts only when needed, saves energy, and warns weeks before a fault.**

![L&T Hackathon](https://img.shields.io/badge/L%26T%20Hackathon-Selected%20Problem%20Statement-f5a800?style=for-the-badge)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-3D%20Digital%20Twin-0b7fb8?style=for-the-badge)](https://divyanshi-ghume.github.io/freezer-stimulator/)
![Python](https://img.shields.io/badge/Python-Phase%201%20Simulation-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D%20Demo-000000?style=for-the-badge&logo=threedotjs&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-Planned%20Hardware-E7352C?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Phase%201%20Complete-16905a?style=for-the-badge)

### 👉 [Open the interactive 3D demo](https://divyanshi-ghume.github.io/freezer-stimulator/)

<!-- Add a screenshot or GIF of the demo here: upload it to this repo and use
![Demo](demo.png) -->

</div>

---

## 🏆 Hackathon Context

This project is our solution to a problem statement selected in the **L&T Hackathon**. It was developed by a team from Bajaj Institute of Technology, Wardha, and our idea and presentation were selected to move forward to the implementation stage.

## 🎯 The Problem

Commercial freezers still run on a **fixed thermostat and a fixed defrost timer**. This causes:

| Problem | Effect |
|---|---|
| Defrost runs on a timer, even when the coil is clean | Wasted heater energy and extra temperature swings |
| Frost builds up after door openings | Airflow is blocked, heat exchange drops, the freezer struggles to cool |
| Faults are silent | Bearing wear, fan failure or an open door is noticed only after the temperature is already high |
| No visibility | The operator sees only a monthly bill, never the reason |

## 💡 The Solution

Add **9 sensing channels**, an **ESP32** and a **Raspberry Pi** to the freezer, and let three small AI models decide:

> **Sense → Validate → Reason → Decide → Act**

It is a **retrofit**. The refrigeration circuit is not modified, and the original thermostat and defrost cut-out always stay in the circuit as a backup.

```mermaid
flowchart LR
    A[9 sensors] --> B[ESP32<br/>1 packet per second]
    B -->|MQTT| C[Raspberry Pi<br/>validate, features, confidence]
    C --> D1[AI-1<br/>Cooling demand]
    C --> D2[AI-2<br/>Defrost need]
    C --> D3[AI-3<br/>Fault and health]
    D1 --> E[Arbiter and<br/>confidence gate]
    D2 --> E
    D3 --> E
    E --> F[Relays and contactor]
    F --> G[Compressor, fan, heater]
    E --> H[Dashboard and alerts]
```

---

## 🔬 How the frost cycle is handled

1. A door opens and warm, moist air enters.
2. Moisture freezes on the cold evaporator coil as **frost**.
3. Frost blocks the fins and insulates the coil, so **airflow and heat exchange drop** and cooling gets worse.
4. Sensors notice it: **ΔT (air − coil)** rises from about 7 °C to about 13 °C, and the **pressure difference across the fins** rises from about 10 Pa to about 25 Pa.
5. **AI-2** turns these into a **Frost Index (0 to 100%)**.
6. When the index is 50% or more **and** it is a safe window (product cold, no recent door activity), a defrost starts.
7. **Defrost sequence:** compressor and fan OFF → heater ON until the coil reaches +8 °C → heater OFF and drain → compressor restarts → fan starts only when the coil is below −10 °C → AI verifies that ΔT, ΔP and product temperature are back to normal. If not, it raises a heater or drain fault alert.

## 📡 Sensors

| # | Sensor | Measures | Why it matters |
|---|---|---|---|
| 1 | DS18B20 ×2 | Cabinet air (top and bottom) | Uneven cooling, cross-checking |
| 2 | DS18B20 in a glycol bottle | Product temperature | Slow like real food, so door spikes do not cause false alarms |
| 3 | NTC thermistor | Evaporator coil temperature | Frost detection (with air temperature) |
| 4 | MPXV7002 | Pressure difference across fins | Blocked airflow and fan failure |
| 5 | Reed switch | Door open and close | Heat and moisture load |
| 6 | SHT31 | Ambient temperature and humidity | Frost rate and load |
| 7 | PZEM-004T + CT clamp | Power, current, kWh | Compressor state, duty cycle, energy |
| 8 | ADXL345 | Compressor vibration | Early bearing wear |
| 9 | Relay feedback | Contact state | Confirms every command was carried out |

## 🧠 The three AI models

| Model | Question | Method | Output |
|---|---|---|---|
| **AI-1** Cooling demand | How should the compressor run? | RC thermal model + gradient-boosted trees predict product temperature 30 min ahead | Cooling band, ON/OFF or speed |
| **AI-2** Defrost need | How much frost is there, and should I defrost now? | Random forest on ΔT, ΔP, run-time, door × humidity | Frost Index and defrost request |
| **AI-3** Fault and health | Is anything going wrong? | Isolation Forest + EWMA/CUSUM drift + classifier | Health score, fault type, time to act |

## 🛡️ Safety by design

- A **confidence score** is attached to every decision: above 0.8 the AI acts, 0.5 to 0.8 it only advises, below 0.5 the original thermostat and timer take over.
- The original **thermostat and defrost cut-out stay in series** with the AI relays, so the AI can only act inside their limits.
- A **30-second watchdog** hands control back if the gateway goes silent.
- An **independent hard alarm** triggers if the product stays above −15 °C for 10 minutes.
- Models run **on the edge** (Raspberry Pi), so the system works without internet.

---

## 📊 Phase 1 results (simulation)

A Python physics-based simulation of a 350 L freezer, compared against the conventional method over 32 days and 3 random seeds:

| Metric | Conventional | AI system |
|---|---|---|
| Energy | 6.10 kWh/day | **5.90 kWh/day** (3.2% saving) |
| Defrosts per day | 4 | **1.7** (58% fewer) |
| Fan failure detected in | 53 min | **1 min** |
| Compressor wear | no warning | **flagged 52 days before failure** |
| False alarms | n/a | **0 in 177 healthy days** |

> ⚠️ **These results come from simulation with assumed parameters, not from a real freezer.** Phase 2 validates them on a real commercial deep freezer.

## 💰 Cost

| Item | Cost |
|---|---|
| Production retrofit kit | about ₹6,100 |
| Full prototype with Raspberry Pi | about ₹12,100 |

Energy saving alone is modest. The larger value is fewer defrosts, less compressor wear, and early fault warning that can prevent a stock loss.

---

## 📁 Repository contents

| File | Description |
|---|---|
| `index.html` | **Interactive 3D digital twin** of the freezer: door, moisture, frost, airflow, defrost and recovery, plus live AI-1, AI-2 and AI-3 panels |
| `Freezer_simulation.py` | **Phase 1 simulation** behind the results above |
| `AI Smart Refrigeration – 3D Digital Twin.pdf` | Project document |

### Run the demo locally
Just open `index.html` in a browser (internet is needed to load the 3D library).

### Run the simulation
```bash
python Freezer_simulation.py
```

## 🗺️ Roadmap

- [x] **Phase 1:** system design, physics simulation, AI logic, 3D digital twin
- [ ] **Phase 2:** build the ESP32 sensor node and calibrate the sensors
- [ ] Log a 7-day baseline on a real freezer in conventional mode
- [ ] Train and tune the models on real data
- [ ] Add relays and the safety circuit, test in shadow mode
- [ ] A/B trial: 7 days conventional vs 7 days AI, same load and ambient
- [ ] Fault-injection tests (door ajar, fan off, sensor failure)

## ℹ️ About the demo

The 3D demo is a **digital twin built to explain the workflow**. Its parameters are assumed, and its AI logic is simplified to show the behaviour of the trained models (LightGBM, random forest, Isolation Forest) that Phase 2 will build on real data. The 3D demo was developed with AI assistance, and the system design and logic are the team's own project work.

## 👥 Team

**Bajaj Institute of Technology, Wardha**
Author: [Divyanshi Ghume](https://github.com/divyanshi-ghume)

---

<div align="center">
If you find this project interesting, feel free to ⭐ the repository.
</div>
