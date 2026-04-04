# Documentation Index & Getting Started

Welcome! This document guides you through all available documentation.

---

## 📚 Documentation Guide

### For First-Time Users: Start Here

1. **[QUICKSTART.md](QUICKSTART.md)** (5 minutes)
   - Quick setup (Docker and local)
   - Common tasks (summarize, translate, extract, classify)
   - Testing and debugging commands
   - Troubleshooting basics

2. **[README.md](README.md)** (15 minutes)
   - Introduction to 4 reusable use cases
   - API spec for all endpoints
   - Architecture overview
   - Environment configuration

### For Developers: Building Custom Features

3. **[FRAMEWORK.md](FRAMEWORK.md)** (30 minutes)
   - Core concepts (PipelineProcessor, ProcessingPipeline, ProcessingContext)
   - Built-in processors (CacheProcessor, FetchProcessor, LLMProcessor, etc.)
   - Creating custom processors
   - Building custom use cases
   - API integration patterns
   - Best practices and troubleshooting

4. **[ARCHITECTURE.md](ARCHITECTURE.md)** (20 minutes)
   - Visual diagrams of system architecture
   - Pipeline flow visualization
   - Component interactions
   - Data flow for summarization
   - Processor execution model
   - Caching strategy
   - Error handling flow
   - Performance considerations

### For Examples: Learning by Doing

5. **[examples.py](examples.py)** (Interactive)
   - Example 1: Basic Summarization
   - Example 2: Translation (multiple languages)
   - Example 3: Information Extraction (entities, dates, contacts)
   - Example 4: Content Classification
   - Example 5: Custom Pipeline Building
   - Example 6: Error Handling Patterns

   Run with: `python -m examples`

---

## 📋 Quick Navigation

### I want to...

**...get started quickly**
→ [QUICKSTART.md](QUICKSTART.md)

**...understand the architecture**
→ [README.md](README.md) → [ARCHITECTURE.md](ARCHITECTURE.md)

**...build a custom processor**
→ [FRAMEWORK.md](FRAMEWORK.md) (Creating Custom Processors section)

**...add a new API endpoint**
→ [FRAMEWORK.md](FRAMEWORK.md) (API Integration section)

**...create a new use case**
→ [FRAMEWORK.md](FRAMEWORK.md) (Building Use Cases section)

**...see working examples**
→ Run [examples.py](examples.py)

**...troubleshoot an issue**
→ [QUICKSTART.md](QUICKSTART.md) (Troubleshooting) or [FRAMEWORK.md](FRAMEWORK.md) (Troubleshooting)

**...understand the data flow**
→ [ARCHITECTURE.md](ARCHITECTURE.md) (Diagrams section)

---

## 🏗️ Framework Structure

```
Summarisation/
│
├── 📄 Documentation
│   ├── README.md            ← Main docs (use cases, API, setup)
│   ├── QUICKSTART.md        ← 5-minute quick start
│   ├── FRAMEWORK.md         ← Developer guide (detailed)
│   ├── ARCHITECTURE.md      ← Visual diagrams
│   └── INDEX.md             ← This file
│
├── 💻 Application Code
│   ├── app/
│   │   ├── framework/       ← Core framework abstractions
│   │   │   ├── __init__.py
│   │   │   └── base.py      ← PipelineProcessor, ProcessingPipeline
│   │   │
│   │   ├── use_cases/       ← Reusable use cases
│   │   │   ├── summarization_uc.py
│   │   │   ├── translation_uc.py
│   │   │   ├── extraction_uc.py
│   │   │   └── classification_uc.py
│   │   │
│   │   ├── processors.py    ← Built-in processors
│   │   │
│   │   ├── api_extensions.py ← Extended API routes
│   │   │
│   │   ├── main.py          ← FastAPI app
│   │   ├── routes.py        ← Core routes
│   │   ├── llm.py           ← LLM integration
│   │   ├── fetcher.py       ← URL content fetcher
│   │   ├── cache.py         ← Caching utilities
│   │   ├── models.py        ← SQLAlchemy models
│   │   ├── database.py      ← DB setup
│   │   ├── worker.py        ← Celery tasks
│   │   ├── celery_app.py
│   │   ├── redis_client.py
│   │   ├── config.py        ← Settings
│   │   ├── schemas.py       ← Validation schemas
│   │   └── exceptions.py    ← Error handling
│   │
│   ├── examples.py          ← Working examples (run this!)
│   │
│   ├── alembic/             ← Database migrations
│   ├── docker-compose.yml   ← Docker setup
│   └── requirements.txt     ← Python dependencies
```

