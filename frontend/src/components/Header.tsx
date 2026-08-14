import type { FC } from 'react';

type HeaderProps = {
  onRefresh: () => void;
  refreshing: boolean;
};

export const Header: FC<HeaderProps> = ({ onRefresh, refreshing }) => {
  return (
    <header className="topbar">
      <div />
      <div className="topbar-actions">
        <button className="ghost-button" onClick={onRefresh} disabled={refreshing} type="button">
          <span aria-hidden="true" className={refreshing ? 'spin' : ''}>↻</span>
          {refreshing ? 'Indexing...' : 'Refresh'}
        </button>
        <button className="avatar" aria-label="Open profile menu" type="button">AK</button>
      </div>
    </header>
  );
};
