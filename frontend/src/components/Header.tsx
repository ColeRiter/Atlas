import type { FC } from 'react';

type HeaderProps = {
  onSettings: () => void;
  onRefresh: () => void;
  refreshing: boolean;
};

export const Header: FC<HeaderProps> = ({ onSettings, onRefresh, refreshing }) => {
  return (
    <header className="topbar">
      <div />
      <div className="topbar-actions">
        <button className="ghost-button" onClick={onSettings} type="button">
          <span aria-hidden="true">⚙</span> Settings
        </button>
        <button className="ghost-button" onClick={onRefresh} disabled={refreshing} type="button">
          <span aria-hidden="true" className={refreshing ? 'spin' : ''}>↻</span>
          {refreshing ? 'Indexing...' : 'Refresh'}
        </button>
        <button className="avatar" aria-label="Open profile menu" type="button">AK</button>
      </div>
    </header>
  );
};
