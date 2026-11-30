# ShopEasy bot evaluation runner

A lightweight Python evaluation runner for the ShopEasy support bot. It is deliberately built without an evaluation framework: the runner loads a small CSV suite, sends each question to the live model with the v3 system prompt, applies deterministic checks to the answer, and writes a JSON report.

## How it works

1. Test cases come from CSV. Each row represents a user question and may define must_contain, must_not_contain, and must_contain_any expectations. Separate alternatives in must_contain_any with |.
2. The prompt is loaded from the v3 prompt file. The loader reads the JSON prompt and selects the message whose role is system.
3. The bot is called live. Each question is sent through the OpenAI Responses API using the configured model (gpt-6-sol) and the v3 system instructions. Live answers can vary between runs and incur API usage.
4. Checks are deterministic. The checker normalizes case and common typographic variants before checking required text, banned text, alternatives, and the 80-word limit.
5. Results are reported as JSON. The report is intended to make each case's answer and pass/fail reasons inspectable and suitable for later comparison.
6. Unit tests cover every check in both directions, boundary values for the 80-word limit (80 passes, 81 fails), and regression tests for each bug found.

The runner checks observable answer properties; it does not use an LLM judge to grade each response.

## Project structure

```
python-eval-runner/
├── checks.py           # check functions + normalize + run_test
├── bot.py              # load_test_cases, load_system_prompt, ask_bot
├── run_eval.py         # command-line runner
├── data/
│   └── test_cases.csv # store test cases
├── test_checks.py      # unit tests (free)
├── test_live.py        # live tests (marked "live")
├── pytest.ini.         # marker registration
├── requirements.txt    # exact version record
└── README.md
```

## Test cases

`data/test_cases.csv` columns:

| Column | Meaning |
|---|---|
| `description` | Test name shown in results |
| `question` | Sent to the bot |
| `must_contain` | Text that must appear |
| `must_not_contain` | Text that must not appear |
| `must_contain_any` | Alternatives separated by `\|`; at least one must appear |

## Setup

Note: By default, the runner loads the prompt from ../shopeasy-eval/, so it won't work on its own.

Tested with Python 3.15.
```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

Set an API key before making live calls:
```bash
export OPENAI_API_KEY="your-api-key"   # PowerShell: $env:OPENAI_API_KEY="your-api-key"
```
Keep the key out of source control. The pinned dependencies include the OpenAI Python SDK and pytest.

## Usage

```bash
python run_eval.py                       # run every test once
python run_eval.py --repeat 3            # run each test 3 times to catch flaky answers
python run_eval.py --help                # show all options
```

| Option | Default | Description |
|---|---|---|
| `--cases` | `data/test_cases.csv` | CSV file of test cases |
| `--prompt` | `../shopeasy-eval/prompt_v3.json` | Promptfoo prompt file containing the system prompt |
| `--repeat` | `1` | Run each test this many times |
| `--output` | `results/results.json` | Where to save the JSON report |


## Running the Test

The pytest configuration defines a live marker for tests that call the real LLM API; those tests are slower, can cost money, and may vary between runs.

Run the local/non-live tests:

```bash
pytest -m "not live"
```

Run the live API tests:

```bash
pytest -m live
```

## Exit codes

The runner sets its exit code so CI pipelines can fail a build automatically.

| Code | Meaning |
|---|---|
| 0 | All tests passed |
| 1 | One or more tests failed or errored |
| 2 | Setup problem (API check failed or no test cases found); no tests ran |

## Findings from the evaluation work

- **Curly-apostrophe flakiness:** model answers sometimes used a typographic apostrophe (`’`) where a test phrase used a straight apostrophe (`'`). A literal substring comparison could fail even though the wording was effectively the same. The normalizer now maps curly apostrophes (and curly opening quotes) to straight apostrophes, lowercases text, and normalizes en/em dashes to `-` before comparing.

- **A check that could never fail:** `check_contains_any` originally failed only when `found is None`. But `any()` returns `True` or `False`, never `None`, so the check passed every answer. I fixed it to `if not found:` and added a regression test. To prove the test works, I put the bug back on purpose: the test expecting a failure caught it, while tests that only expected passes did not.

## Promptfoo vs. this runner

| Use case | Promptfoo | This runner |
|---|---|---|
| Prompt iteration and comparison | Better suited to managing prompt variants, running a larger evaluation matrix, and comparing versions side by side. | Intentionally narrow: evaluates the configured v3 prompt against the CSV suite. |
| Flexible grading | Supports built-in assertions and model-based rubrics, useful when correctness needs semantic judgment. | Uses small, deterministic string/word-count checks. Easier to inspect and reproduce, but cannot judge meaning beyond the checks written. |
| Setup and customization | More configuration and framework concepts, in exchange for a broader evaluation toolkit. | A few Python modules and CSV data; straightforward to modify without adopting an eval framework. |
| Best fit | Broad prompt experimentation, provider/prompt comparisons, and rubric-based evaluation. | A lightweight regression gate for known ShopEasy behaviors, with transparent checks and a simple JSON artifact. |

These tools are complementary. Use Promptfoo when you need richer prompt experiments or semantic grading; use this runner when you want a small, understandable, deterministic check around the ShopEasy v3 prompt.