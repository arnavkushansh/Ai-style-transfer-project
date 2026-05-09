import { useState, useCallback, useEffect, useRef } from "react";
import { useDropzone } from "react-dropzone";
import axios from "axios";
import { motion, AnimatePresence } from "framer-motion";
import StyleGallery from "./components/StyleGallery";
import ResultPanel from "./components/ResultPanel";
import Header from "./components/Header";
import BlendMode from "./components/BlendMode";
import "./App.css";

const API = "http://localhost:8000";

export default function App() {
  const [contentFile, setContentFile]       = useState(null);
  const [contentPreview, setContentPreview] = useState(null);
  const [selectedStyle, setSelectedStyle]   = useState(null);
  const [styles, setStyles]                 = useState([]);
  const [categories, setCategories]         = useState([]);
  const [activeCategory, setActiveCategory] = useState("all");
  const [result, setResult]                 = useState(null);
  const [loading, setLoading]               = useState(false);
  const [alpha, setAlpha]                   = useState(0.8);
  const [error, setError]                   = useState(null);
  const [blendMode, setBlendMode]           = useState(false);
  const [inferenceTime, setInferenceTime]   = useState(null);
  const [tab, setTab]                       = useState("gallery"); // 'gallery' | 'blend'
  const resultRef = useRef(null);

  // Load styles on mount
  useEffect(() => {
    axios.get(`${API}/styles`).then(res => {
      setStyles(res.data.styles);
      setCategories(["all", ...res.data.categories]);
    }).catch(() => setError("Cannot connect to backend. Make sure it's running on port 8000."));
  }, []);

  // Image drop
  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;
    setContentFile(file);
    setContentPreview(URL.createObjectURL(file));
    setResult(null);
    setError(null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp"] },
    maxFiles: 1,
  });

  // Filtered styles by category
  const filteredStyles = activeCategory === "all"
    ? styles
    : styles.filter(s => s.category === activeCategory);

  // Run style transfer
  const runTransfer = async () => {
    if (!contentFile || !selectedStyle) return;
    setLoading(true);
    setError(null);
    setResult(null);

    const form = new FormData();
    form.append("content", contentFile);

    try {
      const res = await axios.post(
        `${API}/transfer?style_id=${selectedStyle.id}&alpha=${alpha}&max_size=512`,
        form,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      setResult(res.data);
      setInferenceTime(res.data.inference_seconds);
      // Scroll to result
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 100);
    } catch (e) {
      setError(e.response?.data?.detail || "Transfer failed. Check backend logs.");
    } finally {
      setLoading(false);
    }
  };

  const canTransfer = contentFile && selectedStyle && !loading;

  return (
    <div className="app">
      <Header />

      <main className="main-layout">
        {/* ── LEFT: Upload + Controls ── */}
        <div className="left-panel">

          {/* Upload */}
          <div className="card">
            <h2 className="section-title">📷 Upload Photo</h2>
            <div
              {...getRootProps()}
              className={`dropzone ${isDragActive ? "drag-active" : ""} ${contentPreview ? "has-image" : ""}`}
            >
              <input {...getInputProps()} />
              {contentPreview ? (
                <div className="preview-wrap">
                  <img src={contentPreview} alt="content" className="preview-img" />
                  <div className="preview-overlay">Click or drop to replace</div>
                </div>
              ) : (
                <div className="drop-prompt">
                  <div className="drop-icon">🖼️</div>
                  <p className="drop-text">
                    {isDragActive ? "Drop it!" : "Drop photo here or click to browse"}
                  </p>
                  <p className="drop-hint">JPG, PNG, WEBP · Max 10MB</p>
                </div>
              )}
            </div>
          </div>

          {/* Style Strength */}
          <div className="card">
            <h2 className="section-title">🎚️ Style Strength</h2>
            <div className="slider-row">
              <span className="slider-label">Original</span>
              <input
                type="range" min={0} max={1} step={0.05} value={alpha}
                onChange={e => setAlpha(parseFloat(e.target.value))}
                className="slider"
              />
              <span className="slider-label">Full Style</span>
            </div>
            <p className="slider-value">{Math.round(alpha * 100)}%</p>
          </div>

          {/* Tabs */}
          <div className="tab-row">
            <button className={`tab-btn ${tab === "gallery" ? "active" : ""}`} onClick={() => setTab("gallery")}>🎨 Gallery</button>
            <button className={`tab-btn ${tab === "blend" ? "active" : ""}`} onClick={() => setTab("blend")}>✨ Blend 2 Styles</button>
          </div>

          {/* Selected style badge */}
          {selectedStyle && (
            <motion.div className="selected-badge" initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}>
              <span>{selectedStyle.emoji} {selectedStyle.name}</span>
              <button onClick={() => setSelectedStyle(null)} className="badge-clear">✕</button>
            </motion.div>
          )}

          {/* Transfer button */}
          <motion.button
            onClick={runTransfer}
            disabled={!canTransfer}
            className={`transfer-btn ${canTransfer ? "active" : "disabled"}`}
            whileHover={canTransfer ? { scale: 1.02 } : {}}
            whileTap={canTransfer ? { scale: 0.98 } : {}}
          >
            {loading ? (
              <span className="btn-loading">
                <span className="spinner" />
                Generating… (CPU ~10s)
              </span>
            ) : (
              "✨ Apply Style"
            )}
          </motion.button>

          {error && (
            <div className="error-box">⚠️ {error}</div>
          )}
        </div>

        {/* ── RIGHT: Style Gallery + Result ── */}
        <div className="right-panel">
          {tab === "gallery" ? (
            <StyleGallery
              styles={filteredStyles}
              categories={categories}
              activeCategory={activeCategory}
              onCategoryChange={setActiveCategory}
              selectedStyle={selectedStyle}
              onStyleSelect={setSelectedStyle}
              apiBase={API}
            />
          ) : (
            <BlendMode
              contentFile={contentFile}
              styles={styles}
              apiBase={API}
              alpha={alpha}
              onResult={(r) => { setResult(r); setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 100); }}
            />
          )}
        </div>
      </main>

      {/* ── Result Panel ── */}
      <div ref={resultRef}>
        <AnimatePresence>
          {result && (
            <ResultPanel
              result={result}
              contentPreview={contentPreview}
              inferenceTime={inferenceTime}
              onClear={() => setResult(null)}
            />
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
