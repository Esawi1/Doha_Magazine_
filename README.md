# Doha Magazine AI Assistant

An intelligent Arabic chatbot powered by RAG (Retrieval-Augmented Generation) that helps users explore and search through Doha Magazine's cultural and literary content.

## 🎯 Overview

This chatbot specializes in Arabic cultural and literary content from Doha Magazine. It can answer questions about articles, books, interviews, translations, and literary studies using advanced semantic search and AI-powered responses.

## ✨ Key Features

### 🤖 **Intelligent Chat**
- **RAG-based responses**: Uses retrieval-augmented generation to provide accurate, context-aware answers
- **Semantic search**: Finds relevant articles using embeddings and cosine similarity
- **Hybrid search**: Combines semantic and keyword matching for better results
- **Conversation memory**: Maintains context across multiple turns
- **Arabic language support**: Specialized for Arabic content with dialect understanding

### 💬 **Conversation Features**
- **Multi-turn conversations**: Remembers previous messages in a session
- **Follow-up questions**: Understands references like "نفس الكاتب" (same author)
- **Dialect support**: Understands various Arabic dialects (Gulf, Levantine, Egyptian, etc.)
- **Flexible query understanding**: Handles typos, variations, and informal language
- **Basic greetings**: Responds to greetings and casual conversation

### 📊 **Feedback System**
- **Thumbs up/down**: Users can rate assistant responses
- **Feedback statistics**: Tracks positive/negative feedback ratios
- **Session-based tracking**: Feedback stored per conversation session
- **Statistics API**: Get feedback analytics for any session

### 🎤 **Voice Features**
- **Speech-to-Text (STT)**: Record audio and convert to text using Whisper
- **Text-to-Speech (TTS)**: Listen to responses using Arabic voice synthesis
- **Voice recording**: Browser-based audio recording with WAV format

### 📚 **Data Management**
- **Batch processing**: Fetch articles from API and process them offline
- **PDF processing**: Extract text from PDF files (optional, uses PyPDF2)
- **Metadata extraction**: Automatically categorizes content (magazine/doha_book)
- **Single file storage**: All data stored in `latest.json` files

### 💾 **Storage**
- **Cosmos DB integration**: Stores chat history and feedback
- **Session management**: Each conversation has a unique session ID
- **Message persistence**: All messages saved with timestamps
- **Feedback tracking**: Feedback linked to specific messages

## 🏗️ Architecture

### **Backend (FastAPI)**
```
app/
├── main.py              # FastAPI app, routes, middleware
├── routers/
│   └── chat.py         # API endpoints (chat, feedback, STT, TTS)
├── services/
│   ├── chat.py         # RAG orchestration, conversation logic
│   ├── retrieval.py   # Semantic search, hybrid search
│   ├── embeddings.py   # Text embedding generation
│   ├── storage.py      # Cosmos DB operations
│   └── api_client.py  # Doha Magazine API integration
└── utils/
    ├── pdf_processor.py  # PDF text extraction
    └── url_extractor.py  # URL content extraction (optional)
```

### **Frontend (HTML/JavaScript)**
```
app/static/
└── index.html          # Single-page chat interface
```

### **Data Processing**
```
scripts/
├── save_api_to_json.py      # Fetch from API → save to JSON
├── process_articles.py      # Process JSON → extract metadata + PDFs
└── run_batch_processing.py  # Run both scripts
```

### **Data Storage**
```
data/
├── raw/
│   └── latest.json         # Raw API data (264 articles)
└── cleaned/
    └── latest.json         # Processed data with metadata
```

## 🚀 Quick Start

### **1. Install Dependencies**
```bash
pip install -r requirements.txt
```

### **2. Configure Environment**
Create a `.env` file with:
```env
# Azure OpenAI
AZURE_OPENAI_ENDPOINT=your_endpoint
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=your_embedding_model
AZURE_OPENAI_CHAT_DEPLOYMENT=your_chat_model

# Cosmos DB
COSMOS_ENDPOINT=your_cosmos_endpoint
COSMOS_KEY=your_cosmos_key
COSMOS_DB=dm_chat

# Doha Magazine API
DOHA_API_ENDPOINT=
DOHA_API_USERNAME=your_username
DOHA_API_PASSWORD=your_password
```

### **3. Prepare Data (Optional)**
If you want to fetch fresh data from API:
```bash
# Run full pipeline
python scripts/run_batch_processing.py

# Or run individually:
python scripts/save_api_to_json.py        # Fetch from API
python scripts/process_articles.py        # Process articles
```

### **4. Start Server**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload
```

### **5. Access Chatbot**
Open browser: `http://localhost:8010`

## 📡 API Endpoints

### **Chat**
- `POST /api/chat` - Send message, get AI response
- `GET /api/chat/history?session_id={id}` - Get conversation history

### **Feedback**
- `POST /api/feedback` - Submit thumbs up/down
- `GET /api/feedback/statistics/{session_id}` - Get feedback stats
- `POST /api/feedback/statistics/{session_id}/update` - Force update stats
- `POST /api/feedback/statistics/{session_id}/recalculate` - Recalculate stats

### **Voice**
- `POST /api/stt` - Speech-to-Text (upload WAV audio)
- `POST /api/tts` - Text-to-Speech (get MP3 audio)

### **Health**
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation

