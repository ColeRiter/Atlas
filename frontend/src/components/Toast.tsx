import type { FC } from 'react';

type ToastProps = {
  message: string;
};

export const Toast: FC<ToastProps> = ({ message }) => {
  return (
    <div className="toast" role="status" aria-live="polite">
      <span className="toast-icon">✓</span>
      {message}
    </div>
  );
};