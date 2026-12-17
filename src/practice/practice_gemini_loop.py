import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

from practice_gemini_tool import MODEL, ORDER_STATUS_TOOL, ALLOWED_TOOLS

load_dotenv()


def run_agent(prompt):
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or "your_key" in api_key or "paste_your" in api_key:
        return "No real GEMINI_API_KEY found in .env"

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=[ORDER_STATUS_TOOL])],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    contents = [types.Content(role="user", parts=[types.Part(text=prompt)])]

    try:
        first = client.models.generate_content(
            model=MODEL, contents=contents, config=config
        )
        calls = first.function_calls or []
        if not calls:
            return first.text

        call = calls[0]
        print("Model asked for tool:", call.name, dict(call.args or {}))

        func = ALLOWED_TOOLS.get(call.name)
        if func is None:
            return "Blocked: that tool is not on the allowed list."

        try:
            result = func(**dict(call.args or {}))
        except TypeError:
            result = {"ok": False, "error": "Invalid arguments for tool"}
        print("Tool result:", result)

        # Give the model its own tool request back, plus our result
        contents.append(first.candidates[0].content)
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_function_response(name=call.name, response=result)],
            )
        )
        second = client.models.generate_content(
            model=MODEL, contents=contents, config=config
        )
        return second.text

    except errors.APIError as e:
        return f"API error {e.code}: stopping safely. Try again in a minute."


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Where is my order ORD-1002?"
    print("Final answer:", run_agent(prompt))
