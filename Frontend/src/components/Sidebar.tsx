import React from 'react';
import { Home, SquarePen, Clock, Info, FileBarChart2, Menu, X } from 'lucide-react';
import type { PageId } from '../types';

interface SidebarProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  hasActiveResult: boolean;
  isDark: boolean;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const ToipLogoIcon: React.FC<{ className?: string }> = ({ className = 'w-9 h-9' }) => (
  <svg viewBox="0 0 44 44" fill="none" className={className} aria-hidden="true">
    <defs>
      <linearGradient id="logoGrad" x1="6" y1="6" x2="38" y2="38" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stopColor="#38bdf8" />
        <stop offset="100%" stopColor="#3b82f6" />
      </linearGradient>
    </defs>
    {/* Connecting bonds */}
    <g stroke="url(#logoGrad)" strokeWidth="2" strokeLinecap="round" strokeOpacity="0.85">
      <line x1="22" y1="7" x2="22" y2="14" />
      <line x1="22" y1="30" x2="22" y2="37" />
      <line x1="9" y1="14.5" x2="15" y2="18" />
      <line x1="35" y1="14.5" x2="29" y2="18" />
      <line x1="9" y1="29.5" x2="15" y2="26" />
      <line x1="35" y1="29.5" x2="29" y2="26" />
    </g>
    {/* Central Hexagon */}
    <polygon
      points="22,13.5 29.5,17.8 29.5,26.2 22,30.5 14.5,26.2 14.5,17.8"
      stroke="#38bdf8"
      strokeWidth="2.2"
      fill="rgba(56, 189, 248, 0.14)"
    />
    {/* Outer Nodes */}
    <circle cx="22" cy="7" r="3" fill="#38bdf8" />
    <circle cx="22" cy="37" r="3" fill="#3b82f6" />
    <circle cx="9" cy="14.5" r="3" fill="#60a5fa" />
    <circle cx="35" cy="14.5" r="3" fill="#38bdf8" />
    <circle cx="9" cy="29.5" r="3" fill="#38bdf8" />
    <circle cx="35" cy="29.5" r="3" fill="#60a5fa" />
    <circle cx="22" cy="22" r="2.6" fill="#e0f2fe" />
  </svg>
);

