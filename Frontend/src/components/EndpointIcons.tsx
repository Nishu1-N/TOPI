import React from 'react';
import type { EndpointPrediction } from '../types';

export const EndpointIcon: React.FC<{ id: EndpointPrediction['id']; className?: string }> = ({
  id,
  className = 'w-9 h-9',
}) => {
  switch (id) {
    case 'carcinogenicity':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(139, 92, 246, 0.14)" />
          <path
            d="M20 9 C15.5 9 13 12 13 15.5 C13 19.5 17 22.5 20 26 C23 22.5 27 19.5 27 15.5 C27 12 24.5 9 20 9 Z"
            stroke="#a855f7"
            strokeWidth="3.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path d="M17.5 23 L13 31" stroke="#c084fc" strokeWidth="3.2" strokeLinecap="round" />
          <path d="M22.5 23 L27 31" stroke="#9333ea" strokeWidth="3.2" strokeLinecap="round" />
        </svg>
      );

    case 'cardiotoxicity':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(244, 63, 94, 0.14)" />
          <path
            d="M20 31.5 C20 31.5 9.5 24.8 9.5 17 C9.5 13.4 12.3 10.5 15.8 10.5 C17.8 10.5 19.3 11.5 20 12.8 C20.7 11.5 22.2 10.5 24.2 10.5 C27.7 10.5 30.5 13.4 30.5 17 C30.5 24.8 20 31.5 20 31.5 Z"
            fill="#e11d48"
            fillOpacity="0.88"
            stroke="#fda4af"
            strokeWidth="1.2"
          />
          <path
            d="M12.5 19.5 H16 L18 15.5 L21 23 L23 18.5 L24.5 19.5 H27.5"
            stroke="#fff1f2"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'developmental':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(245, 158, 11, 0.14)" />
          <path
            d="M22.5 11.5 C17 11.5 13 15.5 13 21 C13 25.8 16.5 29.5 21 29.5 C24.2 29.5 26.5 27.5 26.5 25 C26.5 22.5 24.5 21 22 21.5 C20.5 21.8 19.8 20.5 20.5 19 C21.5 17 24.5 17 25.8 15.2 C26.8 13.8 25.4 11.5 22.5 11.5 Z"
            fill="#f59e0b"
            fillOpacity="0.85"
            stroke="#fde68a"
            strokeWidth="1.2"
          />
          <circle cx="22.8" cy="14.5" r="1.4" fill="#fffbeb" />
          <circle cx="15" cy="13" r="1.5" fill="#fbbf24" fillOpacity="0.7" />
          <circle cx="27.5" cy="26.5" r="1.3" fill="#fbbf24" fillOpacity="0.7" />
        </svg>
      );

    case 'hepatotoxicity':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(234, 88, 12, 0.15)" />
          <path
            d="M10.5 17 C10.5 13 16.5 11.5 24.5 13.2 C29.5 14.3 31 17.5 29.2 20.2 C26.8 23.8 21.5 24.5 18.2 26.5 C15.2 28.4 11.8 27.8 10.8 24.5 C10 21.8 10.5 19 10.5 17 Z"
            fill="#ea580c"
            fillOpacity="0.9"
            stroke="#fdba74"
            strokeWidth="1.2"
          />
          <path d="M19 13.5 L17.5 25.5" stroke="#fed7aa" strokeOpacity="0.55" strokeWidth="1.3" />
        </svg>
      );

    case 'nephrotoxicity':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(6, 182, 212, 0.14)" />
          <path
            d="M14.8 12.5 C11.5 12.5 9.5 15.8 9.8 20 C10.1 24.2 12.5 27.2 15.2 26.8 C17 26.5 17.6 24.2 16.8 22.2 C16.2 20.7 16.2 18.8 16.8 17.2 C17.6 15.2 16.9 12.5 14.8 12.5 Z"
            fill="#06b6d4"
            fillOpacity="0.88"
            stroke="#a5f3fc"
            strokeWidth="1.1"
          />
          <path
            d="M25.2 12.5 C28.5 12.5 30.5 15.8 30.2 20 C29.9 24.2 27.5 27.2 24.8 26.8 C23 26.5 22.4 24.2 23.2 22.2 C23.8 20.7 23.8 18.8 23.2 17.2 C22.4 15.2 23.1 12.5 25.2 12.5 Z"
            fill="#06b6d4"
            fillOpacity="0.88"
            stroke="#a5f3fc"
            strokeWidth="1.1"
          />
          <path d="M16.5 21.5 Q18.5 26 18.5 30.5 M23.5 21.5 Q21.5 26 21.5 30.5" stroke="#67e8f9" strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      );

    case 'neurotoxicity':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(217, 70, 239, 0.14)" />
          <path
            d="M19.5 11.5 C15.2 11.5 12.2 14.2 12 17.8 C10.6 18.8 10.2 21.2 11.5 23 C11.4 25.6 13.8 27.8 16.8 27.5 C18 27.5 19.2 26.8 19.5 25.5 V11.5 Z"
            fill="#d946ef"
            fillOpacity="0.85"
            stroke="#f5d0fe"
            strokeWidth="1.1"
          />
          <path
            d="M20.5 11.5 C24.8 11.5 27.8 14.2 28 17.8 C29.4 18.8 29.8 21.2 28.5 23 C28.6 25.6 26.2 27.8 23.2 27.5 C22 27.5 20.8 26.8 20.5 25.5 V11.5 Z"
            fill="#a855f7"
            fillOpacity="0.85"
            stroke="#f5d0fe"
            strokeWidth="1.1"
          />
          <path d="M14.5 17 Q16.5 18.5 15 21 M25.5 17 Q23.5 18.5 25 21" stroke="#fae8ff" strokeOpacity="0.7" strokeWidth="1.2" strokeLinecap="round" />
        </svg>
      );

    case 'reproductive':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(168, 85, 247, 0.15)" />
          <circle cx="20" cy="18" r="5" fill="#c084fc" fillOpacity="0.85" stroke="#f3e8ff" strokeWidth="1.2" />
          <path
            d="M15.5 20.5 C12 20.5 10.5 17.5 11.5 15 C12.5 12.8 15 13 16 14.5 M24.5 20.5 C28 20.5 29.5 17.5 28.5 15 C27.5 12.8 25 13 24 14.5"
            stroke="#e879f9"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <path d="M20 23 V30" stroke="#c084fc" strokeWidth="2.2" strokeLinecap="round" />
        </svg>
      );

    case 'ames':
      return (
        <svg viewBox="0 0 40 40" fill="none" className={className}>
          <circle cx="20" cy="20" r="18" fill="rgba(56, 189, 248, 0.15)" />
          <path
            d="M14 10 C14 15 26 17 26 22 C26 26 14 27 14 31"
            stroke="#38bdf8"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
          <path
            d="M26 10 C26 15 14 17 14 22 C14 26 26 27 26 31"
            stroke="#818cf8"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
          <line x1="15.5" y1="13" x2="24.5" y2="13" stroke="#bae6fd" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="16" y1="20" x2="24" y2="20" stroke="#bae6fd" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="15.5" y1="27.5" x2="24.5" y2="27.5" stroke="#bae6fd" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );
  }
};
