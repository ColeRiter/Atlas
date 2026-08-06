import type { FC } from 'react';
import type { SearchResultItem } from '../data/mockResults';
import { SearchResult } from './SearchResult';

type SearchResultsListProps = {
  results: SearchResultItem[];
  selectedResult: SearchResultItem;
  onSelectResult: (result: SearchResultItem) => void;
};

export const SearchResultsList: FC<SearchResultsListProps> = ({ results, selectedResult, onSelectResult }) => {
  return (
    <div className="results-panel">
      <div className="results-header">
        <h2>Search results</h2>
        <span>{results.length} matches</span>
      </div>
      <div className="results-list">
        {results.map((result) => (
          <SearchResult
            key={result.id}
            result={result}
            active={selectedResult.id === result.id}
            onSelect={() => onSelectResult(result)}
          />
        ))}
      </div>
    </div>
  );
};
