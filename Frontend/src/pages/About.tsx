import React from 'react';
import { ShieldCheck, Cpu, FlaskConical, Info } from 'lucide-react';

export const About: React.FC<{ isDark: boolean }> = ({ isDark }) => {
  const endpoints = [
    'Carcinogenicity',
    'Cardiotoxicity',
    'Developmental Toxicity',
    'Hepatotoxicity',
    'Nephrotoxicity',
    'Neurotoxicity',
    'Reproductive Toxicity',
    'Ames Mutagenicity',
    'Skin Corrosion (GHS, Separate Model)',
  ];

  return (
    <div className="space-y-5 pb-6">
      <div>
        <h1
          className={`text-2xl sm:text-[28px] font-bold tracking-tight ${
            isDark ? 'text-white' : 'text-slate-900'
          }`}
        >
          About TOIP
        </h1>
        <p className={`mt-1 text-sm ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
          Toxicity and Organ Impact Prediction
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="toip-card rounded-2xl p-5 space-y-2.5">
          <div className="w-10 h-10 rounded-xl bg-blue-500/15 border border-blue-400/25 flex items-center justify-center">
            <Cpu className="w-5 h-5 text-blue-400" />
          </div>
          <h2 className={`text-base font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
            Computational Screening
          </h2>
          <p className={`text-xs leading-relaxed ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
            Evaluates SMILES molecular graphs and physicochemical descriptors to estimate multi-organ
            toxicity probabilities in seconds.
          </p>
        </div>

        <div className="toip-card rounded-2xl p-5 space-y-2.5">
          <div className="w-10 h-10 rounded-xl bg-sky-500/15 border border-sky-400/25 flex items-center justify-center">
            <FlaskConical className="w-5 h-5 text-sky-400" />
          </div>
          <h2 className={`text-base font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
            7 Organ Endpoints
          </h2>
          <p className={`text-xs leading-relaxed ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
            Simultaneous assessment across hepatic, renal, cardiac, neural, developmental,
            reproductive, and carcinogenic risk profiles.
          </p>
        </div>

        <div className="toip-card rounded-2xl p-5 space-y-2.5">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-400/25 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-emerald-400" />
          </div>
          <h2 className={`text-base font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
            Ames Mutagenicity
          </h2>
          <p className={`text-xs leading-relaxed ${isDark ? 'text-slate-300/85' : 'text-slate-600'}`}>
            Dedicated mutagenicity classification flagging potential DNA-reactive compounds early in
            candidate triage.
          </p>
        </div>
      </div>

      <div className="toip-card rounded-2xl p-5 space-y-3">
        <h3 className={`text-sm font-bold ${isDark ? 'text-white' : 'text-slate-900'}`}>
          Supported Prediction Endpoints
        </h3>
        <div className="flex flex-wrap gap-2">
          {endpoints.map((ep) => (
            <span
              key={ep}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border ${
                isDark
                  ? 'bg-[#0b1836]/80 border-blue-400/20 text-slate-200'
                  : 'bg-blue-50 border-blue-200 text-slate-700'
              }`}
            >
              {ep}
            </span>
          ))}
        </div>
      </div>

      <div
        className={`toip-card rounded-xl px-4 py-3 flex items-center gap-3 text-xs ${
          isDark ? 'text-slate-300/85' : 'text-slate-600'
        }`}
      >
        <div className="w-5 h-5 rounded-full bg-blue-500/20 text-blue-400 flex items-center justify-center shrink-0">
          <Info className="w-3.5 h-3.5" />
        </div>
        <p>
          These results are computational QSAR estimates for 7 systemic/organ toxicity endpoints and
          Ames bacterial mutagenicity. They do not assess acute corrosivity, irritation, LD50 lethality,
          or dose- and exposure-dependent clinical risk, and are not a substitute for laboratory testing.
        </p>
      </div>
    </div>
  );
};
