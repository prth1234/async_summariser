# Framework Architecture & Visual Guide

## System Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Client Applications                                  │
│  (Web, Mobile, CLI, Batch Processing, Integration)                          │
└────────────────────────────┬─────────────────────────────────────────────────┘
                             │
                   POST /submit
                   GET /status/{id}
                   GET /result/{id}
                             │
┌────────────────────────────▼─────────────────────────────────────────────────┐
│                           FastAPI Server                                     │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │  Route Layer                                                           │ │
│  │  • /submit (Summarization)                      [Original Endpoint]   │ │
│  │  • /api/v1/translate (Translation)             [New Endpoint]         │ │
│  │  • /api/v1/extract (Extraction)                [New Endpoint]         │ │
│  │  • /api/v1/classify (Classification)           [New Endpoint]         │ │
│  │  • /api/v1/info (Framework Info)               [New Endpoint]         │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└────────┬───────────────┬────────────────┬──────────────────┬─────────────────┘
         │               │                │                  │
         └───────────────┴────────────────┼──────────────────┘
                         │                │
                ┌────────▼──────┐    ┌────▼─────────┐
                │  PostgreSQL   │    │  Redis Cache│
                │  (Job Table)  │    │  (Results)  │
                └───────────────┘    └──────────────┘
                         ▲
                         │
                    Queue Job
                         │
┌────────────────────────▼─────────────────────────────────────────────────────┐
│                       Celery Task Queue (Redis)                             │
│                      (Background Processing)                                │
└────────────────────────┬─────────────────────────────────────────────────────┘
                         │
        ┌────────────────┴────────────────┐
        │                                 │
┌───────▼─────────────┐    ┌──────────────▼──────────────┐
│  Celery Worker #1   │    │    Celery Worker #2         │
│                     │    │                             │
│  ┌────────────────┐ │    │  ┌──────────────────────┐  │
│  │ Processing    │ │    │  │ Processing Pipeline  │  │
│  │ Pipeline      │ │    │  │                      │  │
│  │               │ │    │  │  • Fetch Content     │  │
│  │ • Fetch       │ │    │  │  • LLM Processing    │  │
│  │ • LLM Process │ │    │  │  • Cache Results     │  │
│  │ • Cache Result│ │    │  │  • Store in DB       │  │
│  │               │ │    │  │                      │  │
│  └───────┬────────┘ │    │  └────────┬─────────────┘  │
│          │          │    │           │                 │
│   ┌──────▼──────┐   │    │    ┌──────▼────────┐       │
│   │ LLM (OpenAI)│   │    │    │ LLM (Ollama)  │       │
│   │ or Ollama   │   │    │    │ (Local)       │       │
│   └─────────────┘   │    │    └───────────────┘       │
└─────────────────────┘    └──────────────────────────────┘
```

---

## Pipeline Flow

```
Input
  │
  ▼
┌─────────────────────────────────────┐
│  ProcessingPipeline                 │
│  .add_processor(processor1)          │
│  .add_processor(processor2)          │
│  .add_processor(processor3)          │
│                                     │
│  await pipeline.execute(input_data) │
└──────────────┬──────────────────────┘
               │
      ┌────────▼────────┐
      │                 │
      ▼                 ▼
  ┌────────────────┐    ┌─────────────────────┐
  │  ProcessingContext  │    Data Flows                    │
  ├────────────────┤    ├─────────────────────┤            │
  │ input_data     │    │ input_data → P1   │ Result 1   │
  │ metadata       │    │ P1 result → P2    │ Result 2   │
  │ results{}      │◄───┤ P2 result → P3    │ Result 3   │
  │ errors[]       │    │ P3 result → Out   │            │
  └────────────────┘    └─────────────────────┘            │
      │
      ├─ .get_result("processor1")
      ├─ .get_result("processor2")  
      ├─ .get_result("processor3")
      └─ .errors
```

---

## Use Case Hierarchy

```
                        ProcessingPipeline
                               ▲
                    ┌──────────┼──────────┐
                    │          │          │
         ┌──────────┴─┐  ┌─────┴──────┐  │
         │ No Caching │  │ With Cache │  │
         └────────────┘  └────────────┘  │
                    ▲          ▲          │
                    │          │          ▼
              Built-in      Custom    Specialized
              Processors    Processors Use Cases
                    │          │          │
        ┌───────────┴──────────┼─────────┬┴──────────────┐
        │                      │         │               │
        ▼                      ▼         ▼               ▼
  ┌──────────────┐      ┌──────────┐ ┌──────────────┬──────────────┬──────────────┐
  │  FetchProc   │      │ Custom1  │ │ Summarization│ Translation  │ Extraction   │
  ├──────────────┤      │ Custom2  │ │              │              │              │
  │ • CacheProc  │      │ Custom3  │ │ + Cache      │ + Cache      │ + Cache      │
  │ • LLMProc    │      │ CustomN  │ │ + Dedupe     │ + Language   │ + Entities   │
  │ • CacheStore │      └──────────┘ │ + Scoring    │ Specific     │ Specific     │
  │ • Custom     │                    └──────────────┴──────────────┴──────────────┘
  │   Processors │
  └──────────────┘
