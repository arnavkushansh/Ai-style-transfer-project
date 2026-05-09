import { motion } from "framer-motion";

export default function ResultPanel({ result, contentPreview, inferenceTime, onClear }) {
  const handleDownload = () => {
    const a = document.createElement("a");
    a.href = result.result_base64;
    a.download = `styled_${result.style?.replace(/\s/g, "_")}_${result.job_id}.png`;
    a.click();
  };

  return (
    <motion.div
      className="result-section"
      initial={{ opacity: 0, y: 30 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 30 }}
    >
      <div className="result-card">
        <div className="result-header">
          <div>
            <div className="result-title">✅ Style Applied: {result.style}</div>
            <div className="result-meta">
              {inferenceTime}s · strength {Math.round(result.alpha * 100)}%
              · {result.dimensions?.width}×{result.dimensions?.height}px
            </div>
          </div>
          <button className="btn-secondary" onClick={onClear}>✕ Clear</button>
        </div>

        <div className="result-images">
          <div className="result-col">
            <div className="result-col-label">📷 Original</div>
            <img src={contentPreview} alt="original" />
          </div>
          <div className="result-col">
            <div className="result-col-label">🎨 Styled</div>
            <img src={result.result_base64} alt="styled result" />
          </div>
        </div>

        <div className="result-actions">
          <button className="btn-primary" onClick={handleDownload}>
            ⬇️ Download PNG
          </button>
          <button className="btn-secondary" onClick={onClear}>
            🔄 Try Another Style
          </button>
        </div>
      </div>
    </motion.div>
  );
}
