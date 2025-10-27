import { useState } from "react";
import { api } from "../api";

// Minimal flows:
// - Create negotiation for listing_id with 1~5 question(s)
// - Get negotiation detail (participant-only)
// - Seller submits answers (idx 1..5)
// - Buyer decides accept/reject

export default function NegotiationPanel() {
  const [listingId, setListingId] = useState(1);
  const [question, setQuestion] = useState("Is it still available?");
  const [negoId, setNegoId] = useState("");
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState("");

  // Seller answer inputs
  const [answerIdx, setAnswerIdx] = useState(1);
  const [answerBody, setAnswerBody] = useState("Yes, it is.");
  const [mediaUrls, setMediaUrls] = useState("");

  // Buyer decision inputs
  const [decision, setDecision] = useState("accept");
  const [reason, setReason] = useState("");

  const create = async () => {
    setError("");
    try {
      const payload = {
        listing_id: Number(listingId),
        questions: [{ body_text: question }],
      };
      const r = await api.createNegotiation(payload);
      alert("Negotiation created.");
      setNegoId(r.negotiation_id);
    } catch (e) {
      setError(e.message);
    }
  };

  const getDetail = async () => {
    setError("");
    try {
      const id = Number(negoId);
      const d = await api.getNegotiation(id);
      setDetail(d);
    } catch (e) {
      setError(e.message);
    }
  };

  const submitAnswers = async () => {
    setError("");
    try {
      const id = Number(negoId);
      const urls = mediaUrls
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const payload = [{ idx: Number(answerIdx), body_text: answerBody || null, media_urls: urls.length ? urls : null }];
      const r = await api.submitAnswers(id, payload);
      alert(`Submitted. status=${r.status}`);
      await getDetail();
    } catch (e) {
      setError(e.message);
    }
  };

  const doDecision = async () => {
    setError("");
    try {
      const id = Number(negoId);
      const r = await api.buyerDecision(id, decision, reason || undefined);
      alert(`Decision OK. status=${r.status}`);
      await getDetail();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div style={{ border: "1px solid #ddd", padding: 12, borderRadius: 8 }}>
      <h3>Negotiations</h3>

      <div style={{ display: "grid", gap: 8, gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))" }}>
        <div>
          <h4>Create negotiation</h4>
          <label>Listing ID
            <input type="number" value={listingId} onChange={(e) => setListingId(+e.target.value || 1)} />
          </label>
          <label>Question
            <input value={question} onChange={(e) => setQuestion(e.target.value)} />
          </label>
          <button onClick={create}>Create</button>
        </div>

        <div>
          <h4>Fetch detail</h4>
          <label>Negotiation ID
            <input value={negoId} onChange={(e) => setNegoId(e.target.value)} />
          </label>
          <button onClick={getDetail}>Get</button>
        </div>

        <div>
          <h4>Seller submit answers</h4>
          <label>idx (1..5)
            <input type="number" value={answerIdx} onChange={(e) => setAnswerIdx(+e.target.value || 1)} />
          </label>
          <label>Answer body
            <input value={answerBody} onChange={(e) => setAnswerBody(e.target.value)} />
          </label>
          <label>Media URLs (comma-separated)
            <input value={mediaUrls} onChange={(e) => setMediaUrls(e.target.value)} />
          </label>
          <button onClick={submitAnswers}>Submit</button>
        </div>

        <div>
          <h4>Buyer decision</h4>
          <label>Decision
            <select value={decision} onChange={(e) => setDecision(e.target.value)}>
              <option value="accept">accept</option>
              <option value="reject">reject</option>
            </select>
          </label>
          <label>Reason (optional when reject)
            <input value={reason} onChange={(e) => setReason(e.target.value)} />
          </label>
          <button onClick={doDecision}>Decide</button>
        </div>
      </div>

      {error && <div style={{ color: "crimson", marginTop: 8 }}>Error: {error}</div>}

      {detail && (
        <pre style={{ background: "#fafafa", padding: 12, borderRadius: 6, marginTop: 12, overflow: "auto" }}>
{JSON.stringify(detail, null, 2)}
        </pre>
      )}
    </div>
  );
}
