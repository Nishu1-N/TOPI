import { useCallback, useEffect, useState } from 'react';
import type { CompoundAnalysis, ExposureContextInput, PageId } from './types';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { Dashboard } from './pages/Dashboard';
import { NewAnalysis } from './pages/NewAnalysis';
import { PredictionResults } from './pages/PredictionResults';
import { PredictionHistory } from './pages/PredictionHistory';
import { About } from './pages/About';
import {
  clearHistory,
  fetchHistory,
  identifyCompounds,
  mapHistoryRowsToAnalyses,
  mapToipResponseToAnalysis,
  predictToip,
  searchCompounds,
} from './api/toipApi';

export function App() {
  const [activePage, setActivePage] = useState<PageId>('dashboard');
  const [history, setHistory] = useState<CompoundAnalysis[]>([]);
  const [activeResult, setActiveResult] = useState<CompoundAnalysis | null>(null);
  const [analysisNotice, setAnalysisNotice] = useState<string | null>(null);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [analysisStageIndex, setAnalysisStageIndex] = useState<number | null>(null);
  const [ambiguousChoices, setAmbiguousChoices] = useState<
    Array<{ compound_name: string; molecular_formula?: string | null; smiles: string; iupac_name?: string | null }>
  >([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isClearingHistory, setIsClearingHistory] = useState(false);
  const [clearHistoryError, setClearHistoryError] = useState<string | null>(null);
  const [isDark] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);

  const loadHistory = useCallback(async () => {
    try {
      const res = await fetchHistory();
      setHistory(mapHistoryRowsToAnalyses(res.history));
    } catch {
      // Keep existing local history if backend is unreachable
    }
  }, []);

  useEffect(() => {
    let active = true;
    fetchHistory()
      .then((res) => {
        if (active) {
          setHistory(mapHistoryRowsToAnalyses(res.history));
        }
      })
      .catch(() => {
        // Keep existing local history if backend is unreachable
      });
    return () => {
      active = false;
    };
  }, []);

  const handleAnalyze = async (
    query: string,
    mode: 'name' | 'smiles',
    compoundName?: string,
    iupacName?: string | null,
    exposureContext?: ExposureContextInput
  ) => {
    setIsAnalyzing(true);
    setAnalysisError(null);
    setAnalysisNotice(null);
    setAmbiguousChoices([]);
    setAnalysisStageIndex(0);

    let stageTimer1: number | undefined;
    let stageTimer2: number | undefined;

    try {
      let targetSmiles = query.trim();
      let resolvedName = compoundName;
      let resolvedIupac = iupacName;

      if (mode === 'name') {
        const idRes = await identifyCompounds(targetSmiles, 6);
        if (idRes.status === 'not_found' || idRes.results.length === 0) {
          const reason = idRes.pubchem_error
            ? `${idRes.pubchem_error} You can switch to SMILES Input and analyze any structure directly.`
            : 'Chemical name could not be resolved in the catalog or PubChem. Switch to SMILES Input to analyze any structure directly.';
          setAnalysisError(reason);
          return;
        }
        if (idRes.status === 'ambiguous') {
          setAmbiguousChoices(
            idRes.results.map((item) => ({
              compound_name: item.compound_name,
              molecular_formula: item.molecular_formula,
              smiles: item.smiles,
              iupac_name: item.iupac_name,
            }))
          );
          setAnalysisError(
            `Multiple chemical structures matched "${targetSmiles}". Please select the exact compound below.`
          );
          return;
        }
        const exact =
          idRes.results.find((item) => item.is_exact_match) || idRes.results[0];
        targetSmiles = exact.smiles;
        resolvedName = exact.compound_name || undefined;
        resolvedIupac = exact.iupac_name;
      } else if (!resolvedName) {
        try {
          const reverseLookup = await searchCompounds(targetSmiles, 5);
          const exactMatch = reverseLookup.results.find(
            (item) => item.smiles.trim() === targetSmiles
          );
          if (exactMatch?.compound_name) {
            resolvedName = exactMatch.compound_name;
          }
        } catch {
          // Optional reverse lookup; direct SMILES prediction proceeds without catalog membership
        }
      }

      setAnalysisStageIndex(1);
      stageTimer1 = window.setTimeout(() => setAnalysisStageIndex(2), 350);
      stageTimer2 = window.setTimeout(() => setAnalysisStageIndex(3), 800);

      const toipResponse = await predictToip(targetSmiles, resolvedName, exposureContext);
      window.clearTimeout(stageTimer1);
      window.clearTimeout(stageTimer2);

      setAnalysisStageIndex(4);
      const analysis = mapToipResponseToAnalysis(
        toipResponse,
        resolvedName,
        resolvedIupac
      );

      setActiveResult(analysis);
      setHistory((prev) => [analysis, ...prev]);
      setActivePage('results');
      void loadHistory();
    } catch (err) {
      setAnalysisError(
        err instanceof Error
          ? err.message
          : 'Unable to complete toxicity analysis. Please verify your input and try again.'
      );
    } finally {
      if (stageTimer1 !== undefined) window.clearTimeout(stageTimer1);
      if (stageTimer2 !== undefined) window.clearTimeout(stageTimer2);
      setIsAnalyzing(false);
      setAnalysisStageIndex(null);
    }
  };

  const handleViewResult = (item: CompoundAnalysis) => {
    setActiveResult(item);
    setActivePage('results');
  };

  const handleClearHistory = async () => {
    setIsClearingHistory(true);
    setClearHistoryError(null);
    try {
      await clearHistory();
      setHistory([]);
    } catch (err) {
      setClearHistoryError(
        err instanceof Error ? err.message : 'Failed to clear prediction history.'
      );
    } finally {
      setIsClearingHistory(false);
    }
  };

  return (
    <div
      className={`h-screen w-full flex overflow-hidden ${
        isDark ? 'toip-bg text-slate-100' : 'toip-light text-slate-900'
      }`}
    >
      {/* Left Navigation Sidebar */}
      <Sidebar
        activePage={activePage}
        onNavigate={(page) => {
          setActivePage(page);
          if (page === 'history') {
            void loadHistory();
          }
        }}
        hasActiveResult={activeResult !== null}
        isDark={isDark}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      {/* Right Main Content Column */}
      <div
        className={`flex-1 flex flex-col min-w-0 h-screen overflow-y-auto relative ${
          isDark ? 'toip-bg' : 'toip-light'
        }`}
      >
        <TopBar
          isDark={isDark}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <main className="flex-1 w-full max-w-6xl mx-auto px-5 sm:px-8 pt-2 lg:pt-7">
          {activePage === 'dashboard' && (
            <Dashboard
              onStartAnalysis={() => setActivePage('new-analysis')}
              isDark={isDark}
            />
          )}

          {activePage === 'new-analysis' && (
            <NewAnalysis
              onAnalyze={handleAnalyze}
              isDark={isDark}
              notice={analysisNotice}
              error={analysisError}
              isLoading={isAnalyzing}
              stageIndex={analysisStageIndex}
              ambiguousChoices={ambiguousChoices}
            />
          )}

          {activePage === 'results' && (
            <PredictionResults
              result={activeResult}
              onStartNewAnalysis={() => setActivePage('new-analysis')}
              isDark={isDark}
            />
          )}

          {activePage === 'history' && (
            <PredictionHistory
              history={history}
              onViewResult={handleViewResult}
              onClearHistory={handleClearHistory}
              isClearing={isClearingHistory}
              clearError={clearHistoryError}
              isDark={isDark}
            />
          )}

          {activePage === 'about' && <About isDark={isDark} />}
        </main>
      </div>
    </div>
  );
}

export default App;
