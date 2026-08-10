import type { FC } from 'react';
import type { SearchResultItem } from '../data/mockResults';

type SearchResultProps = {
  result: SearchResultItem;
  active: boolean;
  onSelect: () => void;
  index: number;
};

export const SearchResult: FC<SearchResultProps> = ({ result, active, onSelect, index }) => {
  return (
    <button
      id={`result-${result.id}`}
      className={`result-card ${active ? 'active' : ''}`}
      onClick={onSelect}
      type="button"
      role="option"
      aria-selected={active}
      tabIndex={active ? 0 : -1}
    >
      <div className="result-icon" style={{ backgroundColor: `${result.accent}22` }}>
        <span>{result.icon}</span>
      </div>
      <div className="result-content">
        <div className="result-header">
          <div>
            <h3>{result.name}</h3>
            <p>{result.path}</p>
          </div>
          <span className="type-badge">{result.type}</span>
        </div>
        <div className="result-meta">
          <span>{index + 1}. {result.modified}</span>
          <span>•</span>
          <span>{result.preview}</span>
        </div>
      </div>
    </button>
  );
};
