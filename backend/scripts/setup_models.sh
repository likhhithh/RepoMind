#!/bin/bash
# Pull required Ollama models for RepoMind
set -e

OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"

echo "Pulling Ollama models..."

# Code LLM
curl -s -X POST "$OLLAMA_URL/api/pull" \
  -H "Content-Type: application/json" \
  -d '{"name": "codellama:13b"}' \
  | grep -E '"status"' | tail -1

# Embedding model
curl -s -X POST "$OLLAMA_URL/api/pull" \
  -H "Content-Type: application/json" \
  -d '{"name": "nomic-embed-text"}' \
  | grep -E '"status"' | tail -1

echo "Models ready."
