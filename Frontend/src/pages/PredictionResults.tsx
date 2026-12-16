import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  FlaskConical,
  HelpCircle,
  Info,
  ShieldAlert,
} from 'lucide-react';
import type { CompoundAnalysis, EndpointPrediction } from '../types';

interface PredictionResultsProps {
  result: CompoundAnalysis | null;
  onStartNewAnalysis: () => void;
  isDark: boolean;
}

const DEFAULT_ORGAN_LABELS: Record<EndpointPrediction['id'], string> = {
  reproductive: 'Ovaries, Testes, Uterus',
  neurotoxicity: 'Brain & Nervous System',
  nephrotoxicity: 'Kidneys',
  hepatotoxicity: 'Liver',
  developmental: 'Embryo & Fetus',
  cardiotoxicity: 'Heart',
  carcinogenicity: 'Cancer Risk',
  ames: 'DNA & Bacterial Mutagenicity',
  corrosion: 'Skin / Surface Contact (Separate Model)',
};

const ALL_ENDPOINT_ORDER: EndpointPrediction['id'][] = [
  'reproductive',
  'neurotoxicity',
  'nephrotoxicity',
  'hepatotoxicity',
  'developmental',
  'cardiotoxicity',
  'carcinogenicity',
  'ames',
];

function formatOrganLabel(raw: string): string {
  return raw
    .split(/(\s+|,|&)/)
    .map((part) => {
      if (!part || /^(\s+|,|&)$/.test(part)) return part;
      return part.charAt(0).toUpperCase() + part.slice(1).toLowerCase();
    })
    .join('');
}

