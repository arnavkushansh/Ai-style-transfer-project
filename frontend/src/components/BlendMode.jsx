import { useState } from "react";
import axios from "axios";

export default function BlendMode({ contentFile, styles, apiBase, alpha, onResult }) {
  const [styleA, setStyleA] = useState("");
  const [styleB, setStyleB] = useState("");
  const [blend, setBlend]   = useState(0.5);
  const [loading, setLoading] = useState(false);
  const [error, setError]   = useState(null);

  const canBlend = contentFile && styleA && styleB && styleA !== styleB && !loading;

  const runBlend = async () => {
    if (!canBlend) return;
    setLoading(true);
    setError(null);
    const form = new FormData();
    form.append("content", contentFile);
    try {
      const res = await axios.post(
        `${apiBase}/transfer/blend?style_id_a=${styleA}&style_id_b=${styleB}&blend=${blend}&alpha=${alpha}`,
        form, { headers: { "Content-Type": "multipart/form-data" } }
      );
      onResult(res.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Blend failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="gallery-card" style={{ padding: "1.5rem" }}>
      <div className="blend-title">✨ Style Blending</div>
      <div className="blend-desc">
        Mix two styles together! Use the slider to control the blend ratio.
        This is a unique feature that's great for your final year demo.
      </div>

      <div className="blend-selectors">
        <div>
          <label style={{ fontSize: "0.8rem", color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
            Style A
          </label>
          <select value={styleA} onChange={e => setStyleA(e.target.value)}>
            <option value="">Choose style A...</option>
            {styles.map(s => <option key={s.id} value={s.id}>{s.emoji} {s.name}</option>)}
          </select>
        </div>
        <div>
          <label style={{ fontSize: "0.8rem", color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>
            Style B
          </label>
          <select value={styleB} onChange={e => setStyleB(e.target.value)}>
            <option value="">Choose style B...</option>
            {styles.map(s => <option key={s.id} value={s.id}>{s.emoji} {s.name}</option>)}
          </select>
        </div>
      </div>

      <label style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
        Blend Ratio — A ←→ B
      </label>
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", margin: "0.5rem 0 1rem" }}>
        <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>100% A</span>
        <input type="range" min={0} max={1} step={0.05} value={blend}
          onChange={e => setBlend(parseFloat(e.target.value))} className="slider" style={{ flex: 1 }} />
        <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>100% B</span>
      </div>
      <p style={{ textAlign: "center", fontSize: "0.9rem", marginBottom: "1rem", color: "var(--accent2)" }}>
        {Math.round((1 - blend) * 100)}% A + {Math.round(blend * 100)}% B
      </p>

      {!contentFile && (
        <p style={{ fontSize: "0.8rem", color: "var(--red)", marginBottom: "0.75rem" }}>
          ⚠️ Upload a photo first (left panel)
        </p>
      )}

      <button className="blend-btn" onClick={runBlend} disabled={!canBlend}>
        {loading ? "Blending… (~15s on CPU)" : "🎭 Blend Styles"}
      </button>

      {error && <p style={{ color: "var(--red)", fontSize: "0.85rem", marginTop: "0.75rem" }}>⚠️ {error}</p>}
    </div>
  );
}
