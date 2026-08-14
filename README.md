# Atlas

Atlas is a local-first desktop search assistant for personal files and documents. It combines a fast local file indexer with a natural-language question layer so users can search across their device and ask questions about what they have stored locally without uploading files to a cloud service.

The product is designed to preserve the core file-explorer behavior while layering AI-powered retrieval on top of it. Users can still browse and search files normally, and if they want deeper understanding, they can ask Atlas a question about the most relevant files.

## Why Atlas

Modern file management tools are fast at searching names and folders, but they do not help when a user asks higher-level questions such as:

- “What files mention my project plan?”
- “Where did I write about the design system?”
- “Summarize the most relevant notes for this project.”

Atlas addresses that gap by combining:

- local file discovery and indexing
- relevance ranking over file content and metadata
- retrieval of the most relevant snippets
- optional LLM-powered summarization grounded in local context

## Key Features

- Local file indexing across configured folders
- Search by file name, path, and text preview
- File previews with metadata such as type, size, and modified date
- Open file, reveal in folder, and copy path actions
- Natural-language question answering on indexed content
- Source-aware responses with file references
- Graceful fallback when no AI key is configured
- Privacy-first behavior: data stays local unless the user opts into an external model

## Tech Stack

### Frontend

- React
- TypeScript
- Vite
- Tauri 2

### Backend

- Python
- FastAPI
- Pydantic
- OpenAI SDK

### Product Architecture

- Desktop shell: Tauri
- UI: React + TypeScript
- API: FastAPI
- Search layer: Python file indexer and retrieval engine
- AI layer: OpenAI-compatible provider abstraction with fallback mode

## Project Structure

```text
Atlas/
├── README.md
├── .env.example
├── .gitignore
├── backend/
│   ├── app.py
│   ├── llm.py
│   ├── main.py
│   ├── models.py
│   ├── parser.py
│   ├── requirements.txt
│   ├── scanner.py
│   ├── search.py
│   ├── database.py
│   ├── test_search.py
│   └── data/
├── frontend/
│   ├── package.json
│   ├── src/
│   ├── src-tauri/
│   └── dist/
└── docs/
```

## How It Works

1. Atlas scans configured directories and indexes supported files.
2. The file indexer extracts metadata, snippets, and relevant text previews.
3. Search queries are matched against filenames, paths, and indexed text.
4. Relevant files are ranked and returned to the UI.
5. The Ask Atlas flow retrieves the strongest matching context and sends it to the LLM for grounded answers.
6. Responses are displayed with source references and the user can open the original file directly.

## Supported File Types

Atlas supports common text and document sources such as:

- .txt, .md, .csv, .json, .log
- .py, .js, .ts, .tsx, .jsx, .java, .c, .cpp, .rs
- .yml, .yaml, .toml, .ini, .cfg
- .html, .xml
- .pdf, .docx, .xlsx, .pptx where applicable

Binary or unsupported large files are skipped or treated as metadata-only entries when appropriate.

## Prerequisites

Before running Atlas, ensure the following are installed:

- Python 3.11+ or 3.12+
- Node.js 18+
- npm
- Rust toolchain for Tauri development
- Git

## Environment Configuration

Create your local environment variables before starting the backend.

### Windows PowerShell

```powershell
$env:ATLAS_SCAN_ROOTS="C:\Users\kevin\Documents;C:\Users\kevin\OneDrive\Desktop"
$env:ATLAS_OPENAI_API_KEY="your-api-key"
$env:ATLAS_MODEL="gpt-4o-mini"
```

You may also use the existing example file as a reference:

```text
.env.example
```

Important notes:

- `ATLAS_SCAN_ROOTS` is a semicolon-separated list of folders
- `ATLAS_OPENAI_API_KEY` should never be committed to source control
- Keep API keys in the local environment or a local `.env` file ignored by Git

## Installation

### 1. Backend dependencies

```powershell
cd "C:\Users\kevin\OneDrive\Desktop\Atlas\backend"
python -m pip install -r requirements.txt
```

### 2. Frontend dependencies

```powershell
cd "C:\Users\kevin\OneDrive\Desktop\Atlas\frontend"
npm install
```

## Running the Application

### Start the backend

From the project root:

```powershell
cd "C:\Users\kevin\OneDrive\Desktop\Atlas"
$env:ATLAS_SCAN_ROOTS="C:\Users\kevin"
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```

### Start the frontend

```powershell
cd "C:\Users\kevin\OneDrive\Desktop\Atlas\frontend"
npm run dev
```

### Start the Tauri desktop app

```powershell
cd "C:\Users\kevin\OneDrive\Desktop\Atlas\frontend"
npm run tauri dev
```

## Usage

### Search

Use the main search bar to search your indexed files by keyword, phrase, or topic.

### Preview

Select any result to view:

- file name
- path
- modified date
- snippet preview
- metadata

### Open / reveal / copy

Each result supports:

- open the file
- reveal it in the system file explorer
- copy its path to the clipboard

### Ask Atlas

The Ask Atlas panel allows natural-language questions about the local file content. Atlas will retrieve the most relevant files and answer using that context, with source references when available.

## AI Behavior and Safety

The app is designed so the local search experience continues to work even if AI is unavailable.

When an API key is configured, Atlas can answer grounded questions using the most relevant file snippets. When no key is configured, the system falls back to a local retrieval summary rather than failing outright.

This keeps the product usable while still supporting a clean path to true LLM-assisted responses.

## Security and Privacy

Atlas is intended to function as a local-first tool. It does not require cloud upload by default and is designed for personal content indexing on the user’s machine.

Best practices:

- keep API keys in environment variables instead of source files
- avoid committing `.env` files to git
- scope scan roots to only the folders you want indexed
- review the indexed folders before running broad scans

## Roadmap

Planned enhancements include:

- smarter chunking and ranking
- persistent vector storage
- better source citation UI
- folder-summary and project-summary features
- more robust file type coverage
- exportable AI answers and saved queries
- improved desktop polish and onboarding

## Contributing

Contributions are welcome. Please keep changes focused and preserve the architecture:

- do not remove the working local explorer flow
- keep LLM usage layered on top of retrieval instead of replacing the base search functionality
- validate backend and frontend changes before submitting

## License

This project is currently intended for local development and personal use. Add a specific license before public distribution.

## Summary

Atlas is a local-first AI-powered desktop search application that helps users find and understand files stored on their machine. It combines familiar file-explorer workflows with retrieval-based AI assistance, creating a practical and privacy-conscious search experience that can evolve into a more advanced personal knowledge assistant.
