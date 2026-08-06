import { useMemo, useState } from 'react';
import { mockResults, type SearchResultItem } from './data/mockResults';
import { Header } from './components/Header';
import { PreviewPanel } from './components/PreviewPanel';
import { SearchBar } from './components/SearchBar';
import { SearchResultsList } from './components/SearchResultsList';
import { Sidebar } from './components/Sidebar';
import { StatusCard } from './components/StatusCard';

const suggestions = ['Docker', 'Resume', 'Azure', 'React', 'Taxes', 'Kubernetes'];

function App() {
  const [selectedResult, setSelectedResult] = useState<SearchResultItem>(mockResults[0]);
  const [query, setQuery] = useState('');

  const filteredResults = useMemo(() => {
    if (!query.trim()) {
      return mockResults.slice(0, 8);
    }

    const normalizedQuery = query.toLowerCase();
    return mockResults.filter((item) => {
      const haystack = `${item.name} ${item.path} ${item.preview}`.toLowerCase();
      return haystack.includes(normalizedQuery);
    });
  }, [query]);

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-panel">
        <Header />
        <section className="content-area">
          <div className="content-main">
            <div className="search-header">
              <div>
                <p className="eyebrow">AI-powered personal search</p>
                <h1>Find anything across your digital life.</h1>
              </div>
            </div>

            <SearchBar
              value={query}
              onChange={setQuery}
              suggestions={suggestions}
              onSelectSuggestion={(value) => setQuery(value)}
            />

            <div className="toolbar-row">
              <p className="helper-text">Try searching for files, screenshots, notes, or documents.</p>
              <StatusCard />
            </div>

            <SearchResultsList
              results={filteredResults}
              selectedResult={selectedResult}
              onSelectResult={setSelectedResult}
            />
          </div>

          <PreviewPanel result={selectedResult} />
        </section>
      </main>
    </div>
  );
}

export default App;
