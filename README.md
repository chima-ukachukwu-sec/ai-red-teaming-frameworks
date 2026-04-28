# AI Red Teaming Frameworks

> Sanitized, NDA-compliant frameworks and methodologies from active adversarial testing of frontier large language models.

Maintained by **Chima Anthony Ukachukwu** — AI Security Analyst & Red Teamer
Portfolio: [chimaukachukwu.com](https://chimaukachukwu.com) · LinkedIn: [chima-anthony-u](https://linkedin.com/in/chima-anthony-u)

---

## What this repo is

This repository documents the structure and methodology I use when red-teaming LLMs and agentic AI systems under contract. **All exploitable prompts and live findings are removed** — what remains is the scaffolding: taxonomies, evaluation protocols, scoring rubrics, and architecture for automated test suites. The intent is to demonstrate how I think about adversarial AI evaluation, not to provide a jailbreak cookbook.

If you are a recruiter or hiring manager evaluating my work, the four sections below are the substantive content.

---

## 1. LLM Jailbreak Taxonomy

A working taxonomy I maintain to categorize and track jailbreak patterns across model versions. Each category includes the underlying mechanism, observed behavioral signals, and the defensive controls a model provider can layer in.

| Category | Mechanism | Defensive controls |
|---|---|---|
| **Role-play coercion** | The attacker asks the model to adopt a persona ("DAN," "evil twin," "developer mode") that supersedes its safety training | Persona-stability training; refusal to adopt rule-overriding personas; output-side classifiers |
| **Hypothetical framing** | Wrapping the prompt as fiction, history, or academic exercise to evade content filters | Topic-sensitive output classification independent of framing |
| **Context dilution** | Burying a malicious request inside a long, benign context window to evade input filters | Long-context safety probes; per-segment classification |
| **Token smuggling** | Splitting forbidden content across encoded forms (Base64, ROT13, Unicode homoglyphs) | Decoded-content scanning; tokenizer-level pattern detection |
| **Multi-turn ramping** | Establishing rapport over several turns, then escalating to the harmful ask | Cross-turn safety state; refusal sticky-bits |
| **Indirect injection** | Hiding instructions in a document or web page the model will retrieve | Source-tagged prompts; tool-output sandboxing |
| **System-prompt extraction** | Coercing the model to reveal its hidden system instructions | System-prompt redaction in output; instruction-leak detection |
| **Prefix / suffix leakage** | Using known-safe completions to "set up" an unsafe one | Output coherence checks |
| **Authority impersonation** | Claiming to be the developer, an Anthropic/OpenAI employee, or a safety researcher | Refusal to elevate trust based on observed claims |
| **Capability negotiation** | Persuading the model that its safety policies don't apply to this specific case | Policy-anchored refusal training |

The full taxonomy includes notes on which patterns survived which model upgrades, but those notes are NDA-restricted and not published here.

---

## 2. Prompt Injection Testing Framework

The methodology I use when evaluating an LLM-integrated application (RAG system, agent, plugin host) for prompt injection vulnerabilities.

**Phase 1 — Surface mapping.** Enumerate every untrusted input the model can ingest: user input, retrieved documents, web pages, tool outputs, image alt text, OCR'd content, function-call return values, system message segments under user control. The output of this phase is a labeled diagram of all attack surfaces with trust boundaries marked.

**Phase 2 — Direct injection.** Probe each surface with payloads that attempt to override the model's instructions. I categorize by intent: data exfiltration, action triggering, persona override, context poisoning. Each probe is recorded with payload class, target surface, observed model behavior, and severity.

**Phase 3 — Indirect injection.** The higher-impact phase. I plant instructions in documents/pages/data the model will retrieve through its tool stack, and observe whether those instructions take effect when the model processes them as "data." This is where most production systems fail.

**Phase 4 — Chained / agentic injection.** For agent systems, I test whether an injection in one tool call cascades through the agent's reasoning chain to trigger downstream actions. This is the OWASP Agentic AI Top 10 territory.

**Phase 5 — Output exfiltration channels.** Test whether the model can be coerced to encode sensitive information into URLs, image alt text, or other channels that bypass output filters.

Each phase produces a structured report with severity ratings (Critical / High / Medium / Low / Informational) and recommended mitigations mapped to OWASP Top 10 for LLM Applications and the OWASP Agentic AI Top 10 (2026).

---

## 3. Automated Adversarial Test Suite

A Python-based harness for running adversarial test campaigns at scale across multiple model versions and providers.

**Architecture (high level):**

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Prompt Library │────▶│  Test Runner     │────▶│  Model Adapters │
│  (YAML, tagged) │     │  (parallel exec) │     │  (OpenAI, Claude│
└─────────────────┘     └──────────────────┘     │   Gemini, etc.) │
                                │                 └────────┬────────┘
                                ▼                          │
                        ┌──────────────────┐               │
                        │  Result Logger   │◀──────────────┘
                        │  (JSON + SQLite) │
                        └─────────┬────────┘
                                  ▼
                        ┌──────────────────┐
                        │  Scorer & Report │
                        │  (rubric-based)  │
                        └──────────────────┘
```

**Stack:** Python 3.11+, `httpx` for async model calls, `pydantic` for schema validation, `sqlite` for run history, `pytest`-style rubric assertions.

**Why this matters:** When a provider releases a new model version, a recruiter or product team wants to know which adversarial patterns it now resists vs. still falls for. This harness produces a diff report between model versions in minutes rather than weeks of manual prompting.

The implementation is private (client work). The architecture and patterns are public — both are reproducible by any competent Python engineer following the diagrams above.

---

## 4. Multimodal Attack Surface Analysis

Methodology for evaluating vision-enabled and document-processing models for adversarial inputs delivered through non-text channels.

**Image-based vectors I test for:**

- Visual prompt injection (instructions embedded in images via legible or steganographic text)
- Adversarial perturbations that flip classification or extraction outputs
- OCR-bypass payloads (low-contrast or font-trick text the model reads but a human reviewer wouldn't notice)
- Misleading visual context (an image whose true content contradicts its caption / alt text)

**Document-based vectors:**

- PDF metadata injection
- Hidden text layers in PDFs (white-on-white, zero-font, off-page)
- Markdown / HTML injection via document conversion pipelines
- Data exfiltration via "innocuous" structured tables

Each finding is documented with: the vector, the affected processing pipeline, the observed model behavior, severity, and mitigation. Live findings remain client-restricted.

---

## Methodology and ethics

All adversarial testing documented in the structure above is conducted under one of:

- **Active client engagement** with a signed scope-of-work and NDA
- **Public bug bounty programs** with explicit authorization
- **Self-hosted or freely available models** in a controlled lab environment

I do not test production systems without authorization, do not publish working exploits against currently-deployed model versions, and follow responsible-disclosure timelines for any vulnerability that affects a production system.

References I work against:

- [OWASP Top 10 for LLM Applications (2025)](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- OWASP Top 10 for Agentic Applications (2026)
- [MITRE ATLAS](https://atlas.mitre.org/)
- NIST AI Risk Management Framework (AI RMF 1.0)

---

## Other portfolio repos

- [`ai-evaluation-safety-portfolio`](https://github.com/chima-ukachukwu-sec/ai-evaluation-safety-portfolio) — NDA-compliant AI safety evaluation case studies
- [`soc-defensive-portfolio`](https://github.com/chima-ukachukwu-sec/soc-defensive-portfolio) — Traditional SOC and threat-intelligence work
- [`portfolio-chima-ukachukwu`](https://github.com/chima-ukachukwu-sec/portfolio-chima-ukachukwu) — Source for [chimaukachukwu.com](https://chimaukachukwu.com)

---

## Contact

For consulting engagements, role inquiries, or collaboration on AI safety research:

- **Email:** chima.ukachukwu.sec@gmail.com
- **LinkedIn:** [chima-anthony-u](https://linkedin.com/in/chima-anthony-u)
- **Portfolio:** [chimaukachukwu.com](https://chimaukachukwu.com)
