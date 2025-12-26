# 🏭 AI-Powered Digital Twin for Factory Optimization
A digital twin system that simulates factory layouts and uses AI insights to improve production performance.

## ❓ Problem Statement
Manufacturing factories often face low throughput, high WIP, and long cycle time due to inefficient layout and resource planning.  
Testing layout changes directly on the real shop floor is costly and risky.  
This project builds a digital twin to evaluate different layouts virtually and recommend better decisions using data-driven KPIs.

## 🧠 Methodology
1. **Input Setup**: Define factory parameters such as layout type, machine count, buffer size, and speed factor.
2. **Digital Twin Simulation**: Simulate multiple layout configurations (Cellular, Circular, Linear, Parallel, U-Shaped) and capture KPIs.
3. **KPI Computation**: Calculate key metrics like throughput, cycle time, WIP, utilization, and idle time.
4. **What-If Analysis**: Run scenario-based experiments by changing inputs and comparing results across layouts.
5. **Dashboard & Visualization**: Display KPI outputs and graphs for quick comparison and decision support (graphs saved automatically).

## ✅ Results and Impact
- Provides KPI-based comparison of different factory layouts in a risk-free virtual environment.
- Helps identify layouts and parameter settings that improve **throughput**, reduce **cycle time**, and control **WIP**.
- Enables faster, data-driven decision-making for factory planning and continuous improvement.

## 🛠️ Tech Stack
- **Frontend**: React.js
- **Backend / Logic**: JavaScript (React state + computation) / API integration (if used)
- **Visualization**: Charts/Graphs (saved in project folders)
- **Tools**: Git, GitHub, VS Code
- **Optional (if connected)**: Python/ML models for forecasting or optimization modules
