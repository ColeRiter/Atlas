import type { FC } from 'react';

type SearchBarProps = {
  value: string;
  onChange: (value: string) => void;
  suggestions: string[];
  onSelectSuggestion: (value: string) => void;
};

export const SearchBar: FC<SearchBarProps> = ({ value, onChange, suggestions, onSelectSuggestion }) => {
  return (
    <div className="search-block">
      <div className="search-input-wrap">
        <span className="search-icon">⌕</span>
        <input
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="Search your files, notes, code, screenshots..."
          aria-label="Search atlas"
        />
      </div>

      <div className="suggestions-row">
        {suggestions.map((suggestion) => (
          <button key={suggestion} className="chip" onClick={() => onSelectSuggestion(suggestion)}>
            {suggestion}
          </button>
        ))}
      </div>
    </div>
  );
};
