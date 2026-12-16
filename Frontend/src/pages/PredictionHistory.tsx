import React, { useMemo, useState } from 'react';
import { Search, ChevronDown, ChevronLeft, ChevronRight, Trash2, Loader2 } from 'lucide-react';
import type { CompoundAnalysis } from '../types';

interface PredictionHistoryProps {
  history: CompoundAnalysis[];
  onViewResult: (item: CompoundAnalysis) => void;
  onClearHistory: () => Promise<void>;
  isClearing?: boolean;
  clearError?: string | null;
  isDark: boolean;
}

const PAGE_SIZE = 5;

export const PredictionHistory: React.FC<PredictionHistoryProps> = ({
  history,
  onViewResult,
  onClearHistory,
  isClearing = false,
  clearError,
  isDark,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [dateFilter, setDateFilter] = useState<'all' | 'today' | 'week' | 'month'>('all');
  const [page, setPage] = useState(1);
  const [confirmClear, setConfirmClear] = useState(false);
  const [dateBounds] = useState(() => {
    const now = Date.now();
    return {
      todayIso: new Date(now).toISOString().slice(0, 10),
      weekAgo: new Date(now - 7 * 86400000).toISOString().slice(0, 10),
      monthAgo: new Date(now - 30 * 86400000).toISOString().slice(0, 10),
    };
  });

  const filtered = useMemo(() => {
    return history.filter((item) => {
      const matchesQuery =
        !searchTerm.trim() ||
        item.name.toLowerCase().includes(searchTerm.trim().toLowerCase()) ||
        item.smiles.toLowerCase().includes(searchTerm.trim().toLowerCase());

      const matchesDate =
        dateFilter === 'all'
          ? true
          : dateFilter === 'today'
            ? item.isoDate === dateBounds.todayIso
            : dateFilter === 'week'
              ? item.isoDate >= dateBounds.weekAgo
              : item.isoDate >= dateBounds.monthAgo;

      return matchesQuery && matchesDate;
    });
  }, [history, searchTerm, dateFilter, dateBounds]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const paginated = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const getBadgeClasses = (level: CompoundAnalysis['overallLevel']) => {
    switch (level) {
      case 'High Risk':
        return 'bg-rose-500/90 text-white shadow-[0_0_12px_rgba(244,63,94,0.3)]';
      case 'Moderate Risk':
        return 'bg-amber-500 text-slate-950 font-semibold shadow-[0_0_12px_rgba(245,158,11,0.28)]';
      case 'Out of Domain':
        return 'bg-slate-500/80 text-white font-semibold border border-slate-300/30';
      default:
        return 'bg-emerald-500 text-slate-950 font-semibold shadow-[0_0_12px_rgba(16,185,129,0.28)]';
    }
  };

  return (
    <div className="space-y-5 pb-6">
      {/* Header */}
      <div>
        <h1
          className={`text-2xl sm:text-[28px] font-bold tracking-tight ${
            isDark ? 'text-white' : 'text-slate-900'
          }`}
        >
          Prediction History
        </h1>
        <p className={`mt-1 text-sm ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
          View your past molecular toxicity analyses.
        </p>
      </div>

      {/* Filter & Search Row */}
      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
        <div className="relative flex-1 flex items-center">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 pointer-events-none" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setPage(1);
            }}
            placeholder="Search by compound name..."
            className={`w-full rounded-xl pl-10 pr-12 py-2.5 text-sm border focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all ${
              isDark
                ? 'bg-[#0b1733]/85 border-blue-400/20 text-white placeholder:text-slate-400'
                : 'bg-white border-blue-200 text-slate-900 placeholder:text-slate-400'
            }`}
          />
          <button
            type="button"
            aria-label="Search history"
            className="toip-primary-btn absolute right-1 w-8 h-8 rounded-lg flex items-center justify-center text-white cursor-pointer"
          >
            <Search className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="relative shrink-0">
          <select
            value={dateFilter}
            onChange={(e) => {
              setDateFilter(e.target.value as 'all' | 'today' | 'week' | 'month');
              setPage(1);
            }}
            aria-label="Filter by date"
            className={`appearance-none rounded-xl pl-4 pr-10 py-2.5 text-sm border focus:outline-none focus:ring-2 focus:ring-blue-500/50 cursor-pointer ${
              isDark
                ? 'bg-[#0b1733]/85 border-blue-400/20 text-slate-200'
                : 'bg-white border-blue-200 text-slate-700'
            }`}
          >
            <option value="all">All Dates</option>
            <option value="today">Today</option>
            <option value="week">Last 7 Days</option>
            <option value="month">Last 30 Days</option>
          </select>
          <ChevronDown className="w-4 h-4 text-slate-400 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>

        {history.length > 0 && !confirmClear && (
          <button
            type="button"
            onClick={() => setConfirmClear(true)}
            disabled={isClearing}
            className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium border transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed shrink-0 ${
              isDark
                ? 'bg-rose-500/10 border-rose-400/25 text-rose-300 hover:bg-rose-500/20'
                : 'bg-rose-50 border-rose-200 text-rose-700 hover:bg-rose-100'
            }`}
          >
            <Trash2 className="w-4 h-4" />
            <span>Clear History</span>
          </button>
        )}

        {history.length > 0 && confirmClear && (
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={async () => {
                await onClearHistory();
                setConfirmClear(false);
                setPage(1);
              }}
              disabled={isClearing}
              className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2.5 text-xs sm:text-sm font-semibold bg-rose-600 hover:bg-rose-500 text-white transition-colors cursor-pointer disabled:opacity-50"
            >
              {isClearing ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Clearing...</span>
                </>
              ) : (
                <span>Confirm Clear</span>
              )}
            </button>
            <button
              type="button"
              onClick={() => setConfirmClear(false)}
              disabled={isClearing}
              className={`rounded-xl px-3 py-2.5 text-xs sm:text-sm font-medium border transition-colors cursor-pointer ${
                isDark
                  ? 'border-blue-400/20 text-slate-300 hover:bg-white/5'
                  : 'border-slate-200 text-slate-600 hover:bg-slate-100'
              }`}
            >
              Cancel
            </button>
          </div>
        )}
      </div>

      {clearError && (
        <div className="toip-card rounded-xl px-4 py-3 text-xs text-rose-200 border-rose-400/35 bg-rose-950/30">
          {clearError}
        </div>
      )}

      {/* Table Card */}
      <div className="toip-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr
                className={`border-b text-xs sm:text-[13px] font-semibold ${
                  isDark
                    ? 'border-blue-400/15 text-slate-200 bg-white/[0.02]'
                    : 'border-blue-100 text-slate-700 bg-slate-50/70'
                }`}
              >
                <th className="py-3.5 px-5">Compound</th>
                <th className="py-3.5 px-5">Date &amp; Time</th>
                <th className="py-3.5 px-5">Overall Result</th>
                <th className="py-3.5 px-5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-blue-400/10">
              {paginated.length === 0 ? (
                <tr>
                  <td
                    colSpan={4}
                    className={`py-12 text-center text-sm ${
                      isDark ? 'text-slate-400' : 'text-slate-500'
                    }`}
                  >
                    No analyses yet. Start a new molecular analysis to view your history here.
                  </td>
                </tr>
              ) : (
                paginated.map((item) => (
                  <tr
                    key={item.id}
                    className={`transition-colors ${
                      isDark ? 'hover:bg-white/[0.03]' : 'hover:bg-blue-50/50'
                    }`}
                  >
                    <td
                      className={`py-4 px-5 text-sm font-medium ${
                        isDark ? 'text-white' : 'text-slate-900'
                      }`}
                    >
                      {item.name}
                    </td>
                    <td
                      className={`py-4 px-5 text-xs sm:text-sm ${
                        isDark ? 'text-slate-300/85' : 'text-slate-600'
                      }`}
                    >
                      {item.analyzedAt}
                    </td>
                    <td className="py-4 px-5">
                      <span
                        className={`inline-flex items-center px-3 py-1 rounded-md text-xs font-semibold ${getBadgeClasses(
                          item.overallLevel
                        )}`}
                      >
                        {item.overallLevel}
                      </span>
                    </td>
                    <td className="py-4 px-5 text-right">
                      <button
                        type="button"
                        onClick={() => onViewResult(item)}
                        className="toip-primary-btn px-4 py-1.5 rounded-lg text-xs font-semibold text-white cursor-pointer"
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-end gap-1.5 pt-1">
        <button
          type="button"
          onClick={() => setPage((p) => Math.max(1, p - 1))}
          disabled={safePage <= 1}
          aria-label="Previous page"
          className={`w-8 h-8 rounded-lg flex items-center justify-center border transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed ${
            isDark
              ? 'bg-[#0b1733]/80 border-blue-400/20 text-slate-300 hover:text-white'
              : 'bg-white border-blue-200 text-slate-600'
          }`}
        >
          <ChevronLeft className="w-4 h-4" />
        </button>

        {Array.from({ length: totalPages }, (_, i) => i + 1).map((num) => (
          <button
            key={num}
            type="button"
            onClick={() => setPage(num)}
            className={`w-8 h-8 rounded-lg text-xs font-semibold flex items-center justify-center border transition-colors cursor-pointer ${
              num === safePage
                ? 'bg-blue-600/35 border-blue-400/60 text-white'
                : isDark
                  ? 'bg-[#0b1733]/80 border-blue-400/20 text-slate-400 hover:text-white'
                  : 'bg-white border-blue-200 text-slate-600'
            }`}
          >
            {num}
          </button>
        ))}

        <button
          type="button"
          onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
          disabled={safePage >= totalPages}
          aria-label="Next page"
          className={`w-8 h-8 rounded-lg flex items-center justify-center border transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed ${
            isDark
              ? 'bg-[#0b1733]/80 border-blue-400/20 text-slate-300 hover:text-white'
              : 'bg-white border-blue-200 text-slate-600'
          }`}
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
