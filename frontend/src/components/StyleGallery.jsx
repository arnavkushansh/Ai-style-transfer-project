import { useState } from "react";
import { motion } from "framer-motion";

export default function StyleGallery({
  styles, categories, activeCategory,
  onCategoryChange, selectedStyle, onStyleSelect, apiBase
}) {
  const [imgErrors, setImgErrors] = useState({});

  return (
    <div className="gallery-card">
      {/* Category filter bar */}
      <div className="category-bar">
        {categories.map(cat => (
          <button
            key={cat}
            className={`cat-btn ${activeCategory === cat ? "active" : ""}`}
            onClick={() => onCategoryChange(cat)}
          >
            {cat === "all" ? "🌟 All" : cat}
          </button>
        ))}
      </div>

      <p style={{ padding: "0.5rem 1rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
        {styles.length} styles · click to select
      </p>

      {/* Styles grid */}
      <div className="styles-grid">
        {styles.map((style, i) => (
          <motion.div
            key={style.id}
            className={`style-card ${selectedStyle?.id === style.id ? "selected" : ""}`}
            onClick={() => onStyleSelect(style)}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: i * 0.02 }}
            title={style.description}
          >
            {!imgErrors[style.id] ? (
              <img
                src={`${apiBase}/style-thumb/${style.id}`}
                alt={style.name}
                className="style-thumb"
                onError={() => setImgErrors(prev => ({ ...prev, [style.id]: true }))}
              />
            ) : (
              <div
                className="style-thumb-placeholder"
                style={{ background: style.color + "33" }}
              >
                {style.emoji}
              </div>
            )}
            <div className="style-name">{style.name}</div>
            <div className="style-cat-tag">{style.category}</div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
