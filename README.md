# ASAYTECH Competitor Radar

Evidence-first competitor research for small businesses. A reproducible Python research engine and reusable agent playbook designed to work with Hermes, Codex or other assistants.

**v0.1.0 — local research prototype**, not an autonomous AI model, SEO crawler, or validated market intelligence service.

## Quick start (Python 3.11+; no install or API key)

```bash
python -X utf8 radar.py report examples/synthetic-snapshots.json --lang en --out demo-en
python -X utf8 radar.py report examples/synthetic-snapshots.json --lang tr --out demo-tr
python -X utf8 -m unittest discover -s tests -v
```

The example data is fictional. Output directories must not already exist.

## Real public website evidence

```bash
python -X utf8 radar.py capture --url "Company A=https://example.com/" --url "Company B=https://example.org/" --out snapshot.json
python -X utf8 radar.py report snapshot.json --lang en --out report
```

The pipeline reads explicit public HTTPS URLs only, blocks non-global DNS/IPs, pins the verified connection address while preserving TLS validation, limits bytes and timeout, declines redirects and non-HTML responses. Follow website terms; no login, captcha handling, or full-site crawling. Some sites may return an error or have JavaScript-rendered content: these are not proof of missing features.

## Architecture

```text
Selected public URLs → bounded read-only capture → dated hashed snapshot
→ extract keyword signals → tri-state comparison → Markdown & JSON report
→ [optional authorized Hermes/Codex model] human-reviewed recommendations
```

Seven bilingual signals: price, online ordering, WhatsApp, contact/quote CTA, delivery, trust, and wholesale. Each observed signal includes exact text evidence, URL and capture time. No match means no match on the sampled page, not a missing business capability. The snapshot SHA-256 detects accidental alteration, not proof of authenticity. No remote content is executed as instructions.

A standalone CLI uses deterministic rules; [agent playbook](skills/asaytech-competitor-radar/SKILL.md) tells an authorized model how to discover sources, run tools, verify and synthesize without inventing facts. No external AI calls occur automatically.

## Original contribution and attribution

Inspired by [AI Competitor Intelligence Agent Team](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/4e7cb56c5d241f000c744a4cbb7246666c8b5f09/advanced_ai_agents/multi_agent_apps/agent_teams/ai_competitor_intelligence_agent_team), part of Shubham Saboo and contributors' Awesome LLM Apps (Apache-2.0). The upstream design uses live search, extraction and AI analysis/comparison. ASAYTECH wrote an independent implementation of the evidence workflow with reproducible offline tests, Turkish support, strict capture boundaries, traceable snippets and reusable agent instructions. Upstream code has not been relabeled as original work; no upstream affiliation implied. See [NOTICE](NOTICE) and [LICENSE](LICENSE).

[Turkish README](README.tr.md) · [Synthetic demo report](examples/demo-report.md)

## Limitations

Single explicit page per input, no pagination or full website audit. Keyword matches may be false positives; manually verify. No actual pricing normalization, ROI or market share inference. Live network availability varies. AI synthesis depends on an authorized separate model and may incur provider costs; no such calls are required for this version.


Tracking: `python radar.py diff old.json new.json --out changes.json` detects signal, availability and input-scope changes without treating a failed page as a lost feature. First URL is the comparison target; peer matches suggest verification tasks.
