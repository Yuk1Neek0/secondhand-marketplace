import { useEffect, useState } from "react";
import LoginPanel from "../components/LoginPanel";
import ListingsPanel from "../components/ListingsPanel";
import NegotiationPanel from "../components/NegotiationPanel";
import { api } from "../api";

export default function TestPage() {
  const [tab, setTab] = useState("listings");
  const [healthy, setHealthy] = useState("checking...");

  useEffect(() => {
    api.health().then(
      () => setHealthy("ok"),
      (e) => setHealthy(`fail: ${e.message}`)
    );
  }, []);

  return (
    <div style={{ maxWidth: 960, margin: "24px auto", padding: "0 16px", fontFamily: "system-ui, sans-serif" }}>
      <h2>Secondhand API Tester</h2>
      <div style={{ fontSize: 12, opacity: 0.7 }}>Backend health: {healthy}</div>

      <LoginPanel />

      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        <button onClick={() => setTab("listings")} disabled={tab === "listings"}>
          Listings
        </button>
        <button onClick={() => setTab("negotiations")} disabled={tab === "negotiations"}>
          Negotiations
        </button>
      </div>

      {tab === "listings" ? <ListingsPanel /> : <NegotiationPanel />}
    </div>
  );
}
