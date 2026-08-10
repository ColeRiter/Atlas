import { useEffect, useMemo, useState } from 'react';
import { mockResults, type SearchResultItem } from './data/mockResults';
import { Header } from './components/Header';
import { PreviewPanel } from './components/PreviewPanel';
import { SearchBar } from './components/SearchBar';
import { SearchResultsList } from './components/SearchResultsList';
import { Sidebar } from './components/Sidebar';
import { StatusCard } from './components/StatusCard';
import { Toast } from './components/Toast';

const suggestions = ['Docker', 'Resume', 'Azure', 'React', 'Taxes', 'Kubernetes'];

function App() {
  const [selectedResult, setSelectedResult] = useState<SearchResultItem>(mockResults[0]);
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState('');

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

  const searchError = query.trim().toLowerCase() === 'simulate error';

  useEffect(() => {
    setIsSearching(Boolean(query.trim()));
    const timer = window.setTimeout(() => setIsSearching(false), 450);
    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(''), 2600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (!filteredResults.some((result) => result.id === selectedResult.id) && filteredResults[0]) {
      setSelectedResult(filteredResults[0]);
    }
  }, [filteredResults, selectedResult.id]);

  const navigateResults = (direction: 'next' | 'previous') => {
    if (!filteredResults.length) return;
    const currentIndex = filteredResults.findIndex((result) => result.id === selectedResult.id);
    const offset = direction === 'next' ? 1 : -1;
    const nextIndex = (Math.max(currentIndex, 0) + offset + filteredResults.length) % filteredResults.length;
    setSelectedResult(filteredResults[nextIndex]);
  };

  const handleRefresh = () => {
    setRefreshing(true);
    setToast('Refreshing mock index...');
    window.setTimeout(() => {
      setRefreshing(false);
      setToast('Index is up to date');
    }, 900);
  };

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-panel">
        <Header onSettings={() => setToast('Settings are coming next')} onRefresh={handleRefresh} refreshing={refreshing} />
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
              onNavigate={navigateResults}
            />

            <div className="toolbar-row">
              <p className="helper-text" id="search-help">Try searching for files, screenshots, notes, or documents.</p>
              <StatusCard />
            </div>

            <SearchResultsList
              results={filteredResults}
              selectedResult={selectedResult}
              onSelectResult={setSelectedResult}
              loading={isSearching}
              error={searchError}
            />
          </div>

          <PreviewPanel result={selectedResult} onAction={setToast} />
        </section>
      </main>
      {toast && <Toast message={toast} />}
    </div>
  );
}

export default App;
