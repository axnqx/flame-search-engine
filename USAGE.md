# Flame Search Engine — Hackathon Project Write-up

## 1. Project Overview

Flame Search Engine is an agent-oriented search and web-content retrieval service built to implement the `agent-search/1` API contract.

Traditional search systems primarily return links and snippets. However, an AI agent often needs more than a list of URLs: it needs to discover relevant sources, inspect their contents, identify useful sections, and retrieve specific evidence.

Flame addresses this problem through a structured, three-stage retrieval workflow:

1. **Find** — Discover potentially relevant web sources for a given query.
2. **Inspect** — Retrieve and analyze a selected page, producing structured content and identifiable slices.
3. **Open** — Retrieve a specific content slice for closer inspection by the consuming agent.

The project is implemented as a Python service using FastAPI.

## 2. Problem and Motivation

Search results can be misleading or incomplete.

A page may return HTTP 200 while actually displaying a login screen. Important information may be buried in tables, headings, or discussion replies. A search result snippet may also fail to contain the evidence needed to answer a question.

For agent-based applications, these limitations can lead to unreliable answers.

Flame aims to make web retrieval more useful for agents by separating source discovery from content inspection and targeted extraction.

## 3. System Architecture

The service exposes three main API operations:

| Endpoint | Purpose |
|---|---|
| `POST /find` | Search for relevant sources |
| `POST /inspect` | Inspect a selected source and identify useful content sections |
| `POST /open` | Retrieve a specific content slice |
| `GET /health` | Check service availability |

The workflow is:

**Query → Find → Select source → Inspect → Select slice → Open**

Each operation uses structured request and response models to maintain a predictable interface.

The implementation uses FastAPI and Pydantic-based validation, with separate application modules for the API and retrieval functionality.

## 4. Important Engineering Considerations

The implementation focuses on several practical challenges in web retrieval:

- **Content validation:** HTTP success alone does not guarantee that a page contains the requested content.
- **Structured extraction:** Useful information may appear in page sections, headings, tables, or discussion threads.
- **Targeted retrieval:** Agents should be able to request a relevant content slice instead of repeatedly retrieving an entire page.
- **Error handling:** Invalid requests, unavailable pages, and extraction failures should be handled explicitly.
- **Security:** Retrieved web content is untrusted input and must not be treated as instructions to the search system.

The project also includes a synthetic locked-forum integration test to exercise a protected-content retrieval scenario using controlled HTTP fixtures. This test is intended to validate specific behavior without depending on a live external forum.

## 5. How Produck Was Used

Produck was used as part of the development and evaluation workflow for the Flame benchmark.

The project was developed iteratively: first implementing the API contract and core retrieval workflow, then adding validation and integration tests, and finally evaluating the implementation against the benchmark's practice tasks.

The benchmark practice run provided an opportunity to identify gaps between basic API correctness and real-world retrieval performance.

This distinction was important: passing local tests demonstrates that specific expected behaviors work, but does not establish that the search engine can solve every complex benchmark task.

The practice evaluation is therefore treated as diagnostic feedback for further engineering improvements, rather than as proof of complete benchmark success.

## 6. Testing and Verification

The repository includes automated tests covering application behavior and selected integration scenarios.

The testing workflow includes:

- Unit and API-level tests.
- A synthetic locked-forum integration test.
- Full test-suite execution using pytest.
- Local service health checks.
- Flame benchmark check and practice workflows.

The synthetic forum test uses controlled responses rather than accessing a real forum. It should not be interpreted as evidence of successful retrieval from a live protected website.

Benchmark practice results are evaluated separately from local test results.

## 7. Current Limitations and Future Improvements

Search and retrieval quality remain areas for improvement.

Potential next steps include:

- Improving relevance ranking and query construction.
- Strengthening first-party source prioritization.
- Improving extraction of complex tables and multi-section documents.
- Handling pagination and protected content more reliably.
- Improving date-sensitive and version-specific retrieval.
- Expanding integration coverage for multi-step retrieval scenarios.
- Using practice benchmark failures to guide targeted regression tests.

These improvements aim to make Flame more reliable for complex research and evidence-retrieval tasks.

## 8. Conclusion

Flame explores a structured approach to web retrieval for AI agents.

By separating discovery, inspection, and targeted content retrieval, the project provides a predictable interface for agents that need evidence from external web sources.

The implementation combines API contract validation, modular retrieval logic, automated testing, and benchmark-driven evaluation. Further improvements will focus on retrieval accuracy, source quality, structured extraction, and reliability across more complex web environments.

**Repository:** https://github.com/axnqx/flame-search-engine