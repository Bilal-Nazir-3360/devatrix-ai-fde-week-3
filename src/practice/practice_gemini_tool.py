import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from practice_order_status import get_order_status

load_dotenv()

# Change the model in .env with GEMINI_MODEL=... if this one is not available
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

ORDER_STATUS_TOOL = types.FunctionDeclaration(
    name="get_order_status",
    description="Look up the current status of one order by its order ID, e.g. ORD-1001.",
    parameters=types.Schema(
        type="OBJECT",
        properties={
            "order_id": types.Schema(
                type="STRING",
                description="The order ID, e.g. ORD-1001",
            )
        },
        required=["order_id"],
    ),
)

ALLOWED_TOOLS = {"get_order_status": get_order_status}


def main():
    prompt = " ".join(sys.argv[1:]) or "Where is my order ORD-1002?"

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or "your_key" in api_key or "paste_your" in api_key:
        print("No real GEMINI_API_KEY found in .env")
        return

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=[ORDER_STATUS_TOOL])],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    response = client.models.generate_content(
        model=MODEL, contents=prompt, config=config
    )

    calls = response.function_calls or []
    if not calls:
        print("Model did not call a tool. It said:", response.text)
        return

    call = calls[0]
    args = dict(call.args or {})
    print("Model asked for tool:", call.name, args)

    func = ALLOWED_TOOLS.get(call.name)
    if func is None:
        print("Blocked: tool not on the allowed list")
        return

    print("Our code ran it:", func(**args))


if __name__ == "__main__":
    main()
