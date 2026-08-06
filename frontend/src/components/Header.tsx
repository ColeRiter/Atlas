import type { FC } from 'react';

export const Header: FC = () => {
  return (
    <header className="topbar">
      <div />
      <div className="topbar-actions">
        <button className="ghost-button">⚙️ Settings</button>
        <button className="ghost-button">↻ Refresh</button>
        <div className="avatar">AK</div>
      </div>
    </header>
  );
};
