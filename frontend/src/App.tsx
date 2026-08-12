import { useEffect, useMemo, useState } from 'react';
import { invoke } from '@tauri-apps/api/core';
import type { SearchResultItem } from './data/mockResults';
import { Header } from './components/Header';
import { PreviewPanel } from './components/PreviewPanel';
import { SearchBar } from './components/SearchBar';
import { SearchResultsList } from './components/SearchResultsList';
import { Sidebar } from './components/Sidebar';
import { StatusCard } from './components/StatusCard';
import { Toast } from './components/Toast';

const BACKEND_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000';
const suggestions = ['Docker', 'Resume', 'Azure', 'React', 'Taxes', 'Kubernetes'];

function App() {
  const [selectedResult, setSelectedResult] = useState<SearchResultItem | null>(null);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState('');
  const [searchError, setSearchError] = useState(false);

  const filteredResults = useMemo(() => results, [results]);

  useEffect(() => {
    if (!query.trim()) {
      setResults([]);
      setSearchError(false);
      setIsSearching(false);
      return;
    }

    setIsSearching(true);
    setSearchError(false);
    const timer = window.setTimeout(async () => {
      try {
        const response = await fetch(`${BACKEND_URL}/search`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query, top: 20, rerank: false }),
        });

        if (!response.ok) {
          throw new Error('Search failed');
        }

        const searchResults = await response.json();
        setResults(searchResults);
        if (searchResults.length > 0) {
          setSelectedResult(searchResults[0]);
        }
      } catch (error) {
        setSearchError(true);
        setResults([]);
      } finally {
        setIsSearching(false);
      }
    }, 350);

    return () => window.clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(''), 2600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (!filteredResults.length) {
      setSelectedResult(null);
      return;
    }

    if (!selectedResult || !filteredResults.some((result) => result.id === selectedResult.id)) {
      setSelectedResult(filteredResults[0]);
    }
  }, [filteredResults, selectedResult]);

  const navigateResults = (direction: 'next' | 'previous') => {
    if (!filteredResults.length) return;
    const currentIndex = filteredResults.findIndex((result) => result.id === selectedResult.id);
    const offset = direction === 'next' ? 1 : -1;
    const nextIndex = (Math.max(currentIndex, 0) + offset + filteredResults.length) % filteredResults.length;
    setSelectedResult(filteredResults[nextIndex]);
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const response = await fetch(`${BACKEND_URL}/refresh`, {
        method: 'POST',
      });
      if (!response.ok) {
        throw new Error('Refresh failed');
      }
      setToast('Index refreshed successfully');
    } catch (error) {
      setToast('Unable to refresh the index.');
    } finally {
      setRefreshing(false);
    }
  };

  const handleOpenFile = async (path: string) => {
    try {
      await invoke('open_file', { path });
      setToast(`Opened ${path}`);
    } catch (error) {
      setToast('Unable to open this file.');
    }
  };

  const handleRevealFolder = async (path: string) => {
    try {
      await invoke('reveal_in_folder', { path });
      setToast(`Revealed ${path}`);
    } catch (error) {
      setToast('Unable to reveal this file in the folder.');
    }
  };

  const handleCopyPath = async (path: string) => {
    try {
      await navigator.clipboard.writeText(path);
      setToast('Path copied to clipboard');
    } catch (error) {
      setToast('Unable to copy path.');
    }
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

          {selectedResult ? (
            <PreviewPanel
              result={selectedResult}
              onOpenFile={handleOpenFile}
              onRevealFolder={handleRevealFolder}
              onCopyPath={handleCopyPath}
            />
          ) : (
            <div className="preview-panel empty-state">
              <p>Search for files to see a preview.</p>
            </div>
          )}
        </section>
      </main>
      {toast && <Toast message={toast} />}
    </div>
  );
}

export default App;