const OrganIllustration: React.FC<{ id: EndpointPrediction['id'] }> = ({ id }) => {
  switch (id) {
    case 'reproductive':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_16px_rgba(244,114,182,0.5)]">
          <defs>
            <linearGradient id="reproGrad" x1="16" y1="16" x2="56" y2="60" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#f9a8d4" />
              <stop offset="50%" stopColor="#ec4899" />
              <stop offset="100%" stopColor="#9d174d" />
            </linearGradient>
          </defs>
          <path
            d="M12 24 C17 14, 26 17, 30 25 L42 25 C46 17, 55 14, 60 24"
            stroke="#f9a8d4"
            strokeWidth="3.5"
            strokeLinecap="round"
          />
          <ellipse cx="13" cy="28" rx="5.5" ry="3.8" fill="url(#reproGrad)" stroke="#fbcfe8" strokeWidth="1" />
          <ellipse cx="59" cy="28" rx="5.5" ry="3.8" fill="url(#reproGrad)" stroke="#fbcfe8" strokeWidth="1" />
          <path
            d="M25 24 C25 19, 47 19, 47 24 C47 34, 41 42, 40 51 L40 60 L32 60 L32 51 C31 42, 25 34, 25 24 Z"
            fill="url(#reproGrad)"
            stroke="#fbcfe8"
            strokeWidth="1.3"
          />
          <path d="M36 27 V46" stroke="#fdf2f8" strokeOpacity="0.35" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );

    case 'neurotoxicity':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(56,189,248,0.55)]">
          <defs>
            <linearGradient id="brainGrad" x1="14" y1="10" x2="58" y2="58" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#a5f3fc" />
              <stop offset="45%" stopColor="#38bdf8" />
              <stop offset="100%" stopColor="#1d4ed8" />
            </linearGradient>
          </defs>
          <path
            d="M35 13 C23 13, 15 20, 15 30 C11 33, 11 42, 17 45 C17 52, 24 56, 32 55 C34 55, 35 53, 35 50 Z"
            fill="url(#brainGrad)"
            stroke="#bae6fd"
            strokeWidth="1.3"
          />
          <path
            d="M37 13 C49 13, 57 20, 57 30 C61 33, 61 42, 55 45 C55 52, 48 56, 40 55 C38 55, 37 53, 37 50 Z"
            fill="url(#brainGrad)"
            stroke="#bae6fd"
            strokeWidth="1.3"
          />
          <path
            d="M22 24 Q29 27 25 34 M21 39 Q28 41 26 48 M50 24 Q43 27 47 34 M51 39 Q44 41 46 48"
            stroke="#e0f2fe"
            strokeOpacity="0.85"
            strokeWidth="1.6"
            strokeLinecap="round"
          />
          <path d="M36 52 V63" stroke="#60a5fa" strokeWidth="3.4" strokeLinecap="round" />
        </svg>
      );

    case 'nephrotoxicity':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(34,211,238,0.55)]">
          <defs>
            <linearGradient id="kidneyGrad" x1="10" y1="14" x2="62" y2="56" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#a5f3fc" />
              <stop offset="50%" stopColor="#06b6d4" />
              <stop offset="100%" stopColor="#0369a1" />
            </linearGradient>
          </defs>
          <path
            d="M24 16 C15 16, 11 25, 12 35 C13 45, 19 51, 25 49 C29 48, 30 43, 28 38 C27 35, 27 30, 28 27 C30 21, 29 16, 24 16 Z"
            fill="url(#kidneyGrad)"
            stroke="#cffafe"
            strokeWidth="1.3"
          />
          <path
            d="M48 16 C57 16, 61 25, 60 35 C59 45, 53 51, 47 49 C43 48, 42 43, 44 38 C45 35, 45 30, 44 27 C42 21, 43 16, 48 16 Z"
            fill="url(#kidneyGrad)"
            stroke="#cffafe"
            strokeWidth="1.3"
          />
          <path d="M28 36 Q33 45 33 60 M44 36 Q39 45 39 60" stroke="#67e8f9" strokeWidth="2.2" strokeLinecap="round" />
        </svg>
      );

    case 'hepatotoxicity':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(244,63,94,0.5)]">
          <defs>
            <linearGradient id="liverGrad" x1="10" y1="18" x2="62" y2="54" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#fda4af" />
              <stop offset="45%" stopColor="#e11d48" />
              <stop offset="100%" stopColor="#881337" />
            </linearGradient>
          </defs>
          <path
            d="M12 29 C12 19, 26 16, 45 19 C56 21, 61 28, 56 35 C50 44, 38 45, 30 50 C22 54, 14 53, 12 45 C11 38, 12 34, 12 29 Z"
            fill="url(#liverGrad)"
            stroke="#fecdd3"
            strokeWidth="1.3"
          />
          <path d="M33 20 L29 48" stroke="#ffe4e6" strokeOpacity="0.65" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      );

    case 'developmental':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(251,146,60,0.5)]">
          <defs>
            <linearGradient id="embryoGrad" x1="16" y1="14" x2="54" y2="58" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#ffedd5" />
              <stop offset="50%" stopColor="#fb923c" />
              <stop offset="100%" stopColor="#9a3412" />
            </linearGradient>
          </defs>
          <circle cx="36" cy="36" r="24" stroke="#fdba74" strokeOpacity="0.4" strokeWidth="1.6" fill="rgba(251, 146, 60, 0.1)" />
          <path
            d="M41 18 C28 18, 21 26, 21 37 C21 47, 28 54, 37 54 C44 54, 49 50, 49 45 C49 40, 44 37, 40 38 C36 39, 35 36, 36 32 C38 28, 44 28, 48 25 C50 21, 47 18, 41 18 Z"
            fill="url(#embryoGrad)"
            stroke="#ffedd5"
            strokeWidth="1.3"
          />
          <circle cx="42" cy="24" r="2.2" fill="#fff7ed" />
        </svg>
      );

    case 'cardiotoxicity':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(244,63,94,0.55)]">
          <defs>
            <linearGradient id="heartGrad" x1="18" y1="18" x2="54" y2="60" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#fda4af" />
              <stop offset="50%" stopColor="#e11d48" />
              <stop offset="100%" stopColor="#881337" />
            </linearGradient>
          </defs>
          <path d="M29 21 V12 M38 21 V10 M45 25 L51 16" stroke="#60a5fa" strokeWidth="3.6" strokeLinecap="round" />
          <path
            d="M36 59 C36 59, 16 46, 16 30 C16 23, 21 18, 28 18 C32 18, 35 20, 36 22 C37 20, 40 18, 44 18 C51 18, 56 23, 56 30 C56 46, 36 59, 36 59 Z"
            fill="url(#heartGrad)"
            stroke="#fecdd3"
            strokeWidth="1.3"
          />
          <path d="M25 34 H30 L34 26 L38 43 L42 32 L44 34 H49" stroke="#fff1f2" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );

    case 'carcinogenicity':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_18px_rgba(139,92,246,0.55)]">
          <defs>
            <linearGradient id="ribbonGrad" x1="18" y1="12" x2="54" y2="60" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#c4b5fd" />
              <stop offset="50%" stopColor="#7c3aed" />
              <stop offset="100%" stopColor="#4338ca" />
            </linearGradient>
          </defs>
          <path
            d="M36 14 C27 14, 22 19, 22 26 C22 33, 29 40, 36 46 C43 40, 50 33, 50 26 C50 19, 45 14, 36 14 Z"
            stroke="url(#ribbonGrad)"
            strokeWidth="7.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path d="M31 40 L21 58" stroke="#8b5cf6" strokeWidth="7.5" strokeLinecap="round" />
          <path d="M41 40 L51 58" stroke="#6366f1" strokeWidth="7.5" strokeLinecap="round" />
        </svg>
      );

    case 'ames':
      return (
        <svg viewBox="0 0 72 72" fill="none" className="w-11 h-11 xl:w-12 xl:h-12 shrink-0 drop-shadow-[0_0_16px_rgba(52,211,153,0.45)]">
          <path
            d="M20 12 C52 22, 52 34, 20 44 C10 48, 52 54, 52 60"
            stroke="#22d3ee"
            strokeWidth="3.5"
            strokeLinecap="round"
          />
          <path
            d="M52 12 C20 22, 20 34, 52 44 C62 48, 20 54, 20 60"
            stroke="#34d399"
            strokeWidth="3.5"
            strokeLinecap="round"
          />
          {[18, 28, 38, 50].map((y) => (
            <line key={y} x1="24" y1={y} x2="48" y2={y} stroke="#a7f3d0" strokeWidth="2.2" strokeLinecap="round" />
          ))}
        </svg>
      );

    default:
      return null;
  }
};

