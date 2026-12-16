import React from 'react';

export const GlasswareGraphic: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <svg
      viewBox="0 0 180 120"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="flaskLiquid1" x1="0" y1="65" x2="0" y2="110" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.75" />
          <stop offset="100%" stopColor="#1d4ed8" stopOpacity="0.9" />
        </linearGradient>
        <linearGradient id="flaskLiquid2" x1="0" y1="72" x2="0" y2="110" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.75" />
          <stop offset="100%" stopColor="#0284c7" stopOpacity="0.88" />
        </linearGradient>
        <filter id="flaskGlow" x="-25%" y="-25%" width="150%" height="150%">
          <feGaussianBlur stdDeviation="3.5" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {/* Surface reflection line */}
      <ellipse cx="92" cy="112" rx="76" ry="5" fill="#38bdf8" fillOpacity="0.16" />

      {/* Left Small Beaker */}
      <g filter="url(#flaskGlow)">
        <path
          d="M16 58 L16 104 C16 108 19 110 23 110 L47 110 C51 110 54 108 54 104 L54 58"
          stroke="#7dd3fc"
          strokeOpacity="0.65"
          strokeWidth="1.6"
          fill="#0c2654"
          fillOpacity="0.35"
        />
        <path d="M13 58 L57 58" stroke="#bae6fd" strokeOpacity="0.75" strokeWidth="2" strokeLinecap="round" />
        <path
          d="M18 82 Q35 77 52 82 L52 103 C52 106 50 108 47 108 L23 108 C20 108 18 106 18 103 Z"
          fill="url(#flaskLiquid2)"
        />
        <line x1="24" y1="68" x2="31" y2="68" stroke="#bae6fd" strokeOpacity="0.45" strokeWidth="1.2" />
        <line x1="24" y1="75" x2="29" y2="75" stroke="#bae6fd" strokeOpacity="0.45" strokeWidth="1.2" />
      </g>

      {/* Center Tall Erlenmeyer Flask */}
      <g filter="url(#flaskGlow)">
        <path
          d="M78 24 L78 52 L57 98 C54 104 58 110 65 110 L111 110 C118 110 122 104 119 98 L98 52 L98 24"
          stroke="#93c5fd"
          strokeOpacity="0.82"
          strokeWidth="1.8"
          fill="#0e2c61"
          fillOpacity="0.4"
        />
        <rect x="74" y="20" width="28" height="5" rx="2.5" stroke="#bae6fd" strokeWidth="1.4" fill="#1e40af" fillOpacity="0.5" />
        <path
          d="M66 80 Q88 74 110 80 L117 98 C119 103 116 108 110 108 L66 108 C60 108 57 103 59 98 Z"
          fill="url(#flaskLiquid1)"
        />
        <circle cx="80" cy="96" r="2.2" fill="#e0f2fe" fillOpacity="0.75" />
        <circle cx="94" cy="90" r="1.6" fill="#e0f2fe" fillOpacity="0.75" />
        <circle cx="88" cy="101" r="1.4" fill="#e0f2fe" fillOpacity="0.6" />
      </g>

      {/* Right Round-Bottom / Conical Flask */}
      <g filter="url(#flaskGlow)">
        <path
          d="M132 36 L132 60 L119 99 C117 105 121 110 127 110 L157 110 C163 110 167 105 165 99 L152 60 L152 36"
          stroke="#7dd3fc"
          strokeOpacity="0.72"
          strokeWidth="1.6"
          fill="#0c2654"
          fillOpacity="0.38"
        />
        <rect x="129" y="33" width="26" height="4" rx="2" stroke="#bae6fd" strokeWidth="1.3" />
        <path
          d="M124 85 Q142 80 160 85 L163 99 C165 104 161 108 156 108 L128 108 C123 108 119 104 121 99 Z"
          fill="url(#flaskLiquid2)"
        />
        <circle cx="144" cy="95" r="1.8" fill="#e0f2fe" fillOpacity="0.7" />
      </g>
    </svg>
  );
};