---

## 🚀 Common Workflows

### Workflow 1: Setup and First Test (5 minutes)

```bash
1. Read:  QUICKSTART.md (Setup section)
2. Run:   docker compose up --build
   OR:    Local setup commands
3. Test:  curl http://localhost:8000/docs
4. Run:   examples.py
```

### Workflow 2: Add New API Endpoint (30 minutes)

```bash
1. Read:    FRAMEWORK.md (API Integration section)
2. Look at: app/api_extensions.py (examples)
3. Create: Your endpoint in api_extensions.py
4. Test:   http://localhost:8000/docs
5. Run:    Test with curl or Python
```

### Workflow 3: Create Custom Processor (1 hour)

```bash
1. Read:   FRAMEWORK.md (Creating Custom Processors)
2. Review: Built-in examples in app/processors.py
3. Write:  Your processor in app/processors.py
4. Test:   Using manual pipeline in examples.py
5. Debug:  Use structured logging
```

### Workflow 4: Add New Use Case (45 minutes)

```bash
1. Read:    FRAMEWORK.md (Building Use Cases)
2. Study:   app/use_cases/summarization_uc.py
3. Copy:    Template to create new use case
4. Import:  In app/use_cases/__init__.py
5. Export:  In app/api_extensions.py
6. Test:    New endpoint in API docs
```

### Workflow 5: Deploy to Production (2 hours)

```bash
1. Read:      README.md (Environment Variables)
2. Update:    .env with production settings
3. Configure: Database, Redis, LLM provider
4. Deploy:    Using docker compose or K8s
5. Monitor:   Check /metrics and logs
6. Scale:     Add more Celery workers if needed
```

---

## 🎯 Key Concepts at a Glance

### Framework Hierarchy
```
ProcessingPipeline
    ├─ PipelineProcessor (base class)
    │   ├─ validate(context) → bool
    │   ├─ process(context) → result
    │   ├─ on_success(context, result)
    │   └─ on_error(context, error)
    │
    └─ ProcessingContext
        ├─ input_data
        ├─ metadata
        ├─ results dict
        └─ errors list
```

### Built-in Processors
```
CacheProcessor    → Check Redis cache
FetchProcessor    → Fetch URL or use text
LLMProcessor      → Process with LLM
CacheStoreProcessor → Store in Redis
```

### Use Cases
```
SummarizationUseCase    → Summarize content
TranslationUseCase      → Translate to target language
ExtractionUseCase       → Extract entities/dates/contacts
ClassificationUseCase   → Classify into categories
```

---

## 📖 Documentation Map

```
Getting Started
├─ QUICKSTART.md
│  ├─ 5-Minute Setup
│  ├─ Common Tasks
│  └─ Troubleshooting
│
Architecture & Concepts
├─ README.md
│  ├─ System Architecture
│  ├─ 4 Use Cases
│  └─ API Reference
│
├─ ARCHITECTURE.md
│  ├─ System Diagram
│  ├─ Pipeline Flow
│  ├─ Component Interactions
│  └─ Visual Guides
│
Developer Guide
├─ FRAMEWORK.md
│  ├─ Core Concepts
│  ├─ Creating Processors
│  ├─ Building Use Cases
│  ├─ API Integration
│  ├─ Best Practices
│  └─ Troubleshooting
│
Learning by Example
└─ examples.py
   ├─ Summarization
   ├─ Translation
   ├─ Extraction
   ├─ Classification
   ├─ Custom Pipeline
   └─ Error Handling
```

---

## 🔗 Cross-References

### Understanding the Framework
1. Start: [ARCHITECTURE.md](ARCHITECTURE.md) - Diagrams
2. Concepts: [FRAMEWORK.md](FRAMEWORK.md) - Core Concepts section
3. Implementation: [app/framework/base.py](app/framework/base.py)

### Building Something New
1. Examples: [examples.py](examples.py)
2. Guide: [FRAMEWORK.md](FRAMEWORK.md) - Building Use Cases section
3. Reference: [app/use_cases/](app/use_cases/) - Look at existing code

