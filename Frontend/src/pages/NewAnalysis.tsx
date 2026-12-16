import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Code2,
  FlaskConical,
  Info,
  Loader2,
  Search,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import { searchCompounds, type CompoundSearchItem } from '../api/toipApi';
import type { ExposureContextInput } from '../types';

export interface AmbiguousCompoundChoice {
  compound_name: string;
  molecular_formula?: string | null;
  smiles: string;
  iupac_name?: string | null;
}

interface NewAnalysisProps {
  onAnalyze: (
    query: string,
    mode: 'name' | 'smiles',
    compoundName?: string,
    iupacName?: string | null,
    exposureContext?: ExposureContextInput
  ) => void;
  isDark: boolean;
  notice?: string | null;
  error?: string | null;
  isLoading?: boolean;
  stageIndex?: number | null;
  ambiguousChoices?: AmbiguousCompoundChoice[];
}

const PROCESSING_STEPS = [
  'Identifying Chemical Structure',
  'Validating & Standardizing Molecule',
  'Generating Descriptors & Fingerprints',
  'Running ML Models & Applicability Domain Check',
  'Analysis Complete',
];

export const NewAnalysis: React.FC<NewAnalysisProps> = ({
  onAnalyze,
  isDark,
  notice,
  error,
  isLoading = false,
  stageIndex = null,
  ambiguousChoices = [],
}) => {
  const [mode, setMode] = useState<'name' | 'smiles'>('name');
  const [query, setQuery] = useState('');
  const [catalogSuggestions, setCatalogSuggestions] = useState<CompoundSearchItem[]>([]);
  const [isSearchingCatalog, setIsSearchingCatalog] = useState(false);
  const [showExposurePanel, setShowExposurePanel] = useState(false);
  const [doseMgPerDay, setDoseMgPerDay] = useState('');
  const [bodyWeightKg, setBodyWeightKg] = useState('70');
  const [exposureRoute, setExposureRoute] = useState<'oral' | 'dermal' | 'inhalation'>('oral');
  const [concentrationPercent, setConcentrationPercent] = useState('');
  const [solutionPh, setSolutionPh] = useState('');

  const buildExposureContext = (): ExposureContextInput | undefined => {
    const parseOpt = (raw: string): number | null => {
      const t = raw.trim();
      if (!t) return null;
      const n = Number(t);
      return Number.isFinite(n) ? n : null;
    };
    const dose = parseOpt(doseMgPerDay);
    const bw = parseOpt(bodyWeightKg);
    const conc = parseOpt(concentrationPercent);
    const phVal = parseOpt(solutionPh);
    if (dose === null && conc === null && phVal === null && exposureRoute === 'oral' && (bw === null || bw === 70)) {
      return undefined;
    }
    return {
      doseMgPerDay: dose,
      bodyWeightKg: bw ?? 70,
      exposureRoute,
      concentrationPercent: conc,
      ph: phVal,
    };
  };

  useEffect(() => {
    const trimmed = query.trim();
    if (mode !== 'name' || isLoading || trimmed.length < 2) {
      return;
    }

    let cancelled = false;
    const timer = window.setTimeout(async () => {
      setIsSearchingCatalog(true);
      try {
        const res = await searchCompounds(trimmed, 5);
        if (!cancelled) {
          setCatalogSuggestions(res.results || []);
        }
      } catch {
        if (!cancelled) {
          setCatalogSuggestions([]);
        }
      } finally {
        if (!cancelled) {
          setIsSearchingCatalog(false);
        }
      }
    }, 250);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query, mode, isLoading]);

  const showCatalogSuggestions =
    mode === 'name' &&
    !isLoading &&
    ambiguousChoices.length === 0 &&
    query.trim().length >= 2 &&
    (isSearchingCatalog || catalogSuggestions.length > 0);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (isLoading) return;
    const input = query.trim();
    if (!input) return;
    setCatalogSuggestions([]);
    onAnalyze(input, mode, undefined, undefined, buildExposureContext());
  };

  return (
    <div className="space-y-6 pb-8">
      {/* Header */}
      <div>
        <h1
          className={`text-2xl sm:text-[30px] font-bold tracking-tight ${
            isDark ? 'text-white' : 'text-slate-900'
          }`}
        >
          New Molecular Analysis
        </h1>
        <p className={`mt-1.5 text-sm ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
          Search the catalog, resolve any compound name, or enter any valid SMILES directly for ML prediction.
        </p>
      </div>

      {/* Main Two-Column Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Controls */}
        <div className="lg:col-span-7 space-y-5">
          {/* Segmented Mode Switch */}
          <div
            className={`grid grid-cols-2 rounded-xl p-1 border ${
              isDark
                ? 'bg-[#09152f]/90 border-blue-400/20'
                : 'bg-slate-100 border-blue-200'
            }`}
          >
            <button
              type="button"
              onClick={() => {
                setMode('name');
                setCatalogSuggestions([]);
              }}
              disabled={isLoading}
              className={`flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg text-xs sm:text-sm font-semibold transition-all cursor-pointer disabled:cursor-not-allowed ${
                mode === 'name'
                  ? 'toip-primary-btn text-white'
                  : isDark
                    ? 'text-slate-300 hover:text-white'
                    : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Search className="w-4 h-4" />
              <span>Chemical Name</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setMode('smiles');
                setCatalogSuggestions([]);
              }}
              disabled={isLoading}
              className={`flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg text-xs sm:text-sm font-semibold transition-all cursor-pointer disabled:cursor-not-allowed ${
                mode === 'smiles'
                  ? 'toip-primary-btn text-white'
                  : isDark
                    ? 'text-slate-300 hover:text-white'
                    : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Code2 className="w-4 h-4" />
              <span>SMILES Input</span>
            </button>
          </div>

          {/* Input Box */}
          <div className="space-y-2">
            <form onSubmit={handleSubmit} className="relative flex items-center">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={isLoading}
                placeholder={
                  mode === 'name'
                    ? 'e.g., Aspirin, Oseltamivir, Remdesivir...'
                    : 'e.g., CC(=O)Oc1ccccc1C(=O)O (any valid SMILES)'
                }
                className={`w-full rounded-xl pl-4 pr-14 py-3.5 text-sm border focus:outline-none focus:ring-2 focus:ring-blue-500/60 transition-all disabled:opacity-60 ${
                  mode === 'smiles' ? 'font-mono text-xs sm:text-sm' : ''
                } ${
                  isDark
                    ? 'bg-[#0b1733]/85 border-blue-400/20 text-white placeholder:text-slate-400'
                    : 'bg-white border-blue-200 text-slate-900 placeholder:text-slate-400'
                }`}
              />
              <button
                type="submit"
                disabled={!query.trim() || isLoading}
                aria-label="Analyze compound"
                className="toip-primary-btn absolute right-1.5 w-10 h-10 rounded-lg flex items-center justify-center text-white cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Search className="w-4 h-4" />
                )}
              </button>
            </form>

            <p className={`text-[11px] ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
              {mode === 'name'
                ? 'Searches the local catalog first, then resolves new compounds via PubChem. Catalog membership is optional.'
                : 'Direct ML prediction mode: enter any valid SMILES string—no catalog entry required.'}
            </p>

            {/* Quick Test Examples */}
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <span className={`text-[11px] font-medium ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                Quick examples:
              </span>
              {(mode === 'name'
                ? [
                    { label: 'Aspirin (Catalog)', value: 'Aspirin' },
                    { label: 'Amoxicillin (New Organic)', value: 'Amoxicillin' },
                    { label: 'Paracetamol (New Organic)', value: 'Paracetamol' },
                    { label: 'Remdesivir (Unfamiliar Organic)', value: 'Remdesivir' },
                    { label: 'Water (Inorganic)', value: 'Water' },
                    { label: 'Sulfuric acid (Corrosive)', value: 'Sulfuric acid' },
                  ]
                : [
                    { label: 'Sitagliptin (New Organic)', value: 'Fc1cc(F)c(C[C@@H](N)CC(=O)N2CCn3c(nnc3C(F)(F)F)C2)cc1F' },
                    { label: 'Novel Oxadiazole (Out-of-Domain)', value: 'FC(F)(F)c1ccc(-c2noc(-c3ccncc3)n2)cc1' },
                    { label: 'Water (O)', value: 'O' },
                    { label: 'Sulfuric acid', value: 'OS(=O)(=O)O' },
                  ]
              ).map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  disabled={isLoading}
                  onClick={() => {
                    setQuery(ex.value);
                    setCatalogSuggestions([]);
                  }}
                  className={`text-[11px] px-2.5 py-1 rounded-lg border transition-colors cursor-pointer disabled:opacity-50 ${
                    isDark
                      ? 'bg-[#0b1733]/75 border-blue-400/20 text-sky-200 hover:border-cyan-400/45 hover:bg-blue-500/15'
                      : 'bg-slate-100 border-slate-200 text-slate-700 hover:bg-blue-50'
                  }`}
                >
                  {ex.label}
                </button>
              ))}
            </div>

            {/* Optional Dose, Route, Concentration & pH Context */}
            <div className="pt-2">
              <button
                type="button"
                disabled={isLoading}
                onClick={() => setShowExposurePanel((prev) => !prev)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl border text-xs font-medium transition-colors cursor-pointer ${
                  isDark
                    ? 'bg-[#09152f]/80 border-blue-400/20 text-sky-200 hover:border-cyan-400/40'
                    : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-blue-50/70'
                }`}
              >
                <span className="flex items-center gap-2">
                  <SlidersHorizontal className="w-3.5 h-3.5 text-cyan-400" />
                  <span>Dose, Route, Concentration &amp; pH Context (Optional)</span>
                  {(doseMgPerDay.trim() || concentrationPercent.trim() || solutionPh.trim()) && (
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-200 border border-cyan-400/35">
                      Active
                    </span>
                  )}
                </span>
                {showExposurePanel ? (
                  <ChevronUp className="w-4 h-4 text-slate-400" />
                ) : (
                  <ChevronDown className="w-4 h-4 text-slate-400" />
                )}
              </button>

              {showExposurePanel && (
                <div
                  className={`mt-2 rounded-2xl border p-4 space-y-3 ${
                    isDark
                      ? 'bg-[#08142e]/85 border-blue-400/20'
                      : 'bg-slate-50/90 border-slate-200'
                  }`}
                >
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    <label className="space-y-1 text-[11px]">
                      <span className={isDark ? 'text-slate-300 font-medium' : 'text-slate-700 font-medium'}>
                        Daily Dose (mg/day)
                      </span>
                      <input
                        type="number"
                        min="0"
                        step="any"
                        value={doseMgPerDay}
                        onChange={(e) => setDoseMgPerDay(e.target.value)}
                        placeholder="e.g., 15 or 3000"
                        className={`w-full rounded-lg px-2.5 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-500/50 ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/25 text-white placeholder:text-slate-500'
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </label>

                    <label className="space-y-1 text-[11px]">
                      <span className={isDark ? 'text-slate-300 font-medium' : 'text-slate-700 font-medium'}>
                        Body Weight (kg)
                      </span>
                      <input
                        type="number"
                        min="1"
                        step="any"
                        value={bodyWeightKg}
                        onChange={(e) => setBodyWeightKg(e.target.value)}
                        placeholder="70"
                        className={`w-full rounded-lg px-2.5 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-500/50 ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/25 text-white placeholder:text-slate-500'
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </label>

                    <label className="space-y-1 text-[11px]">
                      <span className={isDark ? 'text-slate-300 font-medium' : 'text-slate-700 font-medium'}>
                        Exposure Route
                      </span>
                      <select
                        value={exposureRoute}
                        onChange={(e) => setExposureRoute(e.target.value as 'oral' | 'dermal' | 'inhalation')}
                        className={`w-full rounded-lg px-2.5 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-500/50 ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/25 text-white'
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      >
                        <option value="oral">Oral (Dietary / Drug)</option>
                        <option value="dermal">Dermal (Skin Contact)</option>
                        <option value="inhalation">Inhalation</option>
                      </select>
                    </label>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <label className="space-y-1 text-[11px]">
                      <span className={isDark ? 'text-slate-300 font-medium' : 'text-slate-700 font-medium'}>
                        Solution Concentration (% w/w)
                      </span>
                      <input
                        type="number"
                        min="0"
                        max="100"
                        step="any"
                        value={concentrationPercent}
                        onChange={(e) => setConcentrationPercent(e.target.value)}
                        placeholder="e.g., 98 or 0.001"
                        className={`w-full rounded-lg px-2.5 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-500/50 ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/25 text-white placeholder:text-slate-500'
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </label>

                    <label className="space-y-1 text-[11px]">
                      <span className={isDark ? 'text-slate-300 font-medium' : 'text-slate-700 font-medium'}>
                        Measured Solution pH (0–14, optional)
                      </span>
                      <input
                        type="number"
                        min="0"
                        max="14"
                        step="any"
                        value={solutionPh}
                        onChange={(e) => setSolutionPh(e.target.value)}
                        placeholder="Auto-estimated if blank"
                        className={`w-full rounded-lg px-2.5 py-1.5 text-xs border focus:outline-none focus:ring-2 focus:ring-blue-500/50 ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/25 text-white placeholder:text-slate-500'
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                      />
                    </label>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                    <span className="text-[10px] text-slate-400">Presets:</span>
                    {[
                      { label: 'Vitamin (15 mg/day)', dose: '15', conc: '', ph: '', route: 'oral' as const },
                      { label: 'High Dose (3000 mg/day)', dose: '3000', conc: '', ph: '', route: 'oral' as const },
                      { label: 'Concentrated (98%)', dose: '', conc: '98', ph: '', route: 'dermal' as const },
                      { label: 'Heavily Diluted (0.001%)', dose: '', conc: '0.001', ph: '', route: 'dermal' as const },
                      { label: 'Clear', dose: '', conc: '', ph: '', route: 'oral' as const },
                    ].map((preset) => (
                      <button
                        key={preset.label}
                        type="button"
                        onClick={() => {
                          setDoseMgPerDay(preset.dose);
                          setConcentrationPercent(preset.conc);
                          setSolutionPh(preset.ph);
                          setExposureRoute(preset.route);
                        }}
                        className={`text-[10px] px-2 py-0.5 rounded-md border cursor-pointer ${
                          isDark
                            ? 'bg-[#0b1733] border-blue-400/20 text-sky-200 hover:border-cyan-400/40'
                            : 'bg-white border-slate-200 text-slate-700 hover:bg-blue-50'
                        }`}
                      >
                        {preset.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Optional Catalog Search Suggestions (Chemical Name mode) */}
          {showCatalogSuggestions && (
            <div className="toip-card rounded-2xl overflow-hidden border-blue-400/25">
              <div className="px-4 py-2 text-[11px] font-semibold uppercase tracking-wider text-cyan-300/90 border-b border-blue-400/15 flex items-center justify-between">
                <span>Catalog Matches (Optional Shortcut)</span>
                {isSearchingCatalog && <Loader2 className="w-3.5 h-3.5 animate-spin text-cyan-400" />}
              </div>
              <div className="divide-y divide-blue-400/10 max-h-56 overflow-y-auto">
                {catalogSuggestions.map((item) => (
                  <button
                    key={`${item.source_id}-${item.smiles}`}
                    type="button"
                    onClick={() => {
                      setCatalogSuggestions([]);
                      onAnalyze(item.smiles, 'smiles', item.compound_name, undefined, buildExposureContext());
                    }}
                    className="w-full text-left px-4 py-2.5 flex items-center justify-between gap-3 hover:bg-blue-500/15 transition-colors cursor-pointer"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs sm:text-sm font-semibold text-white truncate">
                          {item.compound_name}
                        </span>
                        {item.cas_number && (
                          <span className="text-[11px] font-mono text-slate-400 shrink-0">
                            CAS {item.cas_number}
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] font-mono text-cyan-300/80 truncate mt-0.5">
                        {item.smiles}
                      </div>
                    </div>
                    <ArrowRight className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Processing Sequence */}
          {isLoading && stageIndex !== null && (
            <div className="toip-card rounded-2xl p-4 space-y-2.5 border-blue-400/25">
              {PROCESSING_STEPS.map((label, idx) => {
                const isDone = idx < stageIndex;
                const isActive = idx === stageIndex;
                return (
                  <div key={label} className="flex items-center gap-3 text-xs sm:text-sm">
                    {isDone ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : isActive ? (
                      <Loader2 className="w-4 h-4 text-cyan-400 animate-spin shrink-0" />
                    ) : (
                      <span className="w-4 h-4 rounded-full border border-slate-600/70 shrink-0" />
                    )}
                    <span
                      className={
                        isDone
                          ? 'text-emerald-300 font-medium'
                          : isActive
                            ? 'text-white font-semibold'
                            : 'text-slate-500'
                      }
                    >
                      {label}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {/* Ambiguous Compound Confirmation */}
          {ambiguousChoices.length > 0 && !isLoading && (
            <div className="toip-card rounded-2xl overflow-hidden border-blue-400/25 divide-y divide-blue-400/10">
              {ambiguousChoices.map((choice) => (
                <button
                  key={`${choice.compound_name}-${choice.smiles}`}
                  type="button"
                  onClick={() =>
                    onAnalyze(
                      choice.smiles,
                      'smiles',
                      choice.compound_name,
                      choice.iupac_name,
                      buildExposureContext()
                    )
                  }
                  className="w-full text-left px-4 py-3 flex items-center justify-between gap-3 hover:bg-blue-500/15 transition-colors cursor-pointer"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-white truncate">
                        {choice.compound_name}
                      </span>
                      {choice.molecular_formula && (
                        <span className="text-xs font-mono text-cyan-300 shrink-0">
                          {choice.molecular_formula}
                        </span>
                      )}
                    </div>
                    <div className="text-xs font-mono text-slate-400 truncate mt-0.5">
                      {choice.smiles}
                    </div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-sky-400 shrink-0" />
                </button>
              ))}
            </div>
          )}

          {/* Error Banner */}
          {error && !isLoading && (
            <div className="toip-card rounded-xl px-4 py-3 flex items-center justify-between gap-3 text-xs text-rose-200 border-rose-400/35 bg-rose-950/30">
              <div className="flex items-center gap-3 min-w-0">
                <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                <span>{error}</span>
              </div>
              {mode === 'name' && (
                <button
                  type="button"
                  onClick={() => {
                    setMode('smiles');
                    setQuery('');
                    setCatalogSuggestions([]);
                  }}
                  className="shrink-0 px-3 py-1.5 rounded-lg bg-blue-500/20 border border-blue-400/35 text-sky-200 hover:bg-blue-500/30 cursor-pointer font-medium"
                >
                  Provide SMILES
                </button>
              )}
            </div>
          )}

          {notice && !error && !isLoading && (
            <div className="toip-card rounded-xl px-4 py-3 flex items-center gap-3 text-xs text-sky-200 border-sky-400/30">
              <Info className="w-4 h-4 text-sky-400 shrink-0" />
              <span>{notice}</span>
            </div>
          )}
        </div>

        {/* Right Preview + Analyze Button */}
        <div className="lg:col-span-5 space-y-4">
          <div className="toip-card rounded-2xl p-6 h-60 sm:h-64 flex flex-col items-center justify-center text-center gap-3.5">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-blue-600/25 border border-cyan-400/30 flex items-center justify-center shadow-[0_0_24px_rgba(56,189,248,0.18)]">
              <FlaskConical className="w-7 h-7 text-cyan-300" />
            </div>
            <div className="space-y-1.5 max-w-xs">
              <p className={`text-sm font-semibold break-all ${isDark ? 'text-white' : 'text-slate-800'}`}>
                {query.trim() ? query.trim() : 'AI Toxicity Screening'}
              </p>
              <p className={`text-xs leading-relaxed ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
                {query.trim()
                  ? `Ready to analyze ${mode === 'smiles' ? 'molecular SMILES directly' : 'compound'} across 7 organ endpoints + Ames mutagenicity.`
                  : 'Enter any chemical name or SMILES string (catalog membership not required) to run live ML toxicity prediction.'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => handleSubmit()}
            disabled={!query.trim() || isLoading}
            className="toip-primary-btn w-full py-3.5 px-6 rounded-xl text-sm sm:text-[15px] font-semibold text-white flex items-center justify-center gap-2.5 cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{PROCESSING_STEPS[stageIndex ?? 0]}...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Analyze Compound</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
