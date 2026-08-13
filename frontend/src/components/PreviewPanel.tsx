import type { FC } from 'react';
import type { SearchResultItem } from '../data/mockResults';

type PreviewPanelProps = {
  result: SearchResultItem;
  onOpenFile: (path: string) => void;
  onRevealFolder: (path: string) => void;
  onCopyPath: (path: string) => void;
  onAskAboutFile?: (path: string) => void;
};

export const PreviewPanel: FC<PreviewPanelProps> = ({ result, onOpenFile, onRevealFolder, onCopyPath, onAskAboutFile }) => {
  return (
    <aside className="preview-panel">
      <div className="preview-header">
        <div>
          <p className="eyebrow">Preview</p>
          <h2>{result.name}</h2>
        </div>
        <span className="type-badge large">{result.type}</span>
      </div>

      <div className="preview-card">
        <div className="preview-hero">
          <div className="preview-graphic" style={{ borderColor: `${result.accent}66` }}>
            <span>{result.icon}</span>
          </div>
          <div>
            <p className="preview-label">Last modified</p>
            <p className="preview-value">{result.modified}</p>
          </div>
        </div>

        <div className="preview-meta">
          <p>{result.path}</p>
          <div className="meta-chips">
            {result.metadata.map((item) => (
              <span key={item}>{item}</span>
            ))}
          </div>
        </div>

        <div className="preview-body">
          <p>{result.preview}</p>
          <p>
            Atlas can understand the intent behind this file and surface it instantly when you ask for it in natural language.
          </p>
        </div>
      </div>

      <div className="preview-actions">
        <button className="action-button primary" onClick={() => onOpenFile(result.path)} type="button">Open File</button>
        <button className="action-button" onClick={() => onRevealFolder(result.path)} type="button">Reveal in Folder</button>
        <button className="action-button" onClick={() => onCopyPath(result.path)} type="button">Copy Path</button>
        {onAskAboutFile && (
          <button className="action-button" onClick={() => onAskAboutFile(result.path)} type="button">Ask Atlas</button>
        )}
      </div>
    </aside>
  );
};
