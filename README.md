# 🍽️ AI Restaurant Recommender (RAG-Based)

A location-aware, Retrieval-Augmented Generation (RAG) restaurant recommendation system. It fetches live restaurant listings, ratings, and reviews from the web (including Zomato and Swiggy), caches them in a vector database for fast semantic search, and uses an LLM to generate tailored recommendations with direct redirect links.

## ✨ Features

- **Natural Language Search:** Find restaurants by vibe, cravings, or occasion (e.g., _"Quiet cafe with good coffee and Wi-Fi"_).
- **Location-Aware Retrieval:** Auto-detects user location via browser geolocation or manual area input.
- **Hybrid RAG Architecture:** Checks local vector cache first; fetches fresh web data on cache misses.
- **Review Highlights:** Summarizes real user reviews to explain _why_ a restaurant matches your query.
- **Direct Redirects:** One-click links to view full menus and order directly on Zomato or Swiggy.

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, `httpx`
- **Frontend:** React (Vite), Tailwind CSS
- **RAG & AI:** ChromaDB (Vector Store), Gemini / OpenAI API (LLM & Embeddings)
- **Data Retrieval:** Tavily / Serper Search API (or Managed Scraping API)
