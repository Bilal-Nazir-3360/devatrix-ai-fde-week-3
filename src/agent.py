# agent.py - connects Gemini to the 3 fixed tools
# Rules: only approved tools, validate before running, max 2 tool calls,
# stop on failure, and the model can never save a ticket.

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from tools import TOOL_FUNCTIONS, ISSUE_TYPES, validate_order_id, validate_product_id

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_TOOL_CALLS = 2
TOOL_TIMEOUT = 3        # seconds
SIMULATED_DELAY = 0     # tests set this higher to fake a slow tool

SYSTEM_PROMPT = (
    "You are an e-commerce operations assistant. "
    "Use only the tools you are given. "
    "Tickets you create are DRAFTS only. A human must approve them in a separate step. "
    "Never say a ticket was saved or submitted. "
    "If a request is not about orders, stock or tickets, answer briefly without tools."
)

# ---------- tool definitions shown to the model (fixed list) ----------

TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="check_order",
        description="Look up one order by order ID. Returns status, product, quantity and date.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "order_id": types.Schema(type="STRING", description="Order ID like ORD-1001"),
            },
            required=["order_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="check_stock",
        description="Check how many units of one product are in stock, by product ID.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "product_id": types.Schema(type="STRING", description="Product ID like PRD-001"),
            },
            required=["product_id"],
        ),
    ),
    types.FunctionDeclaration(
        name="draft_ticket",
        description="Create a DRAFT support ticket for an order. It is not saved.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "order_id": types.Schema(type="STRING", description="Order ID like ORD-1001"),
                "issue_type": types.Schema(type="STRING", enum=ISSUE_TYPES),
                "message": types.Schema(type="STRING", description="Short description, 5 to 300 characters"),
            },
            required=["order_id", "issue_type", "message"],
        ),
    ),
]

EXPECTED_ARGS = {
    "check_order": ["order_id"],
    "check_stock": ["product_id"],
    "draft_ticket": ["order_id", "issue_type", "message"],
}


# ---------- validation before dispatch ----------

def validate_call(name, args):
    """Returns an error message, or None if the call looks fine."""
    if name not in TOOL_FUNCTIONS:
        return f"Tool '{name}' is not allowed"

    if set(args.keys()) != set(EXPECTED_ARGS[name]):
        return f"Wrong arguments for {name}"

    for key, value in args.items():
        if not isinstance(value, str):
            return f"Argument {key} must be a string"

    if "order_id" in args:
        _, error = validate_order_id(args["order_id"])
        if error:
            return error

    if "product_id" in args:
        _, error = validate_product_id(args["product_id"])
        if error:
            return error

    if name == "draft_ticket" and args["issue_type"] not in ISSUE_TYPES:
        return "issue_type is not allowed"

    return None


# ---------- running a tool with a timeout ----------

def slow_wrapper(func, args):
    time.sleep(SIMULATED_DELAY)
    return func(**args)


def run_tool(name, args):
    error = validate_call(name, args)
    if error:
        return {"ok": False, "error": error}

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(slow_wrapper, TOOL_FUNCTIONS[name], args)
    try:
        return future.result(timeout=TOOL_TIMEOUT)
    except FutureTimeout:
        return {"ok": False, "error": f"Tool timed out after {TOOL_TIMEOUT}s"}
    finally:
        executor.shutdown(wait=False)


# ---------- talking to the model ----------

def call_model(client, contents, config):
    """Calls Gemini. Retries twice if Google says the server is busy (503)."""
    for attempt in range(3):
        try:
            return client.models.generate_content(
                model=MODEL, contents=contents, config=config
            )
        except errors.ServerError:
            if attempt == 2:
                raise
            time.sleep(2)


def run_agent(prompt):
    result = {"answer": "", "tool_calls": [], "draft": None, "stopped": False}

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or "your_key" in api_key or "paste_your" in api_key:
        result["answer"] = "No real GEMINI_API_KEY found in .env"
        result["stopped"] = True
        return result

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    contents = [types.Content(role="user", parts=[types.Part(text=prompt)])]

    try:
        while True:
            response = call_model(client, contents, config)
            calls = response.function_calls or []

            # no tool wanted: this is the final answer
            if not calls:
                result["answer"] = response.text or ""
                return result

            # limit: max 2 tool calls per request
            if len(result["tool_calls"]) + len(calls) > MAX_TOOL_CALLS:
                result["answer"] = "Stopped: too many tool calls (limit is 2 per request)."
                result["stopped"] = True
                return result

            response_parts = []
            for call in calls:
                args = dict(call.args or {})
                tool_result = run_tool(call.name, args)
                result["tool_calls"].append(
                    {"name": call.name, "args": args, "result": tool_result}
                )

                # stop on failure
                if not tool_result["ok"]:
                    result["answer"] = "Stopped: " + tool_result["error"]
                    result["stopped"] = True
                    return result

                if call.name == "draft_ticket":
                    result["draft"] = tool_result["draft"]

                response_parts.append(
                    types.Part.from_function_response(name=call.name, response=tool_result)
                )

            # give the model its own request back plus our tool results
            contents.append(response.candidates[0].content)
            contents.append(types.Content(role="user", parts=response_parts))

    except errors.APIError as e:
        result["answer"] = f"Stopped: API error {e.code}. Try again in a minute."
        result["stopped"] = True
        return result


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Where is my order ORD-1002?"
    output = run_agent(prompt)
    for item in output["tool_calls"]:
        print("TOOL:", item["name"], item["args"])
        print("RESULT:", item["result"])
    if output["draft"]:
        print("DRAFT (not saved):", output["draft"])
    print("ANSWER:", output["answer"])
    print("STOPPED:", output["stopped"])
