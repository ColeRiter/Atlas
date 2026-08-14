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

type AiSource = {
  path: string;
  name: string;
  type: string;
  score: number;
  snippets?: string[];
};

function App() {
  const [selectedResult, setSelectedResult] = useState<SearchResultItem | null>(null);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [query, setQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState('');
  const [searchError, setSearchError] = useState(false);
  const [aiQuestion, setAiQuestion] = useState('');
  const [aiAnswer, setAiAnswer] = useState('');
  const [aiSources, setAiSources] = useState<AiSource[]>([]);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState('');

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
    const currentIndex = selectedResult
      ? filteredResults.findIndex((result) => result.id === selectedResult.id)
      : 0;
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

  const handleAskAtlas = async (questionOverride?: string) => {
    const question = (questionOverride ?? aiQuestion).trim();
    if (!question) {
      setAiError('Type a question to ask Atlas.');
      return;
    }

    setAiLoading(true);
    setAiError('');

    try {
      const response = await fetch(`${BACKEND_URL}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, top: 5 }),
      });

      if (!response.ok) {
        throw new Error('Unable to query the Atlas AI backend');
      }

      const data = await response.json();
      setAiAnswer(data.answer ?? '');
      setAiSources(data.sources ?? []);
      if (!questionOverride) {
        setAiQuestion(question);
      }
      setToast('Atlas answered your question');
    } catch (error) {
      setAiAnswer('');
      setAiSources([]);
      setAiError('Atlas could not answer that question right now.');
    } finally {
      setAiLoading(false);
    }
  };

  const handleAskAboutSelectedFile = async () => {
    if (!selectedResult) {
      setAiError('Select a file first to ask Atlas about it.');
      return;
    }

    setAiLoading(true);
    setAiError('');

    try {
      const response = await fetch(`${BACKEND_URL}/summarize/file`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          path: selectedResult.path,
          question: 'Summarize this file, explain what it does, and identify important functions or classes.',
          top: 6,
        }),
      });

      if (!response.ok) {
        throw new Error('Unable to summarize this file');
      }

      const data = await response.json();
      setAiQuestion(`What matters most in ${selectedResult.name}?`);
      setAiAnswer(data.answer ?? '');
      setAiSources(data.sources ?? []);
      setToast('Atlas summarized the selected file');
    } catch (error) {
      setAiAnswer('');
      setAiSources([]);
      setAiError('Atlas could not summarize that file right now.');
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-panel">
        <Header onRefresh={handleRefresh} refreshing={refreshing} />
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

            <div className="ai-panel">
              <div className="ai-panel-header">
                <h3>Ask Atlas</h3>
                <button className="ghost-button" onClick={() => handleAskAtlas()} disabled={aiLoading} type="button">
                  {aiLoading ? 'Thinking...' : 'Ask'}
                </button>
              </div>
              <div className="ai-input-row">
                <input
                  value={aiQuestion}
                  onChange={(event) => setAiQuestion(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter') {
                      event.preventDefault();
                      void handleAskAtlas();
                    }
                  }}
                  placeholder="Ask a natural-language question about your files..."
                  aria-label="Ask Atlas a question"
                />
              </div>
              {aiError && <p className="ai-error">{aiError}</p>}
              {aiAnswer && (
                <div className="ai-answer">
                  <p className="label">Answer</p>
                  <p>{aiAnswer}</p>
                  {aiSources.length > 0 && (
                    <div className="source-list">
                      {aiSources.map((source) => (
                        <button
                          key={source.path}
                          className="source-chip"
                          onClick={() => handleOpenFile(source.path)}
                          title={source.path}
                          type="button"
                        >
                          <span>{source.name}</span>
                          <small>{Math.round(source.score * 10) / 10}</small>
                        </button>
                      ))}
                    </div>
                  )}
                  {aiSources.some((source) => source.snippets?.length) && (
                    <div className="snippet-list">
                      {aiSources.filter((source) => source.snippets?.length).slice(0, 3).map((source) => (
                        <div key={`${source.path}-snippet`} className="source-snippet">
                          <strong>{source.name}</strong>
                          <p>{source.snippets?.[0]}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>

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
              onAskAboutFile={handleAskAboutSelectedFile}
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
