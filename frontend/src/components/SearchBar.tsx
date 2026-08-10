import type { FC } from 'react';

type SearchBarProps = {
  value: string;
  onChange: (value: string) => void;
  suggestions: string[];
  onSelectSuggestion: (value: string) => void;
  onNavigate: (direction: 'next' | 'previous') => void;
};

export const SearchBar: FC<SearchBarProps> = ({ value, onChange, suggestions, onSelectSuggestion, onNavigate }) => {
  return (
    <div className="search-block">
      <div className="search-input-wrap">
        <span className="search-icon">⌕</span>
        <input
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown') {
              event.preventDefault();
              onNavigate('next');
            }
            if (event.key === 'ArrowUp') {
              event.preventDefault();
              onNavigate('previous');
            }
          }}
          placeholder="Search your files, notes, code, screenshots..."
          aria-label="Search atlas"
          aria-describedby="search-help"
        />
      </div>

      <div className="suggestions-row">
        {suggestions.map((suggestion) => (
          <button key={suggestion} className="chip" onClick={() => onSelectSuggestion(suggestion)} type="button">
            {suggestion}
          </button>
        ))}
      </div>
    </div>
  );
};
