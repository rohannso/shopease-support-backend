---
title: ShopEase Support Backend
emoji: 🛍️
colorFrom: purple
colorTo: blue
sdk: docker
app_port: 7860
---

# ShopEase Support Backend

AI-powered customer support chatbot using RAG (Retrieval-Augmented Generation).

## Features
- Hybrid search (BM25 + FAISS)
- Hallucination prevention
- JWT authentication
- 122+ FAQ knowledge base

## API Endpoints

### Health Check (Public)
```
GET /api/chat/health/
```

### Authentication
```
POST /api/auth/signup/
POST /api/auth/login/
```

### Chat (Protected - Requires JWT)
```
POST /api/chat/query/
```

## Tech Stack
- Django + DRF
- LangChain
- GROQ (Llama 3.3)
- FAISS Vector Store
- BM25 Keyword Search