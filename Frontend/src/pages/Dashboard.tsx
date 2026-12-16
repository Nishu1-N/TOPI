import React from 'react';
import { Play, ArrowRight } from 'lucide-react';
import { HERO_MOLECULE_STRUCTURE } from '../data/compounds';
import { Molecule3D } from '../components/Molecule3D';
import { OrganSilhouette } from '../components/OrganSilhouette';
import { GlasswareGraphic } from '../components/GlasswareGraphic';

interface DashboardProps {
  onStartAnalysis: () => void;
  isDark: boolean;
}

const FlaskStatIcon: React.FC = () => (
  <svg viewBox="0 0 36 36" fill="none" className="w-8 h-8 drop-shadow-[0_0_10px_rgba(56,189,248,0.55)]">
    <path
      d="M14 5 H22 M15.5 5 V13.5 L8.5 27.5 C7.5 29.5 8.9 31.5 11.1 31.5 H24.9 C27.1 31.5 28.5 29.5 27.5 27.5 L20.5 13.5 V5"
      stroke="#38bdf8"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="rgba(56,189,248,0.16)"
    />
    <path
      d="M11.6 22.5 Q18 20.5 24.4 22.5 L26.6 27.2 C27.2 28.5 26.2 30 24.7 30 H11.3 C9.8 30 8.8 28.5 9.4 27.2 Z"
      fill="#2563eb"
    />
    <circle cx="16.5" cy="26" r="1.3" fill="#bae6fd" />
    <circle cx="20.5" cy="24.5" r="1" fill="#e0f2fe" />
  </svg>
);

const ShieldStatIcon: React.FC = () => (
  <svg viewBox="0 0 36 36" fill="none" className="w-8 h-8 drop-shadow-[0_0_10px_rgba(16,185,129,0.5)]">
    <path
      d="M18 4 L29 8.5 V17.2 C29 24.4 24.2 29.8 18 32 C11.8 29.8 7 24.4 7 17.2 V8.5 L18 4 Z"
      fill="#10b981"
    />
    <path
      d="M13.5 18 L16.7 21.2 L23 14.8"
      stroke="#041e18"
      strokeWidth="2.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const BoltStatIcon: React.FC = () => (
  <svg viewBox="0 0 36 36" fill="none" className="w-8 h-8 drop-shadow-[0_0_10px_rgba(245,158,11,0.55)]">
    <path
      d="M20.5 4 L9.5 19.5 H17.5 L15.5 32 L26.5 16.5 H18.5 L20.5 4 Z"
      fill="#fbbf24"
      stroke="#fde68a"
      strokeWidth="0.8"
      strokeLinejoin="round"
    />
  </svg>
);

const BarsStatIcon: React.FC = () => (
  <svg viewBox="0 0 36 36" fill="none" className="w-8 h-8 drop-shadow-[0_0_10px_rgba(59,130,246,0.55)]">
    <rect x="6" y="19" width="5.5" height="11" rx="2" fill="#38bdf8" />
    <rect x="15.25" y="13" width="5.5" height="17" rx="2" fill="#3b82f6" />
    <rect x="24.5" y="7" width="5.5" height="23" rx="2" fill="#2563eb" />
  </svg>
);

