import type { FC } from 'react';
import type { SearchResultItem } from '../data/mockResults';
import { SearchResult } from './SearchResult';

type SearchResultsListProps = {
  results: SearchResultItem[];
  selectedResult?: SearchResultItem | null;
  onSelectResult: (result: SearchResultItem) => void;
  loading: boolean;
  error: boolean;
};

export const SearchResultsList: FC<SearchResultsListProps> = ({ results, selectedResult, onSelectResult, loading, error }) => {
  return (
    <div className="results-panel">
      <div className="results-header">
        <h2>Search results</h2>
        <span>{results.length} matches</span>
      </div>
      {loading && <div className="state-panel"><span className="loading-dot" /> Searching your index...</div>}
      {!loading && error && <div className="state-panel error-state"><strong>Search unavailable</strong><span>Atlas could not connect to the search backend. Check that the backend is running on localhost:8000.</span></div>}
      {!loading && !error && results.length === 0 && <div className="state-panel"><strong>No matches found</strong><span>Try a broader phrase or choose one of the suggestions above.</span></div>}
      {!loading && !error && results.length > 0 && (
        <div className="results-list" role="listbox" aria-label="Search results">
          {results.map((result, index) => (
            <SearchResult
              key={result.id}
              result={result}
              active={selectedResult?.id === result.id}
              onSelect={() => onSelectResult(result)}
              index={index}
            />
          ))}
        </div>
      )}
    </div>
  );
};
