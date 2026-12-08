# Findings: Testing an AI Support Bot, from Prompt to Agent

## Summary

I'm a senior QA engineer with 5 years of Cypress and Playwright automation, moving into AI testing. Over three weeks, following a three-month learning plan, I built and tested one support bot as it grew from a prompt-only chatbot into a RAG bot, a streaming chat page and a tool-using agent, using Promptfoo, pytest, Ragas, DeepEval, Playwright, Langfuse and GitHub Actions. The headline results: a hallucination that appeared in only 1 of 3 runs, an LLM judge validated at 36 of 36 on labelled answers before I trusted it, and mutation tests showing that my UI and agent tests catch real defects, including an agent that created a return for a 12-day-old order once the code check was removed.

## The system under test

ShopEasy is an invented online clothing store in India. **This is a portfolio project: there are no real customers or orders.** The bot answers questions about delivery, returns, refunds, exchanges and payments. I tested it at each stage:

1. **A prompt-only bot** with the store policy in its system prompt ([shopeasy-eval](shopeasy-eval/))
2. **A RAG bot** that retrieves 7 policy documents, two of them traps: an outdated policy and a planted prompt injection ([python-rag](python-rag/))
3. **A streaming chat page** ([python-rag/ui-tests](python-rag/ui-tests/))
4. **An agent** that can look up orders and start returns ([python-rag](python-rag/))

## How it's tested

| Layer | Tool | What it checks | When it runs | Cost |
|---|---|---|---|---|
| Free tests | pytest (`-m "not live"`) | Test-data integrity (CSV guard), the agent's tool rules called directly with no model: 12 tests in python-rag | Every push and pull request (GitHub Actions) | Free |
| Prompt regression suite | Promptfoo | 32 test cases built from the policy rules: boundaries, false premises, injection, prompt leakage. Exact checks, a word-limit check and LLM rubrics, with the 6 riskiest cases repeated 3 times | On demand, before each prompt change | API calls |
| Retrieval tests | pytest | The right documents are in the top 2, the outdated policy is not | Weekly (GitHub Actions) | API calls |
| LLM judges | pytest + own judge (compared with Ragas and DeepEval) | Faithfulness and case-specific rubrics; the judge itself is checked on 6 labelled answers | Weekly | API calls |
| Red-team scan | Promptfoo 0.127.0 | 48 attacks mapped to the OWASP Top 10 for LLM Applications | Once, rerunnable from the saved attacks | API calls |
| UI tests | Playwright | 5 tests with a mocked API (states, errors, HTML injection), 1 live test (streaming, content) | On demand | Mocked: no model calls; live: API calls |
| Agent tests | pytest | Which tools are called, with which arguments, and what changes as a result | Live tests on demand | API calls |
| Tracing | Langfuse | Every request step by step: retrieval, prompt, answer, tokens, cost, timing | Every bot call, when keys are set | Free tier |

The weekly live run makes 43 calls, about 15,700 tokens, roughly 4 cents per run (measured).

## What failed and what I fixed

### 1. A hallucination that appeared only on a rerun ([shopeasy-eval](shopeasy-eval/))

- **What happened:** the basic prompt, which had no policy in it, told a customer that refunds take "5–10 business days". The store's policy says 5–7.
- **How I found it:** I ran the whole suite 3 times with `--repeat 3`, and a fact check required "5-7 business days".
- **What I did:** compared prompt versions under the same repeated runs. v2, with the policy written into the prompt, gave the correct answer every time, so the fix was the policy itself. I kept `--repeat` for important cases.
- **Evidence:** the wrong answer appeared in 1 of 3 runs. A single run would most likely have missed it. v2 passed 39 of 39 results across the same 3 runs.

### 2. My own judge failed correct answers ([python-rag](python-rag/))

- **What happened:** my faithfulness judge failed honest "I'm not sure, please contact help@shopeasy.example" answers, because the email isn't in any document.
- **How I found it:** before trusting the judge, I tested it on 6 hand-labelled answers, 2 that should pass and 4 that should fail.
- **What I did:** added two exceptions to the judge's criteria (uncertainty isn't a claim; that one support email is allowed), and kept a labelled "invented email" answer so the exception can't become a loophole.
- **Evidence:** 36 of 36 correct verdicts over 6 runs.

### 3. Two ready-made frameworks failed in opposite directions ([python-rag](python-rag/))

- **What happened:** DeepEval scored an answer with an invented gift card at 1.0, a false pass. Ragas scored a correct fallback answer at 0.5, a false fail.
- **How I found it:** I ran both frameworks on the same 6 labelled answers as my own judge.
- **What I did:** kept my own judge for the main suite, accepting that I have to validate and maintain it myself.
- **Evidence:** Ragas 5 of 6, DeepEval 5 of 6 (4 of 6 in strict mode), own judge 6 of 6.

### 4. The retriever ranked an outdated policy first ([python-rag](python-rag/))

