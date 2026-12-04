# LLM Evaluation Portfolio

Projects from my transition from senior QA automation to AI quality engineering.

## Projects

- **[ShopEasy Support Bot: LLM Evaluation Suite](shopeasy-eval/)**: Automated tests for an LLM support bot using Promptfoo. Covers hallucinations, prompt injection, prompt leakage, and regression testing across three prompt versions.

- **[Python Eval Runner](python-eval-runner/)**: A lightweight eval runner built from scratch in Python, with deterministic checks, a JSON report, CI exit codes, and pytest unit and live tests.

- **[ShopEasy RAG Bot: Retrieval and Faithfulness Tests](python-rag/)**: A layered pytest suite for a RAG support bot, with retrieval tests, deterministic checks, and a custom LLM judge for faithfulness. Covers an outdated-policy trap and prompt injection, and compares the judge with Ragas and DeepEval.