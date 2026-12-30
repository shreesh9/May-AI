import React from "react";

interface HudReticleProps {
  energy: number;
  speaking: boolean;
}

export const HudReticle: React.FC<HudReticleProps> = ({ energy, speaking }) => {
  const pulseScale = 1 + energy * (speaking ? 0.08 : 0.03);
  const ticks = Array.from({ length: 48 }, (_, i) => i * 7.5);

  return (
    <div className="reticle-layer">
      <svg
        viewBox="0 0 500 500"
        className="reticle-svg"
        style={{ transform: `scale(${pulseScale.toFixed(3)})`, transition: "transform 80ms ease-out" }}
      >
        <defs>
          <radialGradient id="crimsonCore" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#ff1e42" stopOpacity="0.30" />
            <stop offset="60%" stopColor="#8f0b22" stopOpacity="0.10" />
            <stop offset="100%" stopColor="#050507" stopOpacity="0" />
          </radialGradient>
        </defs>

        <circle cx="250" cy="250" r="220" fill="url(#crimsonCore)" />

        {/* Crosshair axes */}
        <line x1="18" y1="250" x2="88" y2="250" stroke="#ff1e42" strokeOpacity="0.55" strokeWidth="1.2" />
        <line x1="412" y1="250" x2="482" y2="250" stroke="#ff1e42" strokeOpacity="0.55" strokeWidth="1.2" />
        <line x1="250" y1="18" x2="250" y2="82" stroke="#ff1e42" strokeOpacity="0.55" strokeWidth="1.2" />
        <line x1="250" y1="418" x2="250" y2="482" stroke="#ff1e42" strokeOpacity="0.55" strokeWidth="1.2" />

        {/* Outer dashed & segmented arcs */}
        <g className="spin-slow">
          <circle
            cx="250"
            cy="250"
            r="212"
            fill="none"
            stroke="#ff1e42"
            strokeOpacity="0.32"
            strokeWidth="1.5"
            strokeDasharray="44 18 12 18"
          />
          <path
            d="M 80 128 A 208 208 0 0 1 190 52"
            fill="none"
            stroke="#ff2b4e"
            strokeWidth="4"
            strokeLinecap="round"
          />
          <path
            d="M 310 448 A 208 208 0 0 1 420 372"
            fill="none"
            stroke="#ff2b4e"
            strokeWidth="4"
            strokeLinecap="round"
          />
        </g>

        {/* Middle tick ring */}
        <g className="spin-reverse">
          <circle
            cx="250"
            cy="250"
            r="178"
            fill="none"
            stroke="#ff1e42"
            strokeOpacity="0.5"
            strokeWidth="1.2"
          />
          {ticks.map((deg) => (
            <line
              key={deg}
              x1="250"
              y1={deg % 30 === 0 ? "62" : "68"}
              x2="250"
              y2="75"
              stroke="#ff3052"
              strokeOpacity={deg % 30 === 0 ? "0.95" : "0.45"}
              strokeWidth={deg % 30 === 0 ? "2" : "1"}
              transform={`rotate(${deg} 250 250)`}
            />
          ))}
        </g>

        {/* Inner active ring */}
        <g className="spin-fast">
          <circle
            cx="250"
            cy="250"
            r="142"
            fill="none"
            stroke="#ff1e42"
            strokeOpacity={speaking ? "0.95" : "0.55"}
            strokeWidth={speaking ? "2.4" : "1.4"}
            strokeDasharray="90 28 24 22"
          />
        </g>
      </svg>
    </div>
  );
};
