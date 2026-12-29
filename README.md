# LegalEase AI – Legal Document Intelligence

LegalEase AI is a Generative AI-based legal document intelligence platform designed to simplify complex legal documents and provide evidence-based legal information with traceable citations.

## Overview

Legal documents often contain lengthy clauses and complex terminology. LegalEase AI combines document processing, Hybrid Retrieval-Augmented Generation (RAG), and large language models to help users understand legal documents and retrieve relevant information.

## Core Features

- User authentication using JWT
- Legal PDF upload and text extraction
- Document summarization and analysis
- Document-specific question answering
- Hybrid keyword and semantic retrieval
- Source citations
- Legal document comparison
- Account-specific document access

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Backend | Python, FastAPI |
| Database | MongoDB Atlas |
| Authentication | JWT |
| Language models | Gemini, Llama via Ollama |
| AI integration | LangChain |
| Workflow orchestration | LangGraph |
| Embeddings | Sentence Transformers |
| Vector database | ChromaDB |
| Keyword retrieval | BM25 |
| Ranking fusion | Reciprocal Rank Fusion (RRF) |
| PDF processing | PyMuPDF, Tesseract OCR |
| Planned cloud deployment | AWS |

## System Architecture

```mermaid
flowchart TD
    A[React frontend] --> B[FastAPI backend]
    B --> C[JWT authentication]
    B --> D[MongoDB Atlas]
    B --> E[LangGraph workflow]
    E --> F[Hybrid retrieval]
    F --> G[BM25 keyword search]
    F --> H[ChromaDB semantic search]
    G --> I[Reciprocal Rank Fusion]
    H --> I
    I --> J[Gemini or Llama]
    J --> K[Response with citations]
```

## Hybrid RAG Methodology

### Document indexing

1. Extract text from uploaded PDFs using PyMuPDF or Tesseract OCR.
2. Divide extracted text into smaller chunks.
3. Generate embeddings using Sentence Transformers.
4. Store embeddings in ChromaDB and prepare text for keyword retrieval.

### Question answering

1. Receive the user's question.
2. Retrieve candidate passages using BM25 keyword search and semantic vector search.
3. Combine the ranked results using Reciprocal Rank Fusion.
4. Provide relevant passages to the language model as context.
5. Generate an answer with source citations.

Cross-encoder reranking is a planned enhancement that will evaluate question-passage pairs to improve the ranking of retrieved passages.

## Legal Knowledge Base

The initial knowledge base covers:

- Indian Contract Act, 1872
- Consumer Protection Act, 2019
- Information Technology Act, 2000

Official source: [India Code](https://www.indiacode.nic.in/)

## Preliminary Evaluation

| Metric | Reported result |
|---|---|
| Test query | Requirements of a valid contract |
| Retrieved chunks evaluated | 5 |
| Relevant chunks | 3 |
| Precision@5 | 60% |

Precision@5 = 3 / 5 = 0.60.

This is a preliminary retrieval result from a single query, not a measure of overall chatbot accuracy. Broader evaluation is required.

## Getting Started

Expected prerequisites include Python, Node.js, MongoDB Atlas, the relevant model credentials or local Ollama setup, and Tesseract OCR for scanned PDFs.

Repository-specific installation commands, dependency files, environment variable names and startup instructions should be added after checking the actual source code. Do not commit API keys or database credentials to version control.

## Future Enhancements

- Cross-encoder reranking
- Section-aware legal document chunking
- Improved citation validation and contract risk analysis
- Legal document drafting and downloadable reports
- Deadline tracking
- Multilingual support and voice assistance
- AWS deployment
- Comprehensive evaluation of precision, recall, citation accuracy, answer faithfulness and response latency

## Limitations

- The initial statutory knowledge base is limited to three Indian Acts.
- Retrieval and generated responses may contain errors or omit relevant context.
- OCR quality depends on the quality of scanned documents.
- Comprehensive evaluation and advanced reranking remain planned work.

## Disclaimer

LegalEase AI is intended for legal information and document assistance. It does not provide professional legal advice or replace a qualified legal professional. Users should verify important information against authoritative legal sources.

## Project Team

- Lokrey Latika
- Sai Siri

**Project Guide:** Dr. Sandeep Chitreddy

## References

- [India Code](https://www.indiacode.nic.in/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [LangChain](https://docs.langchain.com/)
- [ChromaDB](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [MongoDB](https://www.mongodb.com/docs/)
- [Ollama](https://ollama.com/)

