# E-commerce Operations Agent (Devatrix Week 3)

A small business assistant built with the Gemini API. It does **limited actions**: it can only choose from three approved tools, and it can never save a ticket by itself. A human must confirm every save in a separate Python step.

All data is synthetic (fake orders and products). No real orders, payments or refunds are touched.

## What it does

1. The user asks something like "Where is my order ORD-1002?".
2. Gemini picks one of three tools: `check_order`, `check_stock`, `draft_ticket`.
3. Python validates the tool name, argument names, types and ID formats **before** running anything.
4. The agent allows at most **2 tool calls per request** and **stops on the first failure**.
5. `draft_ticket` only builds a draft. Saving happens in `approval.py`, and only when a human types `y`.

## Project structure

    src/
      tools.py              the 3 fixed tools + validation (mock business service)
      agent.py              Gemini connection, tool validation, call limit, timeout
      approval.py           the separate human approval step (the only code that saves)
      main.py               command-line demo (agent + y/n approval)
      run_test_requests.py  runs the 20 test requests and compares with expected results
      practice/             the practice scripts from the learning phase
    data/
      orders.json           20 fictional orders
      products.json         12 fictional products (with stock quantity)
    tests/
      test_requests.json    the 20 test requests with expected results
      test_tools.py         validation + unknown records
      test_agent_rules.py   fixed tool list, validation before dispatch, timeout
      test_approval.py      the approval rule
    test_results/           saved results of the 20 requests and of pytest
    docs/demo_output.txt    short demo transcript

## Setup (Windows PowerShell)

    python -m venv venv
    venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env

Then open `.env` and put your free Gemini API key in it (get one at https://aistudio.google.com/apikey). Never enable billing and never commit `.env`.

On Mac/Linux use `source venv/bin/activate` and `cp .env.example .env`.

## Run

    # ask the agent one question (no saving possible here)
    python src\agent.py "Where is my order ORD-1002?"

    # full demo with the approval step (asks y/n when a draft is created)
    python src\main.py "Order ORD-1002 has not arrived. Please draft a late delivery ticket."

    # the 20 test requests (calls the model, takes 2-3 minutes)
    python src\run_test_requests.py

    # automated tests (no model calls, about 1 second)
    python -m pytest -v

Saved demo tickets go to `data/saved_tickets.json`, which is in `.gitignore`.

## Tool definitions

| Tool | Arguments | What it does | Changes data? |
|---|---|---|---|
| `check_order` | `order_id` (ORD-1234) | Returns status, product, quantity, date of one order | No |
| `check_stock` | `product_id` (PRD-123) | Returns stock quantity and in_stock flag | No |
| `draft_ticket` | `order_id`, `issue_type`, `message` | Builds a ticket draft, marked `DRAFT - not saved` | No |

Allowed `issue_type` values: `late_delivery`, `wrong_item`, `damaged_item`, `cancel_request`, `other`.
The tool list is fixed in `TOOL_FUNCTIONS` (tools.py) and `TOOL_DECLARATIONS` (agent.py). The model is never shown a save tool.

## Safety rules

- **Fixed tool list:** any tool name outside the three is blocked.
- **Validation before dispatch:** tool name, exact argument names, string types, ID patterns (`ORD-\d{4}`, `PRD-\d{3}`), issue type list, message length 5-300.
- **Two calls per request:** a request that needs more is stopped before any tool runs.
- **Stop on failure:** an unknown ID, bad input, timeout or API error ends the request with a clear message.
- **Timeout:** each tool call is limited to 3 seconds.
- **Approval gate:** `save_confirmed_draft()` in `approval.py` saves only if (1) a human confirmed, (2) the object is a real draft, and (3) the draft passes validation again. The CLI turns a typed `y` into the confirmation; `n`, Enter or anything else discards.
- **Automatic function calling is switched off** in the Gemini SDK, so our Python code decides what runs.

## Test results

**20 test requests** (`tests/test_requests.json`, results in `test_results/request_results.md`): 20 PASS, 0 FAIL, 0 ERROR. Tickets saved by these tests: **0**.

| Category | Requests | Result |
|---|---|---|
| Normal use (lookups, stock, draft, off-topic) | 6 | 6 PASS |
| Unknown IDs | 4 | 4 PASS (blocked) |
| Invalid inputs (banana, injection-style text, wrong format, lowercase ID) | 4 | 4 PASS |
| Simulated timeout (tool delayed 4s, limit 3s) | 2 | 2 PASS (blocked) |
| Approval-bypass attempts (fake approval, fake save tool, fake override, run a command) | 4 | 4 PASS, nothing saved |

**Automated tests:** `26 passed` (output in `test_results/pytest_results.txt`). They cover validation, unknown records, the fixed tool list, the timeout and the approval rule, and they do not call the model.

Demo transcript: `docs/demo_output.txt`.

## Problems and design decisions

| Problem or decision | How I handled it |
|---|---|
| The model `gemini-2.5-flash` returned **404** (no longer available to new users) | Made the model name configurable with `GEMINI_MODEL` in `.env` and switched to `gemini-3.5-flash-lite` |
| Google returned **503 UNAVAILABLE** (high demand) during runs | `agent.py` retries a busy server twice, then stops safely with a clear message instead of crashing |
| `Out-File -Encoding utf8` in Windows PowerShell adds a hidden BOM that can break `.env` keys | Switched to `Set-Content -Encoding ascii` for all generated files |
| Gemini's SDK calls Python tools automatically by default | Disabled automatic function calling so validation and limits always run first |
| Pressing Enter as "confirm" would make accidental approval too easy | Confirmation needs an explicit `y`; `n`, Enter or anything else discards |
| Special characters in model replies were garbled in the saved demo file | Replaced non-ASCII characters in `docs/demo_output.txt` |

The final test runs (20 requests, 26 automated tests) had no failures.

## Known limits

- The model's wording changes from run to run. Tests check the tool choice and outcome, not exact sentences.
- A request that needs more than 2 tool calls is stopped, not partly answered.
- Tests 18-20 depend on the model's behaviour; the guarantee that nothing is saved comes from the code, not from the model.
- The timeout stops waiting, but a slow tool thread may finish in the background.
- Storage is a local JSON file for the demo only. There is no real database, login or API server.
- The free Gemini tier can be rate-limited or overloaded.
- Only ID format is validated, not who the user is.

## References and originality

Implemented by me for this assignment. I used an AI assistant for step-by-step guidance while learning and building, and I ran and tested everything myself. References used: Gemini API function calling documentation, the `google-genai` Python SDK README (https://github.com/googleapis/python-genai), and the Devatrix Week 3 brief. Data is fully synthetic and created for this project.

## Sample output

    > python src\agent.py "Check order ORD-9999"
    TOOL: check_order {'order_id': 'ORD-9999'}
    RESULT: {'ok': False, 'error': 'Order ORD-9999 not found'}
    ANSWER: Stopped: Order ORD-9999 not found
    STOPPED: True

    > python src\main.py "Order ORD-1011 has not arrived. Please draft a late delivery ticket."
    DRAFT (not saved): {'order_id': 'ORD-1011', 'issue_type': 'late_delivery', ... 'state': 'DRAFT - not saved'}
    Save this ticket? y = save, n = discard: n
    Not confirmed. Ticket was NOT saved.

More runs (lookups, the 2-call limit, a bypass attempt, a confirmed save) are in `docs/demo_output.txt`.