## 🔍 How It Works

### **1. User Asks Question**
User types question in Arabic → Frontend sends to `/api/chat`

### **2. Retrieval**
- Query converted to embedding vector
- Searches through article embeddings (title + content + PDF)
- Finds top 8 most relevant articles using cosine similarity
- Combines semantic + keyword matching (hybrid search)

### **3. Context Building**
- Retrieves conversation history from Cosmos DB
- Formats relevant articles as context
- Enhances query with conversation context

### **4. Response Generation**
- Sends context + history + query to Azure OpenAI
- LLM generates Arabic response based on retrieved content
- Returns answer with source citations

### **5. Storage**
- Saves user message and assistant response to Cosmos DB
- Links messages to session ID
- Enables conversation continuity

## 📁 Data Flow

```
Doha Magazine API
    ↓
save_api_to_json.py
    ↓
data/raw/latest.json (264 articles)
    ↓
process_articles.py
    ↓
data/cleaned/latest.json (with metadata + PDF content)
    ↓
Chatbot reads from latest.json
    ↓
Semantic search finds relevant articles
    ↓
LLM generates answer
```

## 🛠️ Technologies

- **Backend**: FastAPI (Python)
- **AI/ML**: Azure OpenAI (GPT-4, Embeddings)
- **Database**: Azure Cosmos DB
- **Search**: Semantic search with embeddings + keyword matching
- **Voice**: Whisper (STT), Edge-TTS (TTS)
- **PDF Processing**: PyPDF2
- **Frontend**: HTML, JavaScript, Tailwind CSS

## 📝 Key Components

### **Retrieval System** (`app/services/retrieval.py`)
- Hybrid search: semantic + keyword matching
- Embedding-based similarity search
- Combines content from API, PDFs, and URLs

### **Chat Service** (`app/services/chat.py`)
- RAG orchestration
- Conversation memory management
- Query enhancement with context
- Arabic dialect support

### **Storage Service** (`app/services/storage.py`)
- Cosmos DB integration
- Session management
- Feedback tracking and statistics

### **Batch Processing** (`scripts/`)
- Fetches articles from API
- Processes and enriches data
- Extracts PDF content (optional)
- Saves to JSON files

## ⚙️ Configuration

### **PDF Processing**
Enable PDF extraction:
```bash
set PROCESS_PDFS=true
python scripts/process_articles.py
```

### **Backup Files**
Disable timestamped backups:
```bash
set SAVE_BACKUP=false
python scripts/save_api_to_json.py
```

## 📊 Data Structure

### **Raw Article** (`data/raw/latest.json`)
```json
{
  "id": 2626,
  "title": "Article Title",
  "url": "http://...",
  "content": "Article text...",
  "summary": "Summary...",
  "language": "ar",
  "created": "2021-10-06",
  "author_name": "admin"
}
```

### **Processed Article** (`data/cleaned/latest.json`)
```json
{
  "id": 2626,
  "title": "Article Title",
  "url": "http://...",
  "content": "Article text...",
  "content_type": "magazine",  // or "doha_book"
  "pdf_content": null,          // PDF text if processed
  "pdf_path": null,            // Path to PDF if found
  "processing_timestamp": "2025-11-23T14:16:20"
}
```

## 🎨 Frontend Features

- **Arabic RTL interface**: Right-to-left layout
- **Real-time chat**: Instant message display
- **Voice recording**: Microphone button for audio input
- **Text-to-speech**: 🔊 button to hear responses
- **Feedback buttons**: 👍 👎 on assistant messages
- **Typing indicator**: Shows when AI is thinking
- **Source links**: Clickable links to original articles

## 🔒 Error Handling

- **Graceful degradation**: Chatbot works even if some features fail
- **Exception handling**: All endpoints protected with try/catch
- **Fallback mechanisms**: Falls back to raw data if cleaned unavailable
- **User-friendly errors**: Returns helpful messages instead of crashes

## 📈 Performance

- **Fast startup**: No batch processing delays
- **Efficient search**: Embedding cache for faster retrieval
- **Optimized queries**: Context-aware query enhancement
- **Local data**: Reads from JSON files (no API calls during chat)

## 🎯 Use Cases

1. **Search articles**: "ما هي أحدث المقالات عن الأدب العربي؟"
2. **Find interviews**: "أعطني حوار مع كاتب"
3. **Explore books**: "ما هي الكتب المتوفرة؟"
4. **Ask questions**: "ماذا يقول هذا المقال عن الثقافة؟"
5. **Follow-up**: "نفس الكاتب، ما هي مقالاته الأخرى؟"

## 📦 Requirements

See `requirements.txt` for full list. Key dependencies:
- FastAPI
- Azure OpenAI SDK
- Azure Cosmos DB SDK
- PyPDF2 (for PDF processing)
- BeautifulSoup4 (for HTML parsing)
- Whisper (for STT)
- Edge-TTS (for TTS)

## 🚦 Status

✅ **Working Features:**
- Chat with RAG
- Feedback system
- Conversation history
- Semantic search
- Voice input/output
- Batch data processing
- PDF processing (optional)

## 📞 Support

For issues or questions, check:
- API documentation: `http://localhost:8010/docs`
- Health check: `http://localhost:8010/health`

---

**Built for Doha Magazine** - Exploring Arabic culture and literature through AI