function getEndpointVisuals(
  ep: EndpointPrediction,
  isUncertain = false,
  isOutOfDomainOrganic = false
) {
  if (!ep.scoreValid || ep.status === 'Not Evaluable') {
    return {
      label: 'Not Evaluable (Out-of-Domain)',
      badgeClass:
        'bg-slate-500/20 text-slate-300 border border-slate-400/40 px-2.5 py-0.5 rounded-full text-[11px] font-semibold inline-flex items-center gap-1.5',
      barClass: 'bg-slate-600/50',
      icon: <HelpCircle className="w-3.5 h-3.5 text-slate-300 shrink-0" />,
    };
  }

  if (isOutOfDomainOrganic) {
    const isPos = ep.predictedClass === 1 || ep.status === 'High Risk' || ep.status === 'Positive';
    return {
      label: isPos ? 'Positive (Out-of-Domain · Experimental)' : 'Negative (Out-of-Domain · Experimental)',
      badgeClass:
        'bg-amber-500/20 text-amber-200 border border-amber-400/40 px-2.5 py-0.5 rounded-full text-[11px] font-semibold inline-flex items-center gap-1.5',
      barClass: 'bg-gradient-to-r from-amber-500 to-yellow-400 shadow-[0_0_12px_rgba(245,158,11,0.4)]',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />,
    };
  }

  if (ep.predictedClass === 1 || ep.status === 'High Risk' || ep.status === 'Positive') {
    const isHigh = ep.status === 'High Risk' || ep.status === 'Positive';
    return {
      label: isUncertain ? 'Positive (Boundary · Uncertain)' : isHigh ? 'Positive (High Score)' : 'Positive',
      badgeClass: isHigh
        ? 'bg-rose-500/20 text-rose-300 border border-rose-400/40 px-2.5 py-0.5 rounded-full text-[12px] font-semibold inline-flex items-center gap-1.5'
        : 'bg-amber-500/20 text-amber-300 border border-amber-400/40 px-2.5 py-0.5 rounded-full text-[12px] font-semibold inline-flex items-center gap-1.5',
      barClass: isHigh
        ? 'bg-gradient-to-r from-rose-600 via-rose-500 to-pink-500 shadow-[0_0_12px_rgba(244,63,94,0.5)]'
        : 'bg-gradient-to-r from-amber-500 to-orange-400 shadow-[0_0_12px_rgba(245,158,11,0.45)]',
      icon: <AlertTriangle className={`w-3.5 h-3.5 shrink-0 ${isHigh ? 'text-rose-400' : 'text-amber-400'}`} />,
    };
  }

  if (isUncertain) {
    return {
      label: 'Negative (Boundary · Uncertain)',
      badgeClass:
        'bg-amber-500/20 text-amber-300 border border-amber-400/35 px-2.5 py-0.5 rounded-full text-[12px] font-semibold inline-flex items-center gap-1.5',
      barClass: 'bg-gradient-to-r from-amber-500 to-yellow-400 shadow-[0_0_12px_rgba(245,158,11,0.45)]',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />,
    };
  }

  return {
    label: 'Negative',
    badgeClass:
      'bg-emerald-500/20 text-emerald-300 border border-emerald-400/40 px-2.5 py-0.5 rounded-full text-[12px] font-semibold inline-flex items-center gap-1.5',
    barClass: 'bg-gradient-to-r from-emerald-500 to-teal-400 shadow-[0_0_12px_rgba(16,185,129,0.45)]',
    icon: <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />,
  };
}