### Troubleshooting
1. Quick: [QUICKSTART.md](QUICKSTART.md) - Troubleshooting section
2. Detailed: [FRAMEWORK.md](FRAMEWORK.md) - Troubleshooting section
3. Logs: Check `docker compose logs -f` or console output

---

## 📊 Complexity Levels

### Beginner (Using existing use cases)
- 🟢 Green: No coding needed
- Files: [README.md](README.md), [QUICKSTART.md](QUICKSTART.md)
- Examples: Using API endpoints, calling use cases from Python

### Intermediate (Adding new endpoints)
- 🟡 Yellow: Some coding required
- Files: [app/api_extensions.py](app/api_extensions.py), [FRAMEWORK.md](FRAMEWORK.md)
- Examples: Creating new API routes, combining existing processors

### Advanced (Custom processors & pipelines)
- 🔴 Red: Significant coding required
- Files: [FRAMEWORK.md](FRAMEWORK.md), [app/framework/base.py](app/framework/base.py)
- Examples: Writing custom processors, building new use cases, extending framework

---

## 🎓 Learning Path

**Time Commitment: ~2 hours for basics, 1 day for advanced**

### Quick Path (30 minutes)
```
1. Read QUICKSTART.md
2. Run: docker compose up
3. Test: Curl API endpoints
4. Explore: http://localhost:8000/docs
→ Ready to use framework!
```

### Full Path (2 hours)
```
1. Read README.md (15 min)
2. Read ARCHITECTURE.md (20 min)
3. Run examples.py (15 min)
4. Read FRAMEWORK.md sections:
   - Core Concepts (10 min)
   - API Integration (10 min)
5. Try modifying examples.py (20 min)
→ Ready to build features!
```

### Expert Path (1 day)
```
1. Full Path above (2 hours)
2. Study FRAMEWORK.md completely (1 hour)
3. Review app/framework/base.py (30 min)
4. Review app/processors.py (30 min)
5. Review app/use_cases/ (30 min)
6. Build custom processor (1 hour)
7. Build custom use case (1 hour)
→ Expert-level framework knowledge!
```

---

## ❓ FAQ

**Q: Where do I start?**
A: [QUICKSTART.md](QUICKSTART.md) to get running, then [README.md](README.md) to understand the system.

**Q: How do I add a new use case?**
A: [FRAMEWORK.md](FRAMEWORK.md) - "Building Use Cases" section, then check [app/use_cases/summarization_uc.py](app/use_cases/summarization_uc.py) for reference.

**Q: How do I create a custom processor?**
A: [FRAMEWORK.md](FRAMEWORK.md) - "Creating Custom Processors" section with examples.

**Q: What's the difference between a processor and a use case?**
A: Processor = single unit (fetch, LLM, cache). Use Case = combines multiple processors for a specific task.

**Q: Can I run this without Celery?**
A: Yes! Use cases can run directly without Celery. Celery is only needed for async job processing via API.

**Q: What LLMs are supported?**
A: OpenAI API (GPT-4o, GPT-3.5) and Ollama (local models like Llama, Mistral).

**Q: Is caching required?**
A: No, but recommended. Cache improves performance for repeated content by 1000x+.

---

## 🔧 Maintenance

### File Organization
- Documentation in root directory (*.md files)
- Source code in `app/` directory
- Examples in `examples.py`
- Database migrations in `alembic/`

### Adding New Documentation
1. Use Markdown format
2. Include code examples
3. Link to related documentation
4. Add to this index

### Code Organization
- Framework: `app/framework/`
- Use Cases: `app/use_cases/`
- Processors: `app/processors.py`
- API Routes: `app/routes.py` + `app/api_extensions.py`

---

## 📞 Support

- Code Issues: Check [FRAMEWORK.md](FRAMEWORK.md) - Troubleshooting
- Architecture Questions: See [ARCHITECTURE.md](ARCHITECTURE.md)
- API Help: Use `http://localhost:8000/docs` (interactive API documentation)
- Examples: Run [examples.py](examples.py)

---

**Last Updated:** April 2026  
**Framework Version:** 1.0.0  
**Status:** Production Ready ✅

Happy building! 🚀