const SidebarFlaskIcon: React.FC = () => (
  <svg viewBox="0 0 64 64" fill="none" className="w-12 h-12" aria-hidden="true">
    <defs>
      <radialGradient id="flaskBadgeGlow" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.32" />
        <stop offset="100%" stopColor="#38bdf8" stopOpacity="0" />
      </radialGradient>
      <linearGradient id="sidebarLiquid" x1="32" y1="32" x2="32" y2="54" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stopColor="#38bdf8" />
        <stop offset="100%" stopColor="#2563eb" />
      </linearGradient>
    </defs>
    <circle cx="32" cy="32" r="30" fill="url(#flaskBadgeGlow)" />
    <path
      d="M26 12 H38 M28 12 V24 L17.5 44.5 C16.2 47.2 18.1 50.5 21.1 50.5 H42.9 C45.9 50.5 47.8 47.2 46.5 44.5 L36 24 V12"
      stroke="#7dd3fc"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path
      d="M22.2 37.5 Q32 34.5 41.8 37.5 L45.3 44.3 C46.2 46.2 44.8 48.5 42.6 48.5 H21.4 C19.2 48.5 17.8 46.2 18.7 44.3 Z"
      fill="url(#sidebarLiquid)"
      fillOpacity="0.88"
    />
    <circle cx="29" cy="43" r="1.8" fill="#e0f2fe" />
    <circle cx="36" cy="40.5" r="1.3" fill="#e0f2fe" />
    <circle cx="33" cy="29" r="1.2" fill="#bae6fd" />
  </svg>
);

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onNavigate,
  hasActiveResult,
  isDark,
  mobileOpen,
  onCloseMobile,
}) => {
  const navItems: Array<{ id: PageId; label: string; icon: React.ReactNode }> = [
    { id: 'dashboard', label: 'Dashboard', icon: <Home className="w-4 h-4" /> },
    { id: 'new-analysis', label: 'New Analysis', icon: <SquarePen className="w-4 h-4" /> },
    { id: 'history', label: 'History', icon: <Clock className="w-4 h-4" /> },
    ...(hasActiveResult || activePage === 'results'
      ? [{ id: 'results' as PageId, label: 'Results', icon: <FileBarChart2 className="w-4 h-4" /> }]
      : []),
    { id: 'about', label: 'About', icon: <Info className="w-4 h-4" /> },
  ];

  const content = (
    <aside
      className={`toip-sidebar-bg relative flex flex-col justify-between h-full w-60 shrink-0 select-none overflow-hidden ${
        isDark ? 'text-slate-200' : 'text-slate-700'
      }`}
    >
      {/* Decorative subtle wave lines at bottom of sidebar */}
      <svg
        viewBox="0 0 240 200"
        fill="none"
        className="pointer-events-none absolute bottom-0 left-0 w-full opacity-45"
        aria-hidden="true"
      >
        <path
          d="M-20 120 Q60 65 140 125 T260 110"
          stroke="#2563eb"
          strokeWidth="1.2"
          strokeOpacity="0.45"
          fill="none"
        />
        <path
          d="M-20 145 Q80 95 160 150 T260 135"
          stroke="#38bdf8"
          strokeWidth="1"
          strokeOpacity="0.35"
          fill="none"
        />
        <path
          d="M-20 175 Q90 125 180 170 T260 160"
          stroke="#1d4ed8"
          strokeWidth="1"
          strokeOpacity="0.3"
          fill="none"
        />
      </svg>

      {/* Top Logo & Nav */}
      <div>
        <div className="flex items-center justify-between px-5 pt-6 pb-8">
          <button
            type="button"
            onClick={() => {
              onNavigate('dashboard');
              onCloseMobile();
            }}
            className="flex items-center gap-3 group focus:outline-none"
          >
            <ToipLogoIcon className="w-9 h-9 transition-transform duration-300 group-hover:scale-105" />
            <span
              className={`text-xl font-bold tracking-wider ${
                isDark ? 'text-white' : 'text-slate-900'
              }`}
            >
              TOIP
            </span>
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10"
            aria-label="Close menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="px-3 space-y-1.5" aria-label="Main navigation">
          {navItems.map((item) => {
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onNavigate(item.id);
                  onCloseMobile();
                }}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 cursor-pointer ${
                  isActive
                    ? 'toip-primary-btn text-white'
                    : isDark
                      ? 'text-slate-300 hover:text-white hover:bg-white/[0.06]'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-blue-50'
                }`}
              >
                <span className={isActive ? 'text-white' : isDark ? 'text-slate-400' : 'text-slate-500'}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Flask Badge */}
      <div className="relative z-10 px-5 pb-6 pt-4 flex flex-col items-center text-center">
        <div className="mb-1.5">
          <SidebarFlaskIcon />
        </div>
        <p className={`text-xs font-semibold tracking-wide ${isDark ? 'text-slate-200' : 'text-slate-800'}`}>
          Toxicity Prediction
        </p>
      </div>
    </aside>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <div className="hidden lg:block h-full">{content}</div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 h-full">{content}</div>
        </div>
      )}
    </>
  );
};

export const MobileMenuButton: React.FC<{ onClick: () => void; isDark: boolean }> = ({
  onClick,
  isDark,
}) => (
  <button
    type="button"
    onClick={onClick}
    className={`lg:hidden p-2 rounded-xl border transition-colors ${
      isDark
        ? 'border-blue-400/20 bg-slate-900/60 text-slate-200 hover:bg-slate-800'
        : 'border-blue-200 bg-white text-slate-700 hover:bg-blue-50'
    }`}
    aria-label="Open menu"
  >
    <Menu className="w-5 h-5" />
  </button>
);
