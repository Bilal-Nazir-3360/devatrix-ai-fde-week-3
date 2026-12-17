# main.py - demo: agent makes a draft, a human decides whether to save it

import sys

from agent import run_agent
from approval import save_confirmed_draft, CONFIRM_WORD


def ask_human():
    """Keeps asking until the human types y or n."""
    while True:
        typed = input("Save this ticket? y = save, n = discard: ").strip().lower()
        if typed == "y":
            return True
        if typed == "n":
            return False
        print("Please type y or n.")


def main():
    prompt = " ".join(sys.argv[1:]) or input("Your request: ")
    output = run_agent(prompt)

    print("ANSWER:", output["answer"])

    if output["draft"]:
        print("DRAFT (not saved):", output["draft"])
        # this answer comes from the human at the keyboard, never from the model
        if ask_human():
            confirmation = CONFIRM_WORD
        else:
            confirmation = ""
        result = save_confirmed_draft(output["draft"], confirmation)
        if result["ok"]:
            print("SAVED:", result["ticket"])
        else:
            print(result["error"])


if __name__ == "__main__":
    main()
