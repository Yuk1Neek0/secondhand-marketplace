import { useState } from "react";
import { api, setToken, getToken } from "../api";

// Simple login panel for local testing:
// - Send OTP via /auth/otp/request with { phone }
// - Verify OTP via /auth/otp/verify with { phone, code }
// - Or paste a JWT manually

export default function LoginPanel() {
  // Use any phone format the backend can normalize (you normalize server-side)
  const [phone, setPhone] = useState("+15550000001");
  const [code, setCode] = useState(""); // OTP code user receives
  const [jwtInput, setJwtInput] = useState("");
  const [info, setInfo] = useState("");

  const current = getToken();

  const sendOtp = async () => {
    setInfo("Sending OTP...");
    try {
      await api.sendOtp(phone); // backend expects { phone }
      setInfo("OTP sent. Check your phone (dev: see backend logs).");
    } catch (e) {
      setInfo(`Error: ${e.message}`);
    }
  };

  const verify = async () => {
    setInfo("Verifying...");
    try {
      // backend expects { phone, code }
      const data = await api.verifyOtp(phone, code);
      // Expect { access_token: "..." }
      const token = data.access_token || data.token || data.jwt || "";
      setToken(token);
      setInfo("Login success. Token saved.");
    } catch (e) {
      setInfo(`Error: ${e.message}`);
    }
  };

  const paste = () => {
    setToken(jwtInput);
    setInfo("JWT saved to localStorage.");
  };

  const clear = () => {
    setToken("");
    setInfo("JWT cleared.");
  };

  return (
    <div
      style={{
        border: "1px solid #ddd",
        padding: 12,
        borderRadius: 8,
        marginBottom: 16,
      }}
    >
      <h3>Login</h3>
      <p style={{ fontSize: 12, opacity: 0.7 }}>API Base: {api.base}</p>

      <div style={{ display: "grid", gap: 8 }}>
        <label>
          Phone:
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            style={{ width: "100%" }}
            placeholder="+1 555 000 0001"
          />
        </label>
        <button onClick={sendOtp}>Send OTP</button>

        <label>
          OTP Code:
          <input
            value={code}
            onChange={(e) => setCode(e.target.value)}
            style={{ width: "100%" }}
            placeholder="6-digit code"
          />
        </label>
        <button onClick={verify}>Verify OTP → Save JWT</button>

        <div
          style={{
            borderTop: "1px dashed #ccc",
            marginTop: 8,
            paddingTop: 8,
          }}
        >
          <label>
            Or paste JWT directly:
            <textarea
              rows={3}
              value={jwtInput}
              onChange={(e) => setJwtInput(e.target.value)}
              style={{ width: "100%" }}
            />
          </label>
          <div style={{ display: "flex", gap: 8 }}>
            <button onClick={paste}>Save JWT</button>
            <button onClick={clear}>Clear JWT</button>
          </div>
          <div style={{ fontSize: 12, opacity: 0.7, marginTop: 4 }}>
            Current JWT: {current ? `${current.slice(0, 16)}...` : "(none)"}
          </div>
        </div>

        <div
          style={{ color: info.startsWith("Error") ? "crimson" : "#333" }}
        >
          {info}
        </div>
      </div>
    </div>
  );
}