```

---

## Component Interactions

```
┌──────────────────────────────────────────────────────────────┐
│                     API Layer (app/routes.py)                │
│                         + API Extensions                     │
└───────────────────────────┬─────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ Use Case 1   │  │ Use Case 2   │  │ Use Case N   │
│ (Summarize)  │  │(Translate)   │  │ (Classify)   │
├──────────────┤  ├──────────────┤  ├──────────────┤
│ + Execute    │  │ + Execute    │  │ + Execute    │
│ + Error HDL  │  │ + Cache      │  │ + Options    │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └─────────────────┼─────────────────┘
                         │
                         ▼
        ┌────────────────────────────────┐
        │ ProcessingPipeline             │
        │ (app/framework/base.py)        │
        ├────────────────────────────────┤
        │ .add_processor()               │
        │ .execute()                     │
        └────────┬─────────────────────┘
                 │
        ┌────────┴────────┐
        │                 │
        ▼                 ▼
  ┌──────────────┐  ┌──────────────┐
  │ Processor[]  │  │ Context      │
  │              │  │              │
  │ • Fetch      │  │ • input_data │
  │ • LLM        │  │ • results    │
  │ • Cache      │  │ • errors     │
  │ • Store      │  │ • metadata   │
  │ • Custom     │  │              │
  └──────┬───────┘  └─────────┬────┘
         │                    │
         └────────┬───────────┘
                  │
      ┌───────────┼───────────┐
      │           │           │
      ▼           ▼           ▼
   Redis      OpenAI/      PostgreSQL
   Cache      Ollama       Database
```

---

## Data Flow for Summarization

```
1. User Submission
   ┌─────────────────────────┐
   │ POST /submit            │
   │ {"url": "..."}          │
   └────────────┬────────────┘
                │
2. Duplicate Check
   ┌────────────▼────────────┐
   │ Compute content_hash    │
   │ Check Database          │──→[YES] Return existing job_id
   │ Check Redis Cache       │
   └────────────┬────────────┘
                │[NO]
3. Create Job Record
   ┌────────────▼────────────┐
   │ Store in PostgreSQL     │
   │ Status: QUEUED          │
   │ job_id: uuid            │
   └────────────┬────────────┘
                │
4. Queue Task
   ┌────────────▼────────────┐
   │ Celery.send_task()      │
   │ broker: Redis           │
   │ status: QUEUED          │
   └────────────┬────────────┘
                │
5. Return Immediately (202)
   ┌────────────▼────────────┐
   │ {"job_id": "...",       │
   │  "status": "queued"}    │
   └────────────┬────────────┘
                │
────────────────────────────────────────────────
                    [ASYNC PROCESSING]
────────────────────────────────────────────────
                │
6. Worker Picks Up Task
   ┌────────────▼────────────┐
   │ Celery Worker           │
   │ Update status           │──→ PostgreSQL
   │ status: PROCESSING      │
   └────────────┬────────────┘
                │
7. Processing Pipeline
   ┌────────────▼────────────┐
   │ ProcessingPipeline      │
   │                         │
   │ 1. CacheProcessor       │──→ Redis [Cache hit?]
   │    └──→ [YES]──┐        │
   │               ▼        │
   │ 2. FetchProc ─────→────┐
   │               │        │
   │ 3. LLMProc ───┘        ▼
   │               ┌────────────┐
   │ 4. CacheStore│ OpenAI API │
   │               └────────────┘
   │
   └────────────┬────────────┘
                │
8. Store Results
   ┌────────────▼────────────┐
   │ Save to PostgreSQL      │
   │ • summary               │
   │ • status: COMPLETED     │
   │ • processing_time_ms    │
   └────────────┬────────────┘
                │
9. Cache Results
   ┌────────────▼────────────┐
   │ Store in Redis          │
   │ key: cache:{hash}       │
   │ value: {summary, id}    │
   │ ttl: 86400              │
   └────────────┬────────────┘
                │
────────────────────────────────────────────────
                 [CLIENT POLLS]
────────────────────────────────────────────────
                │
10. GET /result/{job_id}
   ┌────────────▼────────────┐
   │ {"job_id": "...",       │
   │  "status": "completed", │
   │  "summary": "...",      │
   │  "processing_time_ms": 2843}
   └────────────┬────────────┘
```

---

## Processor Execution Model

```
Pipeline builds list of processors:
[CacheProcessor, FetchProcessor, LLMProcessor, CacheStoreProcessor]

