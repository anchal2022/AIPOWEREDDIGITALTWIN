// ✅ UPDATED: App.js (NO change needed) 
// because Dispatch Trace is inside Aladvisor screen only.
// Paste this same file if you want, but nothing new is required.

import React, { useState } from "react";
import "./App.css";

import FactoryOverview from "./screens/FactoryOverview";
import LayoutComparison from "./screens/LayoutComparison";
import Aladvisor from "./screens/Aladvisor";
import QualityMaintenance from "./screens/QualityMaintenance";
import DigitalTwinLogo from "./assets/DigitalTwinLogo";

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || "http://127.0.0.1:8000";

function App() {
  const [activeScreen, setActiveScreen] = useState("overview");

  const renderScreen = () => {
    switch (activeScreen) {
      case "overview":
        return <FactoryOverview apiBaseUrl={API_BASE_URL} />;
      case "layouts":
        return <LayoutComparison apiBaseUrl={API_BASE_URL} />;
      case "advisor":
        return <Aladvisor apiBaseUrl={API_BASE_URL} />;
      case "quality":
        return <QualityMaintenance apiBaseUrl={API_BASE_URL} />;
      default:
        return <FactoryOverview apiBaseUrl={API_BASE_URL} />;
    }
  };

  return (
    <div className="app-root">
      <header className="app-header">
        <div className="logo-wrap">
          <DigitalTwinLogo />
          <div className="title-block">
            <h1>AI-Powered Digital Twin</h1>
            <p className="subtitle">
              Bearing Manufacturing · Layout · Quality · Maintenance · Forecast
            </p>
          </div>
        </div>

        <nav className="nav-tabs">
          <button
            className={activeScreen === "overview" ? "nav-btn active" : "nav-btn"}
            onClick={() => setActiveScreen("overview")}
          >
            Factory Overview
          </button>
          <button
            className={activeScreen === "layouts" ? "nav-btn active" : "nav-btn"}
            onClick={() => setActiveScreen("layouts")}
          >
            Layout Comparison
          </button>
          <button
            className={activeScreen === "advisor" ? "nav-btn active" : "nav-btn"}
            onClick={() => setActiveScreen("advisor")}
          >
            AI What-If Advisor
          </button>
          <button
            className={activeScreen === "quality" ? "nav-btn active" : "nav-btn"}
            onClick={() => setActiveScreen("quality")}
          >
            Quality & Maintenance
          </button>
        </nav>
      </header>

      <main className="app-main">{renderScreen()}</main>
    </div>
  );
}

export default App;
