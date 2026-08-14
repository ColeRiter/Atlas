import type { FC } from 'react';

export const StatusCard: FC = () => {
  return (
    <div className="status-card">
      <div>
        <p className="label">Index</p>
        <strong>Ready</strong>
      </div>
      <span>✓</span>
    </div>
  );
};