export const PredictionResults: React.FC<PredictionResultsProps> = ({
  result,
  onStartNewAnalysis,
  isDark,
}) => {
  if (!result) {
    return (
      <div className="space-y-5 pb-8">
        <div className="flex items-center gap-3.5">
          <div className="w-11 h-11 rounded-2xl bg-cyan-500/15 border border-cyan-400/35 flex items-center justify-center">
            <FlaskConical className="w-5 h-5 text-cyan-300" />
          </div>
          <div>
            <h1 className={`text-2xl sm:text-3xl font-extrabold tracking-tight ${isDark ? 'text-white' : 'text-slate-900'}`}>
              Prediction <span className="text-cyan-400">Results</span>
            </h1>
            <p className={`text-xs sm:text-sm ${isDark ? 'text-slate-300/80' : 'text-slate-600'}`}>
              Molecular Toxicity Analysis
            </p>
          </div>
        </div>

        <div className="toip-card rounded-[22px] p-10 flex flex-col items-center justify-center text-center gap-4">
          <div className="w-14 h-14 rounded-2xl bg-sky-500/15 border border-sky-400/25 flex items-center justify-center">
            <FlaskConical className="w-7 h-7 text-sky-400" />
          </div>
          <div className="space-y-1 max-w-md">
            <h2 className={`text-lg font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
              No Prediction Results Yet
            </h2>
            <p className={`text-sm ${isDark ? 'text-slate-400' : 'text-slate-600'}`}>
              Submit a chemical name or SMILES string in New Analysis to view toxicity predictions.
            </p>
          </div>
          <button
            type="button"
            onClick={onStartNewAnalysis}
            className="toip-primary-btn inline-flex items-center gap-2 px-6 py-2.5 rounded-xl text-sm font-semibold text-white cursor-pointer"
          >
            <span>Go to New Analysis</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      </div>
    );
  }

  const displayChemicalName =
    result.name && result.name.trim() && result.name.trim() !== result.smiles.trim()
      ? result.name.trim()
      : 'Chemical Name Not Identified';

  const bannerConfig =
    result.overallLevel === 'High Risk'
      ? {
        wrap:
          'border-rose-400/45 bg-gradient-to-r from-rose-900/75 via-purple-950/65 to-[#09183a]/90 shadow-[0_0_28px_rgba(244,63,94,0.22)]',
        iconWrap:
          'bg-gradient-to-br from-rose-500 to-pink-600 text-white shadow-[0_0_22px_rgba(244,63,94,0.55)]',
        icon: <AlertTriangle className="w-6 h-6" />,
        highlight: 'text-rose-400',
        waveStroke: '#38bdf8',
      }
      : result.overallLevel === 'Moderate Risk'
        ? {
          wrap:
            'border-amber-400/40 bg-gradient-to-r from-amber-950/70 via-orange-950/45 to-[#09183a]/90 shadow-[0_0_26px_rgba(245,158,11,0.18)]',
          iconWrap:
            'bg-gradient-to-br from-amber-400 to-orange-500 text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.45)]',
          icon: <AlertOctagon className="w-6 h-6" />,
          highlight: 'text-amber-300',
          waveStroke: '#fbbf24',
        }
        : result.overallLevel === 'Out of Domain'
          ? {
            wrap:
              'border-slate-400/45 bg-gradient-to-r from-slate-800/80 via-sky-950/55 to-[#09183a]/90 shadow-[0_0_24px_rgba(148,163,184,0.18)]',
            iconWrap:
              'bg-gradient-to-br from-slate-400 to-sky-500 text-slate-950 shadow-[0_0_18px_rgba(148,163,184,0.4)]',
            icon: <ShieldAlert className="w-6 h-6" />,
            highlight: 'text-sky-300',
            waveStroke: '#94a3b8',
          }
          : {
            wrap:
              'border-emerald-400/40 bg-gradient-to-r from-emerald-950/70 via-teal-950/45 to-[#09183a]/90 shadow-[0_0_26px_rgba(16,185,129,0.18)]',
            iconWrap:
              'bg-gradient-to-br from-emerald-400 to-teal-500 text-slate-950 shadow-[0_0_20px_rgba(16,185,129,0.45)]',
            icon: <Check className="w-6 h-6 stroke-[2.8]" />,
            highlight: 'text-emerald-300',
            waveStroke: '#34d399',
          };

  const allEndpoints = ALL_ENDPOINT_ORDER.map((id) =>
    result.endpoints.find((ep) => ep.id === id)
  ).filter((ep): ep is EndpointPrediction => Boolean(ep));

  return (
    <div className="relative overflow-hidden rounded-3xl pb-6">
      <div className="relative z-10 space-y-4">
        {/* Header Section */}
        <div className="flex items-center gap-4 pt-1">
          <svg
            viewBox="0 0 48 56"
            fill="none"
            className="w-11 h-12 shrink-0 drop-shadow-[0_0_14px_rgba(34,211,238,0.55)]"
            aria-hidden="true"
          >
            <path d="M12 6 C36 16, 36 26, 12 36 C-2 42, 36 48, 36 52" stroke="#22d3ee" strokeWidth="2.8" strokeLinecap="round" />
            <path d="M36 6 C12 16, 12 26, 36 36 C50 42, 12 48, 12 52" stroke="#3b82f6" strokeWidth="2.8" strokeLinecap="round" />
            {[12, 21, 30, 41].map((y) => (
              <line key={y} x1="16" y1={y} x2="32" y2={y} stroke="#a5f3fc" strokeWidth="1.8" strokeLinecap="round" />
            ))}
          </svg>
          <div>
            <h1 className={`text-2xl sm:text-[34px] font-extrabold tracking-tight leading-none ${isDark ? 'text-white' : 'text-slate-900'}`}>
              Prediction <span className="text-cyan-400">Results</span>
            </h1>
            <p className={`text-xs sm:text-sm font-medium mt-1.5 ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
              Multi-Endpoint Molecular Toxicity Analysis (7 Organ Endpoints + Ames)
            </p>
          </div>
        </div>

        {/* 4-Section Horizontal Chemical Information Card */}
        <div className="rounded-2xl border border-sky-400/30 bg-[#081634]/80 backdrop-blur-xl px-5 py-3.5 shadow-[0_10px_32px_-8px_rgba(14,165,233,0.28)]">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-4 md:gap-0 md:divide-x md:divide-sky-400/20 items-center">
            <div className="md:col-span-1 flex items-center md:justify-center md:pr-4">
              <div className="w-13 h-13 rounded-full bg-gradient-to-br from-cyan-400/25 to-blue-700/45 border border-cyan-300/55 flex items-center justify-center shadow-[0_0_22px_rgba(34,211,238,0.4)]">
                <FlaskConical className="w-6 h-6 text-cyan-300" />
              </div>
            </div>

            <div className="md:col-span-4 md:px-5 min-w-0">
              <div className={`text-[11px] font-medium ${isDark ? 'text-slate-300/75' : 'text-slate-500'}`}>
                Chemical Name
              </div>
              <h2 className={`text-base sm:text-lg font-bold leading-snug break-words mt-0.5 ${isDark ? 'text-white' : 'text-slate-900'}`}>
                {displayChemicalName}
              </h2>
              {(result.molecularFormula || result.applicabilityDomain || result.inCatalog !== undefined || result.predictionCategory) && (
                <div className="flex flex-wrap items-center gap-1.5 mt-1">
                  {result.molecularFormula && (
                    <span className="text-[11px] font-mono text-cyan-300/90">
                      {result.molecularFormula}
                    </span>
                  )}
                  {result.inCatalog === false && (
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-200 border border-indigo-400/30 font-medium">
                      Not in Catalog (Direct Prediction)
                    </span>
                  )}
                  {result.predictionCategory && (
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-200 border border-sky-400/30 font-medium">
                      {result.predictionCategory}
                    </span>
                  )}
                  {result.applicabilityDomain?.isEvaluable === false ? (
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-500/20 text-slate-200 border border-slate-400/35 font-medium">
                      {result.chemicalDomainClass || 'Unsupported Class (Non-Organic / Minimal-Atom)'}
                    </span>
                  ) : (
                    result.applicabilityDomain?.isUnseenCompound && (
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-200 border border-cyan-400/30 font-medium">
                        New / Unseen Organic Compound
                      </span>
                    )
                  )}
                </div>
              )}
            </div>

            <div className="md:col-span-4 md:px-6 min-w-0">
              <div className={`text-[11px] font-medium ${isDark ? 'text-slate-300/75' : 'text-slate-500'}`}>
                Standardized Canonical SMILES
              </div>
              <div
                className={`mt-0.5 font-mono text-sm sm:text-[15px] font-medium overflow-x-auto whitespace-nowrap ${isDark ? 'text-white' : 'text-slate-800'}`}
                title={result.smiles}
              >
                {result.smiles}
              </div>
            </div>

            <div className="md:col-span-3 md:pl-5 flex flex-col items-start md:items-end justify-center gap-1.5">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/22 text-emerald-300 border border-emerald-400/45">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />
                Analysis Complete
              </span>
              <div className={`inline-flex items-center gap-1.5 text-xs ${isDark ? 'text-slate-300/80' : 'text-slate-600'}`}>
                <Clock className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                <span>{result.analyzedAt}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Overall Toxicity Alert Banner */}
        <div
          className={`relative overflow-hidden rounded-2xl border px-5 py-3.5 flex items-center justify-between gap-4 backdrop-blur-md ${isDark ? bannerConfig.wrap : 'bg-slate-100 border-slate-300'}`}
        >
          <div className="flex items-center gap-4 min-w-0">
            <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${bannerConfig.iconWrap}`}>
              {bannerConfig.icon}
            </div>
            <div className="min-w-0">
              <div className={`text-base sm:text-xl font-extrabold tracking-tight ${isDark ? 'text-white' : 'text-slate-900'}`}>
                Summary:{' '}
                <span className={`uppercase ${bannerConfig.highlight}`}>
                  {result.overallBannerText}
                </span>
              </div>
              <p className={`text-xs mt-0.5 ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
                {result.overallSubtext || 'Endpoint-level computational screening summary'}
              </p>
            </div>
          </div>

          <svg viewBox="0 0 220 46" fill="none" className="hidden sm:block w-52 h-10 opacity-75 shrink-0" aria-hidden="true">
            <path
              d="M2 24 H115 L127 24 L136 14 L144 36 L154 6 L163 34 L170 22 H218"
              stroke={bannerConfig.waveStroke}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>

        {/* Structural Hazard & Scope Notices (e.g., strong mineral acid corrosivity, metal/inorganic warnings) */}
        {result.hazardNotices && result.hazardNotices.length > 0 && (
          <div className="space-y-2.5">
            {result.hazardNotices.map((notice, idx) => {
              const isSevere =
                notice.category === 'corrosivity_scope_warning' ||
                notice.category === 'metal_scope_warning';
              return (
                <div
                  key={`${notice.category}-${idx}`}
                  className={`rounded-2xl border px-4 py-3 flex items-start gap-3 text-xs backdrop-blur-md ${
                    isSevere
                      ? 'border-rose-400/45 bg-rose-950/35 text-rose-100'
                      : 'border-sky-400/35 bg-sky-950/30 text-sky-100'
                  }`}
                >
                  <ShieldAlert
                    className={`w-4 h-4 shrink-0 mt-0.5 ${isSevere ? 'text-rose-400' : 'text-sky-400'}`}
                  />
                  <div className="space-y-0.5">
                    <div className="font-semibold">{notice.title}</div>
                    <p className={isSevere ? 'text-rose-200/90' : 'text-sky-200/90'}>
                      {notice.message}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* All 8 Endpoints Displayed Separately (7 Organ Endpoints + Ames Mutagenicity) */}
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {allEndpoints.map((ep) => {
            const isUncertain = Boolean(result.applicabilityDomain?.isUncertain);
            const isOutOfDomainOrganic =
              result.applicabilityDomain?.domainStatus === 'Out-of-Domain' &&
              Boolean(result.applicabilityDomain?.isEvaluable ?? true);
            const vis = getEndpointVisuals(ep, isUncertain, isOutOfDomainOrganic);
            const rawOrgan = ep.organHeading ? formatOrganLabel(ep.organHeading) : DEFAULT_ORGAN_LABELS[ep.id];

            return (
              <div
                key={ep.id}
                className="rounded-2xl border border-sky-400/30 bg-gradient-to-br from-[#0e2048]/85 via-[#091634]/90 to-[#060f26]/95 backdrop-blur-xl p-4 flex flex-col justify-between gap-3 shadow-[inset_0_1px_0_rgba(255,255,255,0.08),0_12px_30px_-10px_rgba(0,0,0,0.8)] hover:border-cyan-400/50 transition-all"
              >
                <div className="flex items-center gap-2.5">
                  <OrganIllustration id={ep.id} />
                  <div className="min-w-0 flex-1">
                    <h3 className={`text-[15px] xl:text-[15.5px] font-bold leading-snug break-words ${isDark ? 'text-white' : 'text-slate-900'}`}>
                      {ep.name}
                    </h3>
                    <p className={`text-[12px] font-medium mt-0.5 leading-snug break-words ${isDark ? 'text-cyan-300' : 'text-sky-700'}`}>
                      ({rawOrgan})
                    </p>
                  </div>
                </div>

                <div className="flex flex-col items-center gap-1 pt-0.5">
                  <span className={vis.badgeClass}>
                    {vis.icon}
                    <span>{vis.label}</span>
                  </span>
                  <span className={`text-[22px] sm:text-[24px] font-bold tracking-tight leading-none mt-1 ${isDark ? 'text-white' : 'text-slate-900'}`}>
                    {ep.scoreValid && ep.percentage !== null ? `${ep.percentage}%` : 'N/A'}
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-slate-400 text-center">
                    {ep.scoreValid
                      ? `${ep.scoreIsCalibrated ? 'Calibrated Score' : 'Model Score'}${
                          ep.decisionThresholdPercent != null ? ` (Th ${ep.decisionThresholdPercent}%)` : ''
                        }`
                      : 'Outside Model Domain'}
                  </span>
                </div>

                <div className="w-full h-2 rounded-full overflow-hidden bg-[#040a1a]/90">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${vis.barClass}`}
                    style={{
                      width: ep.scoreValid && ep.percentage !== null
                        ? `${Math.min(100, Math.max(4, ep.percentage))}%`
                        : '0%',
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        {/* Separate Corrosivity Model Section (Independent of Organ-Specific Toxicities) */}
        {result.corrosivityPrediction && (() => {
          const corr = result.corrosivityPrediction;
          const corrIsOutOrganic = corr.domainStatus === 'Out-of-Domain' && corr.scoreValid;
          const corrIsUncertain = corr.domainStatus !== 'In-Domain';
          const vis = getEndpointVisuals(corr, corrIsUncertain, corrIsOutOrganic);
          return (
            <div className="rounded-2xl border border-sky-400/30 bg-[#081634]/85 backdrop-blur-xl p-4 sm:p-5 space-y-2.5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className={`text-base sm:text-lg font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
                      Skin Corrosion (GHS)
                    </h3>
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-200 border border-sky-400/30">
                      Separate Model · EU CLP / REACH Dataset
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">
                    {corr.interpretationNote ||
                      'Models organic dermal corrosion separately from organ-specific toxicity endpoints.'}
                  </p>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <span className={vis.badgeClass}>
                    {vis.icon}
                    <span>{vis.label}</span>
                  </span>
                  <span className={`text-xl font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
                    {corr.scoreValid && corr.percentage !== null ? `${corr.percentage}%` : 'N/A'}
                  </span>
                </div>
              </div>
              {corr.warning && (
                <p className="text-xs text-amber-200/90 border-t border-sky-400/15 pt-2">
                  {corr.domainStatus}
                  {corr.closestTrainingSimilarity !== null && corr.closestTrainingSimilarity !== undefined
                    ? ` (Max similarity ${(corr.closestTrainingSimilarity * 100).toFixed(1)}%): `
                    : ': '}
                  {corr.warning}
                </p>
              )}
            </div>
          );
        })()}

        {/* Dose Thresholds (LD50 / NOAEL), Margin of Exposure & Concentration/pH Assessment */}
        {result.doseExposureAssessment && (() => {
          const de = result.doseExposureAssessment;
          const expStatus = de.exposureAssessment.status;
          const isExpSevere =
            expStatus.includes('Critical') || expStatus.includes('High Dose');
          const isExpModerate =
            expStatus.includes('Elevated') || expStatus.includes('Moderate');
          const isExpLow = expStatus.includes('Low Exposure');
          const expBadgeClass = isExpSevere
            ? 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-rose-500/20 border border-rose-400/45 text-rose-200'
            : isExpModerate
              ? 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/20 border border-amber-400/45 text-amber-200'
              : isExpLow
                ? 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 border border-emerald-400/45 text-emerald-200'
                : 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-slate-500/20 border border-slate-400/35 text-slate-200';

          const concStatus = de.concentrationPhAssessment.status;
          const isConcSevere = concStatus.includes('Corrosive');
          const isConcWarn = concStatus.includes('Irritant');
          const concBadgeClass = isConcSevere
            ? 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-rose-500/20 border border-rose-400/45 text-rose-200'
            : isConcWarn
              ? 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-500/20 border border-amber-400/45 text-amber-200'
              : 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 border border-emerald-400/45 text-emerald-200';

          return (
            <div className="rounded-2xl border border-sky-400/30 bg-[#081634]/85 backdrop-blur-xl p-4 sm:p-5 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className={`text-base sm:text-lg font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
                      Dose, Margin of Exposure &amp; Concentration Assessment
                    </h3>
                    <span className="text-[11px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-200 border border-cyan-400/30">
                      LD50 (Zhu) · NOAEL (EFSA + ToxRefDB) · GHS pH/Dilution
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Separates intrinsic molecular hazard from dose-level oral potency and solution concentration/pH context.
                  </p>
                </div>
                <span className={expBadgeClass}>{expStatus}</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                {/* Quantitative Oral Dose Models */}
                <div className="rounded-xl border border-sky-400/20 bg-[#0b1939]/75 p-3.5 space-y-2.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                    Quantitative Oral Dose Models
                  </div>
                  {de.isEvaluable && de.ld50 && de.noael ? (
                    <div className="space-y-2 text-xs">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-slate-400">Predicted Acute Oral LD50:</span>
                          <div className="font-bold text-sm text-white">
                            {de.ld50.predictedLd50MgKg.toLocaleString()} mg/kg
                            <span className="ml-1.5 font-normal text-[11px] text-slate-400">
                              (±1σ: {de.ld50.uncertaintyIntervalMgKg[0].toLocaleString()}–{de.ld50.uncertaintyIntervalMgKg[1].toLocaleString()})
                            </span>
                          </div>
                          <div className="text-[11px] text-sky-200/85">{de.ld50.ghsLabel}</div>
                        </div>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-500/15 border border-blue-400/30 text-sky-200 shrink-0">
                          {de.ld50.domain.domainStatus}
                        </span>
                      </div>

                      <div className="border-t border-sky-400/15 pt-2 flex items-start justify-between gap-2">
                        <div>
                          <span className="text-slate-400">Predicted Repeated-Dose Oral NOAEL:</span>
                          <div className="font-bold text-sm text-white">
                            {de.noael.predictedNoaelMgKgDay} mg/kg/day
                            <span className="ml-1.5 font-normal text-[11px] text-slate-400">
                              (±1σ: {de.noael.uncertaintyIntervalMgKgDay[0]}–{de.noael.uncertaintyIntervalMgKgDay[1]})
                            </span>
                          </div>
                          <div className="text-[11px] text-sky-200/85">
                            Est. screening daily limit (UF=100, {de.bodyWeightKg} kg):{' '}
                            <strong className="text-white">
                              {de.noael.estimatedScreeningDailyLimitMgDay} mg/day
                            </strong>
                          </div>
                        </div>
                        <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-500/15 border border-blue-400/30 text-sky-200 shrink-0">
                          {de.noael.domain.domainStatus}
                        </span>
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-300">{de.exposureAssessment.summary}</p>
                  )}
                </div>

                {/* Exposure Margin & Concentration/pH */}
                <div className="rounded-xl border border-sky-400/20 bg-[#0b1939]/75 p-3.5 space-y-2.5 text-xs">
                  <div className="text-xs font-semibold uppercase tracking-wider text-cyan-300">
                    Exposure &amp; Dilution Context
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <span className="text-slate-400">
                        Dose Margin ({de.exposureRoute}
                        {de.doseMgPerDay !== null ? `, ${de.doseMgPerDay} mg/day` : ''}):
                      </span>
                      {de.exposureAssessment.marginOfExposureNoael !== null && (
                        <span className="font-mono font-semibold text-white">
                          MoE = {de.exposureAssessment.marginOfExposureNoael}x NOAEL
                        </span>
                      )}
                    </div>
                    <p className="text-slate-200/90">{de.exposureAssessment.summary}</p>
                    {de.exposureAssessment.routeWarning && (
                      <p className="text-[11px] text-amber-300">{de.exposureAssessment.routeWarning}</p>
                    )}
                  </div>

                  <div className="border-t border-sky-400/15 pt-2 space-y-1">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <span className="text-slate-400">Concentration / pH Status:</span>
                      <span className={concBadgeClass}>{de.concentrationPhAssessment.status}</span>
                    </div>
                    {de.concentrationPhAssessment.provided && (
                      <div className="text-[11px] text-sky-200/90 flex flex-wrap gap-x-3">
                        {de.concentrationPhAssessment.concentrationPercent !== null &&
                          de.concentrationPhAssessment.concentrationPercent !== undefined && (
                            <span>Concentration: {de.concentrationPhAssessment.concentrationPercent}% w/w</span>
                          )}
                        {de.concentrationPhAssessment.effectivePh !== null &&
                          de.concentrationPhAssessment.effectivePh !== undefined && (
                            <span>
                              pH: {de.concentrationPhAssessment.effectivePh} (
                              {de.concentrationPhAssessment.phSource === 'user_measured' ? 'measured' : 'estimated'})
                            </span>
                          )}
                      </div>
                    )}
                    <p className="text-slate-300/90">{de.concentrationPhAssessment.summary}</p>
                  </div>
                </div>
              </div>
            </div>
          );
        })()}

        {/* Applicability Domain Warning */}
        {result.applicabilityDomain?.warning && (
          <div className="rounded-2xl border border-amber-400/35 bg-amber-950/35 backdrop-blur-md px-4 py-3 flex items-start gap-3 text-xs text-amber-200">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <div className="space-y-0.5">
              <div className="font-semibold text-amber-100">
                {result.applicabilityDomain.domainStatus}
                {result.applicabilityDomain.closestTrainingSimilarity !== null && (
                  <span className="ml-2 font-normal text-amber-300/85">
                    (Max training Tanimoto similarity:{' '}
                    {(result.applicabilityDomain.closestTrainingSimilarity * 100).toFixed(1)}%)
                  </span>
                )}
              </div>
              <p className="text-amber-200/85">{result.applicabilityDomain.warning}</p>
            </div>
          </div>
        )}

        {/* Scope & Limitations Footer */}
        <div className="rounded-2xl border border-sky-400/20 bg-[#07132c]/80 backdrop-blur-md px-4 py-3 flex items-start gap-3 text-xs text-slate-300/85">
          <div className="w-5 h-5 rounded-full bg-sky-500/20 border border-sky-400/40 text-cyan-300 flex items-center justify-center shrink-0 mt-0.5">
            <Info className="w-3.5 h-3.5" />
          </div>
          <div className="space-y-1">
            <p>
              {result.interpretationNote ||
                'Predictions are computational estimates from scaffold-CV calibrated QSAR models, not confirmed clinical toxicity or overall safety.'}
            </p>
            <p className="text-slate-400">
              Remaining limitations: acute inhalation LC50, tissue metabolism/pharmacokinetics, and clinical bioavailability are not modeled; LD50/NOAEL intervals reflect statistical uncertainty (±1σ CV RMSE) and screening MoE assumes oral absorption.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