For each processor:
                    
    ┌── Is it enabled?
    │   └─ NO  → Skip to next
    │   └─ YES → Continue
    │
    ├── Call validate(context)
    │   └─ Returns FALSE → Log error, skip
    │   └─ Returns TRUE  → Continue
    │
    ├── Call process(context)
    │   └─ Exception → Call on_error(), add to errors[], continue
    │   └─ Success  → Set result in context
    │
    ├── Call on_success(context, result)
    │
    └── Continue to next processor
```

---

## Caching Strategy

```
Content Submitted
    │
    ▼
Compute Hash: SHA256(content)
    │
    ▼
┌─────────────────────────┐
│ Check Redis Cache       │
│ key: cache:{hash}       │
└──────┬──────────────────┘
       │
       ├─ Cache HIT ──┐
       │              │
       │              ▼
       │         Return cached result
       │         status: COMPLETED
       │         cached: TRUE
       │
       └─ Cache MISS
              │
              ▼
         Process content:
         1. Fetch
         2. LLM processing
         3. Store result
              │
              ▼
         Store in Cache:
         redis.setex(
           f"cache:{hash}",
           86400,  # TTL
           json.dumps(result)
         )
         
Next identical submission:
    │
    ▼
Compute Hash: SHA256(content)
    │
    ▼
Check Redis ──→ HIT (instant)
Return cached result
```

---

## Error Handling Flow

```
Exception in Processor
    │
    ▼
┌──────────────────────────┐
│ Catch Exception          │
│ in Pipeline.execute()    │
└──────┬───────────────────┘
       │
       ├─────────────────────────────┐
       │                             │
       ▼                             ▼
   Add to         Call processor.on_error()
   context.errors
       │
       └────────────┬────────────────┘
                    │
              Continue to next processor
              (don't stop pipeline)
                    │
                    ▼
              Return context with:
              • errors = ["error1", "error2"]
              • results = {...}
              
Final check:
if context.errors:
    raise Exception(context.errors[0])
```

---

## Processor Extension Points

```
┌─────────────────────────────────────┐
│     Your Custom Processor           │
├─────────────────────────────────────┤
│                                     │
│  ✓ async validate()                │
│    (Optional validation logic)      │
│                                     │
│  ✓ async process()                 │
│    (Main processing logic)          │
│                                     │
│  ✓ async on_success()              │
│    (Post-processing/side-effects)   │
│                                     │
│  ✓ async on_error()                │
│    (Error handling/cleanup)         │
│                                     │
│  ✓ Storage (Redis, DB, Files)      │
│  ✓ External APIs                   │
│  ✓ Complex Business Logic           │
│  ✓ ML Models, Analysis              │
│                                     │
└─────────────────────────────────────┘
```

---

## Performance Considerations

```
Parallelization:
┌────────[Input]────────┐
│                       │
├──→ Worker #1 ──→ Result1
├──→ Worker #2 ──→ Result2
├──→ Worker #3 ──→ Result3
│                       │
└────────[Merge]────────┘

Caching Impact:
Without Cache: 100 identical requests = ~5 seconds each (500 seconds total)
With Cache:    1st request = 5 seconds, 99 remaining = instant (5.01 seconds total)

Pipeline Optimization:
┌────────────────────────────────────┐
│ Sequential: A → B → C = 3 + 5 + 2 = 10s
├────────────────────────────────────┤
│ Parallel*:  A ║ B ║ C = max(3, 5, 2) = 5s
├────────────────────────────────────┤
│ Smart:      Cache → (A ║ B ║ C) = depends on cache hit
└────────────────────────────────────┘
*Not implemented in base framework, but possible
```

---

## File Dependency Graph

```
.
├── app/
│   ├── framework/
│   │   ├── __init__.py
│   │   └── base.py ◄──┬─ PipelineProcessor (base)
│   │                  │
│   ├── processors.py ◄┤ Concrete Processors
│   │                  │
│   ├── use_cases/ ────┤
│   │   ├── summarization_uc.py
│   │   ├── translation_uc.py
│   │   ├── extraction_uc.py
│   │   └── classification_uc.py
│   │
│   ├── api_extensions.py ◄─ Use Cases + Routers
│   │
│   ├── main.py ◄─ Imports api_extensions
│   ├── routes.py
│   ├── models.py ◄─ SQLAlchemy models
│   ├── database.py
│   ├── llm.py ◄─ LLM integration
│   ├── fetcher.py ◄─ URL fetching
│   ├── cache.py
│   ├── worker.py
│   ├── celery_app.py
│   └── redis_client.py
│
├── examples.py ◄─ Demonstrates Use Cases
│
├── README.md ◄─ Main documentation
├── FRAMEWORK.md ◄─ Developer guide
├── QUICKSTART.md ◄─ Quick reference
└── ARCHITECTURE.md ◄─ This file
```

---

This visual guide shows how all components fit together. For detailed implementation, see [FRAMEWORK.md](FRAMEWORK.md).