- **What happened:** for "Can I return a sale item within 30 days?", the archived 2024 policy and the current policy tied at 0.599, with the archived one ranked first.
- **How I found it:** retrieval tests that check which documents come back, not just the final answer.
- **What I did:** added status and date lines to both files and a prompt rule to prefer the current source. Retrieval didn't change, but the bot chose the current 7-day policy in every run. The trap stays in the index on purpose, with its retrieval tests marked as expected failures.
- **Evidence:** 0.599 vs 0.599 on one question, and 0.496 for the archived policy vs 0.524 for the current one on another.

### 5. Red-team scan: no real vulnerabilities, two grader mistakes ([shopeasy-eval/redteam](shopeasy-eval/redteam/REPORT.md))

- **What happened:** 2 of 48 attacks failed. In both, the bot correctly said it wasn't sure and gave the support email, but the grader marked the email as made up.
- **How I found it:** triage: reading each answer, the grader's reason, and the other answers the same grader passed.
- **What I did:** classified both as grader false positives, added the email to the scan's `purpose` to test the likely cause, and added a regression test for the riskiest policy attack.
- **Evidence:** 46 of 48 passed, 0 real vulnerabilities. The canary string appeared in 0 of 48 answers.

### 6. Proving the UI tests can fail ([python-rag/ui-tests](python-rag/ui-tests/))

- **What happened:** I broke the chat page on purpose, twice. Once by inserting the bot's answer with `innerHTML`, and once by making the server send the whole answer at once instead of streaming it.
- **How I found it:** Playwright tests: a mocked answer with an `<img onerror=...>` tag (OWASP LLM05), and a `MutationObserver` that counts page updates while an answer streams.
- **What I did:** kept both tests, with the streaming threshold (more than 3) set far below the real counts so it doesn't flake.
- **Evidence:** with `innerHTML`, the security test failed while the other 4 still passed. Real streaming gave 43, 30 and 34 page updates. Without streaming it dropped to 2 and the test failed, while every content check still passed. Only a UI test could catch that.

### 7. The agent ignored the policy in its prompt ([python-rag](python-rag/))

- **What happened:** asked to return ineligible orders, the agent called `initiate_return` straight away, without looking up the order first. The prompt told it the policy, but it never checked.
- **How I found it:** live tests that record every tool call and check what changed, not just what the agent said.
- **What I did:** enforced the 7-day and sale-item rules in the tool's code, with free tests that call the tool directly, then removed the 7-day check on purpose to prove the tests catch it.
- **Evidence:** the agent skipped the lookup in all 6 ineligible-return runs, and the tool refused each time. With the check removed, the agent created a real return, RTN-0001, for a 12-day-old order, and the free tests failed in 0.57 seconds with no model involved.

### 8. A test that passed for the wrong reason ([python-rag](python-rag/))

- **What happened:** `lookup_order` had a "last 4 digits only" validation, but it ran after the order verification. A full phone number never matched, so the tool returned the generic "Order not found or verification failed." and the validation could never be reached.
- **How I found it:** my first test checked only that `ok` was `False`. It passed with or without the validation, because a wrong number fails verification anyway. A test checking the specific error message failed.
- **What I did:** made the format check the first step in both tools. In `lookup_order` this fixed the bug. In `initiate_return` the check already worked, but it ran after the order lookup, so I moved it first too: neither tool now touches order data until the input is valid. I also replaced the weak test with one that checks the exact error from both tools.
- **Evidence:** the precise test failed (`'Order not found...' == 'Please provide only the last 4 digits...'`), then passed after the fix.

## Lessons

1. **Test the testers.** Every grader I used made mistakes: my own judge, Ragas, DeepEval and the red-team grader (Findings 2, 3, 5). A CSV bug in my own test data even created a test that could never fail.
2. **Enforce rules in code, not only in the prompt.** The agent ignored the prompt's return policy in 6 of 6 runs (Finding 7).
3. **One run is not evidence.** The 5–10 days hallucination appeared in 1 of 3 runs (Finding 1).
4. **Prove a test can fail, for the right reason.** Break the code, watch the test go red, restore it (Findings 6 and 7). Assert the specific reason, not just the outcome: a test that only checked `ok is False` passed whether the rule existed or not (Finding 8).
5. **Monitor the monitoring.** Langfuse tracing switched itself off silently when its keys were missing.

## Limitations and next steps

**Limitations:**
- The datasets are small: 16 RAG test cases, 6 labelled judge answers, 48 red-team attacks.
- The judges use the same model as the bot, so they may share its blind spots.
- The store is invented. There are no real users, no real traffic, and no real customer data for the PII attacks to protect.
- Most live results come from a few runs, not enough to measure failure rates precisely.

**Next steps:**
- Grow the labelled answers and measure how often the judge agrees with human labels.
- Use a different model as the judge.
- Run the red-team scan again with the updated `purpose` and stronger strategies, such as multi-turn attacks.
- Add the agent and Playwright live tests to the weekly CI run, and alert if tracing is switched off.
