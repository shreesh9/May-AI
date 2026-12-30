import React from "react";

interface HudReticleProps {
  energy: number;
  speaking: boolean;
  listening?: boolean;
}

export const HudReticle: React.FC<HudReticleProps> = ({ energy, speaking, listening = false }) => {
  const pulseScale = 1 + energy * (speaking ? 0.065 : listening ? 0.04 : 0.018);
  const ticks = Array.from({ length: 36 }, (_, i) => i * 10);

  return (
    <div className="reticle-layer">
      <svg
        viewBox="0 0 500 500"
        className="reticle-svg"
        style={{
          transform: `scale(${pulseScale.toFixed(3)})`,
          transition: "transform 90ms cubic-bezier(0.22, 1, 0.36, 1)",
        }}
      >
        <defs>
          <radialGradient id="crimsonAura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#e11d48" stopOpacity={speaking ? "0.24" : "0.14"} />
            <stop offset="52%" stopColor="#7f1d1d" stopOpacity="0.07" />
            <stop offset="100%" stopColor="#050507" stopOpacity="0" />
          </radialGradient>
        </defs>

        <circle cx="250" cy="250" r="228" fill="url(#crimsonAura)" />

        {/* Subtle hairline axial guides */}
        <line x1="16" y1="250" x2="64" y2="250" stroke="#f43f5e" strokeOpacity="0.32" strokeWidth="0.8" />
        <line x1="436" y1="250" x2="484" y2="250" stroke="#f43f5e" strokeOpacity="0.32" strokeWidth="0.8" />
        <line x1="250" y1="16" x2="250" y2="64" stroke="#f43f5e" strokeOpacity="0.32" strokeWidth="0.8" />
        <line x1="250" y1="436" x2="250" y2="484" stroke="#f43f5e" strokeOpacity="0.32" strokeWidth="0.8" />

        {/* Fine outer halo with 4-point signature star flares */}
        <g className="spin-slow">
          <circle
            cx="250"
            cy="250"
            r="204"
            fill="none"
            stroke="#fb7185"
            strokeOpacity="0.22"
            strokeWidth="0.9"
          />
          <circle
            cx="250"
            cy="250"
            r="196"
            fill="none"
            stroke="#e11d48"
            strokeOpacity="0.28"
            strokeWidth="0.7"
            strokeDasharray="64 26 8 26"
          />
          {[0, 90, 180, 270].map((deg) => (
            <path
              key={deg}
              d="M 250 38 L 253 46 L 261 49 L 253 52 L 250 60 L 247 52 L 239 49 L 247 46 Z"
              fill="#ff2e55"
              fillOpacity="0.82"
              transform={`rotate(${deg} 250 250)`}
            />
          ))}
        </g>

        {/* Precision inner tick ring */}
        <g className="spin-reverse">
          <circle
            cx="250"
            cy="250"
            r="164"
            fill="none"
            stroke="#f43f5e"
            strokeOpacity="0.25"
            strokeWidth="0.75"
          />
          {ticks.map((deg) => (
            <line
              key={deg}
              x1="250"
              y1={deg % 30 === 0 ? "82" : "86"}
              x2="250"
              y2="90"
              stroke="#fb7185"
              strokeOpacity={deg % 30 === 0 ? "0.65" : "0.24"}
              strokeWidth={deg % 30 === 0 ? "1.2" : "0.7"}
              transform={`rotate(${deg} 250 250)`}
            />
          ))}
        </g>

        {/* Reactive audio ring */}
        <circle
          cx="250"
          cy="250"
          r="134"
          fill="none"
          stroke="#ff2e55"
          strokeOpacity={speaking ? "0.65" : listening ? "0.42" : "0.18"}
          strokeWidth={speaking ? "1.4" : "0.8"}
          strokeDasharray="110 38 18 38"
          className="spin-fast"
        />
      </svg>
    </div>
  );
};
