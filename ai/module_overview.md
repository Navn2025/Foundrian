# Foundrian AI Framework

This document describes the AI framework and core technologies powering **Foundrian**.

---

# AI Orchestration

## LangGraph

The core orchestration framework responsible for building multi-agent workflows, managing state, handling conditional execution, parallel processing, checkpoints, retries, and human-in-the-loop interactions.

---

## LangChain

Provides abstractions for prompts, messages, tools, retrievers, output parsers, and integrations with external AI providers.

---

## LangChain Core

Contains the fundamental interfaces and components used by LangGraph and LangChain, including prompts, runnables, messages, and output parsers.

---

## LangChain Community

Provides community-maintained integrations such as document loaders, vector stores, utilities, and external services.

---

# Model Providers

## LangChain OpenAI

Integration with OpenAI models for reasoning, planning, structured outputs, and general-purpose intelligence.

---

## LangChain Google GenAI

Integration with Google's Gemini models for long-context reasoning and multimodal capabilities.

---

## LangChain Anthropic

Integration with Anthropic Claude models for high-quality writing, summarization, and reasoning.

---

## LangChain Groq

Integration with Groq-hosted open-source models optimized for extremely fast inference.

---

# Multi-Model Routing

## LiteLLM

Provides a unified interface for multiple LLM providers.

Supported providers include:

- OpenAI
- Gemini
- Claude
- Groq
- OpenRouter
- Ollama

Allows dynamic model routing, fallback handling, and provider switching without changing application code.

---

# Agent Framework

## PydanticAI

Used for building structured AI agents with strongly typed outputs, validation, retries, and dependency injection.

---

# Model Context Protocol

## FastMCP

Used to build custom MCP servers that expose tools and resources to AI agents.

Examples include:

- GitHub
- Notion
- Financial calculators
- Startup knowledge
- Internal APIs

---

## LangChain MCP Adapters

Allows LangChain and LangGraph agents to communicate with MCP servers.

---

# Search & Research

## Tavily

AI-native search engine optimized for agentic applications.

Used for:

- Market research
- Industry trends
- News
- Competitor discovery

---

## Firecrawl

Extracts clean content from websites and documentation.

Useful for:

- Company websites
- Product documentation
- Landing pages
- Blog articles

---

## Exa

Semantic search engine designed for AI applications.

Useful for:

- Startup discovery
- Technical research
- Academic content
- Similar company search

---

# Database

## PostgreSQL

Primary relational database.

Stores:

- Users
- Projects
- Workspaces
- Generated artifacts
- Agent history
- Conversations

---

## SQLAlchemy

ORM used to interact with PostgreSQL using Python models.

---

## Alembic

Handles database schema migrations and version control.

---

## Psycopg

PostgreSQL database driver.

---

## AsyncPG

High-performance asynchronous PostgreSQL driver.

---

# Memory

## Redis

Used for:

- Session storage
- Agent checkpoints
- Caching
- Background jobs
- Temporary memory

---

## pgvector

Adds vector similarity search support to PostgreSQL.

Useful for:

- Semantic search
- Retrieval-Augmented Generation (RAG)
- Embedding storage

---

## Pinecone

Managed vector database for semantic retrieval and long-term memory.

---

# Backend

## FastAPI

High-performance Python web framework used to expose APIs for the AI system.

---

## Uvicorn

ASGI server used to run the FastAPI application.

---

## Python Multipart

Handles multipart form uploads including files and images.

---

# Background Processing

## ARQ

Redis-based asynchronous task queue.

Used for:

- Long-running AI workflows
- Background document generation
- Report exports
- Scheduled jobs

---

# Utilities

## HTTPX

Asynchronous HTTP client for interacting with external APIs.

---

## Aiofiles

Provides asynchronous file operations.

---

## ORJSON

High-performance JSON serialization and deserialization.

---

## Tenacity

Automatic retries with configurable retry strategies for external APIs.

---

# Logging

## Loguru

Structured logging framework for application and agent logs.

---

## Rich

Improved terminal output with tables, progress bars, syntax highlighting, and debugging utilities.

---

# Observability

## LangSmith

Monitors and traces:

- Agent execution
- Tool calls
- Model responses
- Token usage
- Performance

---

# Testing

## Pytest

Primary testing framework.

---

## Pytest AsyncIO

Testing support for asynchronous code.

---

## Pytest Coverage

Measures test coverage across the project.

---

# Code Quality

## Ruff

Fast Python linter and formatter.

---

## Black

Automatic code formatter.

---

## MyPy

Static type checking for Python.

---

## Pre-Commit

Runs automated checks before each Git commit including formatting, linting, and testing.

---

# Architecture Overview

```text
                          User
                            │
                            ▼
                         FastAPI
                            │
                            ▼
                    LangGraph Supervisor
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
   Research Team      Product Team      Engineering Team
        │                   │                   │
        ▼                   ▼                   ▼
  LangChain Tools     AI Agents        AI Agents
        │                   │                   │
        └──────────────┬────┴──────────────┬────┘
                       ▼                   ▼
                  LiteLLM Router      MCP Servers
                       │
        ┌──────────────┼──────────────┬──────────────┐
        ▼              ▼              ▼              ▼
      GPT           Gemini         Claude         Groq
                       │
                       ▼
        Tavily • Firecrawl • Exa Search
                       │
                       ▼
     PostgreSQL • Redis • Pinecone • LangSmith
```

---

# Goal

The AI framework is designed to support scalable, production-grade, multi-agent systems capable of reasoning, planning, researching, collaborating, and generating end-to-end startup artifacts while remaining modular, extensible, and model-agnostic.
