# Stats Pipeline Builder - Production PWA

A production-ready Progressive Web App for automated statistical analysis using multi-agent AI systems.

## 🚀 Quick Start

### Prerequisites
- [Ollama](https://ollama.ai) - LLM inference engine
- Python 3.11+
- Node.js 18+

### Local Development

```bash
# 1. Start Ollama
ollama pull qwen3-coder:30b
ollama serve

# 2. Backend
cd backend
pip install -r requirements.txt
python main.py

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Visit http://localhost:5173

### Docker Deployment

```bash
docker-compose up -d
```

Access at http://localhost

## 📖 Documentation

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Complete deployment guide
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Common issues and solutions
- **[API Docs](http://localhost:8000/api/docs)** - Interactive API documentation

## ✨ Features

### Multi-Agent System
- **Agent 1**: Problem definition & data generation
- **Agent 2**: Pipeline parsing & preprocessing  
- **Agent 3**: Model selection & training
- **Master Agent**: Workflow orchestration

### Production-Ready
- ✅ 70%+ test coverage goal
- ✅ Input validation & output filtering
- ✅ Retry logic & circuit breakers
- ✅ Structured logging
- ✅ Health monitoring

### PWA Features
- ⚡ Offline support
- 📥 Installable on desktop/mobile
- 🚀 Fast with service worker caching

## 🧪 Testing

```bash
cd backend
pytest                              # Run all tests
pytest --cov --cov-report=html     # With coverage
pytest -m unit                      # Unit tests only
```

## 📁 Project Structure

```
LLM_LangGraph_StaticCoach/
├── backend/                 # FastAPI backend
│   ├── agents/             # Multi-agent system
│   ├── middleware/         # Safety & validation
│   ├── utils/             # Logging & resilience
│   ├── tests/             # Test suite
│   ├── main.py           # API server
│   └── requirements.txt
├── frontend/                # React PWA
│   ├── src/
│   ├── public/
│   └── package.json
├── docker-compose.yml      # Docker deployment
├── DEPLOYMENT.md          # Deployment guide
├── TROUBLESHOOTING.md     # Troubleshooting
└── README.md             # This file
```

## 🔧 Configuration

Environment variables (see `.env.sample` files):
- `OLLAMA_URL` - Ollama endpoint (default: http://localhost:11434)
- `OLLAMA_MODEL` - Model name (default: qwen3-coder:30b)
- `LOG_LEVEL` - Logging level (default: INFO)

## 🛡️ Security

- Input sanitization (XSS, SQL injection prevention)
- Output filtering (sensitive data redaction)
- Error message sanitization
- Rate limiting support

## 📄 License

MIT License - see [LICENSE](LICENSE)

## 🙏 Acknowledgments

Built for the **Ready Tensor Agentic AI Developer Certification** program.

---

**Need help?** Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) or join our [Discord](https://discord.gg/readytensor)
