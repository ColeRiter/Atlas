import type { FC } from 'react';

export const StatusCard: FC = () => {
  return (
    <div className="status-card">
      <div>
        <p className="label">Live prototype</p>
        <strong>Mock index ready</strong>
      </div>
      <span>⚡</span>
    </div>
  );
};
