# LLM Evaluation Portfolio

![Free tests](https://github.com/Anuj14111992/llm-evaluation-portfolio/actions/workflows/free-tests.yml/badge.svg)

Projects from my transition from senior QA automation to AI quality engineering.

**Start here:** [Findings report](FINDINGS.md): what I built, what failed and what I fixed across all three projects, with the evidence for each finding.


## Projects

- **[ShopEasy Support Bot: LLM Evaluation Suite](shopeasy-eval/)**: Automated tests for an LLM support bot using Promptfoo. Covers hallucinations, prompt injection, prompt leakage, and regression testing across three prompt versions.

- **[Python Eval Runner](python-eval-runner/)**: A lightweight eval runner built from scratch in Python, with deterministic checks, a JSON report, CI exit codes, and pytest unit and live tests.

- **[ShopEasy RAG Bot: Retrieval and Faithfulness Tests](python-rag/)**: A layered pytest suite for a RAG support bot, with retrieval tests, deterministic checks, and a custom LLM judge for faithfulness. Covers an outdated-policy trap and prompt injection, and compares the judge with Ragas and DeepEval.