export const Dashboard: React.FC<DashboardProps> = ({ onStartAnalysis, isDark }) => {
  const statCards = [
    {
      icon: <FlaskStatIcon />,
      value: '7',
      label: 'Toxicity Endpoints',
      accentGlow: 'from-sky-500/18 via-blue-500/5 to-transparent',
      accentBorder: 'hover:border-sky-400/50',
      barClass: 'from-sky-400 to-blue-500',
    },
    {
      icon: <ShieldStatIcon />,
      value: '1',
      label: 'Ames Prediction',
      accentGlow: 'from-emerald-500/18 via-teal-500/5 to-transparent',
      accentBorder: 'hover:border-emerald-400/50',
      barClass: 'from-emerald-400 to-teal-400',
    },
    {
      icon: <BoltStatIcon />,
      value: null,
      label: 'Fast & Accurate',
      sublabel: 'Real-time ML inference',
      accentGlow: 'from-amber-500/18 via-orange-500/5 to-transparent',
      accentBorder: 'hover:border-amber-400/50',
      barClass: 'from-amber-400 to-orange-400',
    },
    {
      icon: <BarsStatIcon />,
      value: null,
      label: 'Research Ready',
      sublabel: 'Multi-organ profiling',
      accentGlow: 'from-indigo-500/20 via-blue-500/5 to-transparent',
      accentBorder: 'hover:border-indigo-400/50',
      barClass: 'from-blue-400 to-indigo-500',
    },
  ];

  return (
    <div className="space-y-4 pb-6 relative">
      {/* Unified glowing neural network constellation spanning behind molecule and 3D anatomy */}
      <svg
        viewBox="0 0 900 300"
        fill="none"
        className="pointer-events-none absolute top-0 inset-x-0 w-full h-[300px] z-0 opacity-85"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden="true"
      >
        <defs>
          <radialGradient id="heroBlueAura" cx="62%" cy="48%" r="48%">
            <stop offset="0%" stopColor="#1d4ed8" stopOpacity="0.28" />
            <stop offset="60%" stopColor="#0284c7" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#030917" stopOpacity="0" />
          </radialGradient>
          <filter id="nodeGlow" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="3.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        <rect width="900" height="300" fill="url(#heroBlueAura)" />
        <g stroke="#38bdf8" strokeOpacity="0.22" strokeWidth="1">
          <line x1="90" y1="120" x2="185" y2="95" />
          <line x1="185" y1="95" x2="275" y2="150" />
          <line x1="275" y1="150" x2="385" y2="115" />
          <line x1="385" y1="115" x2="465" y2="175" />
          <line x1="465" y1="175" x2="555" y2="135" />
          <line x1="555" y1="135" x2="645" y2="165" />
          <line x1="465" y1="175" x2="515" y2="235" />
          <line x1="515" y1="235" x2="615" y2="220" />
          <line x1="555" y1="135" x2="535" y2="70" />
          <line x1="535" y1="70" x2="635" y2="90" />
          <line x1="385" y1="115" x2="445" y2="65" />
          <line x1="445" y1="65" x2="535" y2="70" />
          <line x1="275" y1="150" x2="345" y2="225" />
          <line x1="345" y1="225" x2="465" y2="175" />
        </g>
        <g filter="url(#nodeGlow)" fill="#60a5fa">
          <circle cx="90" cy="120" r="2.5" fill="#38bdf8" fillOpacity="0.7" />
          <circle cx="185" cy="95" r="2.2" fill="#7dd3fc" fillOpacity="0.6" />
          <circle cx="275" cy="150" r="2.8" fill="#38bdf8" fillOpacity="0.65" />
          <circle cx="385" cy="115" r="3" fill="#60a5fa" fillOpacity="0.8" />
          <circle cx="445" cy="65" r="2.2" fill="#38bdf8" fillOpacity="0.75" />
          <circle cx="465" cy="175" r="4" fill="#38bdf8" fillOpacity="0.9" />
          <circle cx="535" cy="70" r="3.2" fill="#60a5fa" fillOpacity="0.85" />
          <circle cx="555" cy="135" r="3.8" fill="#7dd3fc" fillOpacity="0.95" />
          <circle cx="515" cy="235" r="2.8" fill="#38bdf8" fillOpacity="0.75" />
          <circle cx="615" cy="220" r="2.5" fill="#60a5fa" fillOpacity="0.7" />
          <circle cx="635" cy="90" r="2.6" fill="#38bdf8" fillOpacity="0.75" />
          <circle cx="645" cy="165" r="2.4" fill="#7dd3fc" fillOpacity="0.7" />
          <circle cx="345" cy="225" r="2.2" fill="#60a5fa" fillOpacity="0.6" />
        </g>
      </svg>

      {/* Main Split: Left (Hero + Molecule + 2x2 Stat Cards) | Right (Dedicated 3D Anatomy) */}
      <div className="relative z-10 grid grid-cols-1 md:grid-cols-12 gap-5 items-stretch pt-1">
        {/* Left Column */}
        <div className="md:col-span-7 lg:col-span-7 flex flex-col justify-between gap-4 min-w-0">
          <div>
            <h1
              className={`text-2xl sm:text-3xl lg:text-[34px] font-bold tracking-tight ${
                isDark ? 'text-white' : 'text-slate-900'
              }`}
            >
              Welcome to TOIP
            </h1>
            <p
              className={`mt-1 text-sm sm:text-[15px] ${
                isDark ? 'text-slate-300/85' : 'text-slate-600'
              }`}
            >
              Toxicity and Organ Impact Prediction
            </p>

            {/* 3D Floating Molecule over Neural Mesh */}
            <div className="relative z-10 w-full h-40 sm:h-44 mt-2 animate-float-slow">
              <Molecule3D
                structure={HERO_MOLECULE_STRUCTURE}
                showMesh={false}
                scaleMultiplier={1.1}
                className="w-full h-full"
              />
            </div>
          </div>

          {/* 4 Stat / Feature Cards stacked cleanly as 2x2 */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 sm:gap-4">
            {statCards.map((card, idx) => (
              <div
                key={idx}
                onClick={onStartAnalysis}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') onStartAnalysis();
                }}
                className={`toip-card toip-card-hover ${card.accentBorder} relative overflow-hidden rounded-2xl p-4 sm:p-4 flex flex-col justify-between min-h-[114px] cursor-pointer group`}
              >
                {/* Subtle top-left colored ambient glow */}
                <div
                  className={`pointer-events-none absolute inset-0 bg-gradient-to-br ${card.accentGlow} opacity-80 group-hover:opacity-100 transition-opacity`}
                  aria-hidden="true"
                />

                <div className="relative z-10 transition-transform duration-200 group-hover:scale-105 origin-left">
                  {card.icon}
                </div>

                <div className="relative z-10 mt-2.5">
                  {card.value && (
                    <div
                      className={`text-2xl sm:text-[26px] font-bold leading-none mb-1.5 ${
                        isDark ? 'text-white' : 'text-slate-900'
                      }`}
                    >
                      {card.value}
                    </div>
                  )}
                  <div
                    className={`text-xs sm:text-[13px] font-semibold ${
                      isDark ? 'text-slate-100' : 'text-slate-800'
                    }`}
                  >
                    {card.label}
                  </div>
                  {card.sublabel && (
                    <div className={`text-[11px] mt-0.5 ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                      {card.sublabel}
                    </div>
                  )}
                </div>

                {/* Crisp bottom colored accent bar */}
                <div
                  className={`absolute bottom-0 inset-x-0 h-[2px] bg-gradient-to-r ${card.barClass} opacity-55 group-hover:opacity-100 transition-opacity`}
                />
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Dedicated full-height 3D Human Anatomy stage with zero overlap */}
        <div className="md:col-span-5 lg:col-span-5 flex items-center justify-center">
          <div className="w-full h-[380px] sm:h-[420px] md:h-[490px] lg:h-[510px]">
            <OrganSilhouette className="w-full h-full" isDark={isDark} />
          </div>
        </div>
      </div>

      {/* Quick Start Row */}
      <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4 pt-1">
        <div className="space-y-3 shrink-0">
          <h2
            className={`text-lg sm:text-xl font-bold ${
              isDark ? 'text-white' : 'text-slate-900'
            }`}
          >
            Quick Start
          </h2>
          <button
            type="button"
            onClick={onStartAnalysis}
            className="toip-primary-btn inline-flex items-center gap-2.5 px-7 py-3.5 rounded-xl text-sm font-semibold text-white cursor-pointer"
          >
            <Play className="w-3.5 h-3.5 fill-white" />
            <span>Start New Analysis</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>

        <div className="toip-card rounded-2xl px-6 py-4 flex items-center justify-between gap-5 flex-1 md:max-w-xl overflow-hidden">
          <p
            className={`text-xs sm:text-sm leading-relaxed ${
              isDark ? 'text-slate-300/90' : 'text-slate-600'
            }`}
          >
            Analyze chemical compounds and get comprehensive toxicity predictions in seconds.
          </p>
          <GlasswareGraphic className="hidden sm:block w-36 h-24 shrink-0 -mb-2" />
        </div>
      </div>
    </div>
  );
};
