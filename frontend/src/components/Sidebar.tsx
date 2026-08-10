import type { FC } from 'react';

const navItems = [
  { label: 'Search', active: true },
  { label: 'Recent' },
  { label: 'Favorites' },
  { label: 'Collections' },
  { label: 'Settings' },
];

export const Sidebar: FC = () => {
  return (
    <aside className="sidebar">
      <div>
        <div className="brand">
          <div className="brand-mark">A</div>
          <div>
            <h2>Atlas</h2>
            <p>Local Intelligence</p>
          </div>
        </div>

        <nav className="nav-list">
          {navItems.map((item) => (
            <button key={item.label} className={`nav-item ${item.active ? 'active' : ''}`} aria-current={item.active ? 'page' : undefined} type="button">
              {item.label}
            </button>
          ))}
        </nav>
      </div>

      <div className="sidebar-footer">
        <div className="index-card">
          <p className="label">Index Status</p>
          <div className="index-metric">
            <strong>12,487</strong>
            <span>Indexed Files</span>
          </div>
          <div className="index-metric">
            <strong>2m ago</strong>
            <span>Last Scan</span>
          </div>
          <div className="index-metric">
            <strong>4.3 GB</strong>
            <span>Storage</span>
          </div>
        </div>
      </div>
    </aside>
  );
};
