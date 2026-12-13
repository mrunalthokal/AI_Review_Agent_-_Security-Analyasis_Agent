# Architecture and Design (Milestones 1-3)

## Flow
Developer -> Code Submission Module (paste / upload, syntax validation) -> Orchestrator
-> [Code Analysis Agent | Security Vulnerability Agent] in parallel -> Remediation Agent
-> PR Summary Agent -> Report export.
The Conversational Assistant queries the Secure Coding Knowledge Base (RAG) at any time.

## Agent Responsibilities
| Agent | Responsibility | Milestone |
|---|---|---|
| Code Analysis | Code smells, complexity, anti-patterns | 2 |
| Security Vulnerability | OWASP checks: SQLi, XSS, CSRF, secrets, auth | 2 |
| Remediation | Fix suggestions with corrected code (uses RAG) | 3 |
| PR Summary | Structured human-readable review | 3 |
| Conversational Assistant | RAG Q&A on findings | 3 |

## RAG Pipeline (built in Milestone 1)
Markdown docs -> heading-aware chunking (800 chars, 120 overlap) -> embeddings (Gemini gemini-embedding-001, local fallback) -> ChromaDB (cosine) -> top-k retrieval.

## Data Models
- Submission: filename, language, code, valid, issues[], metrics
- Finding (agents/models.py): id, agent, category, severity (Critical/High/Medium/Low/Info), line, description, owasp_ref
- Remediation: finding_id, explanation, fixed_code, references[]
- Review: submission, findings[], remediations[], summary, score

## Tech Stack
Python, Streamlit, javalang + ast (syntax validation), ChromaDB, Google Gemini API.
