# ASAYTECH Competitor Radar — v0.1 design

Goal: portfolio-ready competitor research workflow with verifiable snippets in Turkish and English.
Chosen design: independent Python standard-library evidence engine + agent playbook, inspired by upstream's discover/extract/analyze/compare agents. Offline synthetic demo without API keys; explicitly provided public HTTPS page capture, no redirects or login. The upstream original uses Agno, Firecrawl and Exa/Perplexity; those paid paths are not required and are not claimed tested. This is a transparent rule-based evidence engine, not a model; Hermes/Codex can use the included skill to interpret the evidence.
Non-goals: automatic competitor discovery, scraping restricted pages, autonomous purchasing or contacting companies, verifying revenue or market share, claiming production-grade commercial validation.
Acceptance: license/attribution, citations + time + hash, observed/not observed/unavailable, report in TR/EN, synthetic fixture, online smoke test, standard-library tests, GitHub Actions, documented limitations.
