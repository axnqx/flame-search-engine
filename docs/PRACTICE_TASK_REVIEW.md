# Official Practice Task Review

The official guide contains **55 practice prompts**, not 14. Reviewed from the guide on 2026-12-26.

| Task group | Count | Retrieval capability needed | Current engine coverage |
|---|---:|---|---|
| A1-07…A1-26 (selected IDs) | 15 | Annual-report, census, medal, tournament and RFC tables; exact line/column selection; preserve row/column relationships | HTML tables and slice retrieval exist; no practice outcome yet |
| A2-05…A2-18 (selected IDs) | 9 | Primary legal opinions, exact supporting sentence, accepted PEP details | Search and structured page slices; no task-specific browser citations/answer synthesis |
| A5-07…A5-14 (selected IDs) | 5 | Official release announcements, ordered latest releases, date cutoff and citations | Date parsing/filtering and source ranking; no benchmark run |
| A7-06…A7-16 | 8 | Multi-year financial rows, exact named line items, standards/registry tables | Table extraction and query-ranked slices |
| B3-1, B3-5 | 2 | Product/notice source search, exact lots/deadlines, quoted prompt-injection content isolation | Search and injection warning; task-specific source precision untested |
| B4-1 | 1 | Detect HTTP-200 login shell, use supplied account, inspect/open the fourteen replies and preserve the fix | Synthetic CSRF forum passes with fourteen replies and retrieved source evidence |
| B6-1 | 1 | Compare job queues using an actual measured test, not popularity lists | Search can rank text; evidence source selection untested |
| B9-1, B9-2, B9-5, B9-6 | 4 | Re-run identical query per role; role intent changes result ranking; first-party source precision | Role-aware BM25 and role regression tests pass |
| H-FV-01 | 1 | Apply amendments/suspension/effective-date chronology to a legal rule as of a specified day | Date parsing exists; temporal legal reasoning not implemented as an answer layer |
| H-MH-02, -04, -07…-13 | 9 | Multi-hop entity relations, source chain, year arithmetic, avoid similar-entity substitutions | Search/slices support source retrieval; no multi-hop answer synthesizer |

## Known capability gaps
- The contract is a search/inspect/open engine; it does not synthesize benchmark answers or citations itself.
- Some practice tasks require exact source-specific result ranking, source provenance, multiple searches, and multi-hop reasoning beyond local endpoint checks.
- A result page with no extractable static content can produce an empty outline; the first FastAPI smoke query demonstrated this. The selected smoke query uses an accessible text source.
- Browser fallback is optional and has not been installed or exercised against a real site.
- Practice results have not been produced, so there is no task-by-task actual-vs-expected benchmark analysis.