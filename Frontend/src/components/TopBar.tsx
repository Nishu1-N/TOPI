import React from 'react';
import { MobileMenuButton } from './Sidebar';

interface TopBarProps {
  isDark: boolean;
  onOpenMobileMenu: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({ isDark, onOpenMobileMenu }) => {
  return (
    <header className="lg:hidden flex items-center justify-between px-6 sm:px-8 pt-5 pb-2 shrink-0">
      <MobileMenuButton onClick={onOpenMobileMenu} isDark={isDark} />
    </header>
  );
};
