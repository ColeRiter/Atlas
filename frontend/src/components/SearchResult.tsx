import type { FC } from 'react';
import type { SearchResultItem } from '../data/mockResults';

type SearchResultProps = {
  result: SearchResultItem;
  active: boolean;
  onSelect: () => void;
};

export const SearchResult: FC<SearchResultProps> = ({ result, active, onSelect }) => {
  return (
    <button className={`result-card ${active ? 'active' : ''}`} onClick={onSelect}>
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
          <span>{result.modified}</span>
          <span>•</span>
          <span>{result.preview}</span>
        </div>
      </div>
    </button>
  );
};
