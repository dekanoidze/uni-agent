"""Interactive console for the Constitution agent.

Run: python -m uniagent.cli      (run.bat opens the browser version, uniagent.web)
Pick a mode, type your text, read the verified result. Repeat until you choose 0.
"""

from __future__ import annotations

import json
import sys
import textwrap

MENU = {
    "1": ("ask", "Ask a question", "Example: რამდენი წლის უნდა იყოს პრეზიდენტობის კანდიდატი?"),
    "2": ("claim", "Check a claim (true / false / conditional / not in the Constitution)",
          "Example: საქართველოს პარლამენტი ორპალატიანია."),
    "3": ("situation", "Analyze a situation (lawful / unlawful / unclear)",
          "Example: პოლიციამ ადამიანი 80 საათით დააკავა, შემდეგ წარუდგინა სასამართლოს."),
    "4": (None, "Auto-detect the mode (costs 1 extra model call)", "Type anything; the router picks the mode."),
}
VERDICT_TEXT = {
    "supported": "SUPPORTED - the Constitution confirms it",
    "contradicted": "CONTRADICTED - the Constitution says otherwise",
    "conditional": "CONDITIONAL - true only under a condition that is not met today",
    "not_addressed": "NOT ADDRESSED - the Constitution does not say",
    "lawful": "LAWFUL - allowed, all conditions met",
    "unlawful": "UNLAWFUL - a constitutional condition is violated",
    "unclear": "UNCLEAR - not enough facts, or the Constitution leaves it to a law we do not have",
}
LINE = "=" * 72


def _wrap(text: str, indent: str = "  ") -> str:
    return "\n".join(textwrap.fill(p, width=88, initial_indent=indent, subsequent_indent=indent)
                     for p in text.splitlines() if p.strip())


def _print_menu(show_trace: bool) -> None:
    print(f"\n{LINE}\n  GEORGIAN CONSTITUTION ASSISTANT\n  Study project, not legal advice. Text is sent to Google's Gemini API.\n{LINE}")
    for key, (_, title, _) in MENU.items():
        print(f"  [{key}] {title}")
    print(f"  [t] Show step trace: {'ON' if show_trace else 'OFF'}")
    print("  [0] Exit")


def _print_result(state: dict, show_trace: bool) -> None:
    p = state["payload"]
    print(f"\n{LINE}")
    if show_trace:
        print("STEPS:")
        for step in state["trace"]:
            info = {k: v for k, v in step.items() if k != "node"}
            print(f"  - {step['node']:<9} {json.dumps(info, ensure_ascii=False)}")
        print()
    print(f"MODE: {state['mode']}    CHECKED BY CODE: {'yes' if state['verified'] else 'NO'}")
    if p["refused"]:
        print("\nNO ANSWER GIVEN:")
        print(_wrap(p["refusal_reason"] or ""))
    else:
        if p["verdict"]:
            print(f"\nVERDICT: {VERDICT_TEXT.get(p['verdict'], p['verdict'])}")
        print("\nANSWER:")
        print(_wrap(p["answer"]))
        if p["citations"]:
            print("\nQUOTES FROM THE CONSTITUTION (each verified word-for-word):")
            for c in p["citations"]:
                para = f", paragraph {c['paragraph']}" if c.get("paragraph") else ""
                print(f"  Article {c['article_number']}{para}:")
                print(_wrap(f"«{c['quote']}»", indent="    "))
    print(LINE)


def main() -> None:
    for stream in (sys.stdout, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print("Loading (first start takes ~20 seconds)...")
    from uniagent import agent  # heavy imports after the banner

    show_trace = False
    while True:
        _print_menu(show_trace)
        choice = input("\nChoose: ").strip().lower()
        if choice == "0":
            print("Bye.")
            return
        if choice == "t":
            show_trace = not show_trace
            continue
        if choice not in MENU:
            print("Please type 1, 2, 3, 4, t or 0.")
            continue
        mode, title, example = MENU[choice]
        print(f"\n{title}\n{example}\n(empty line = back to menu)")
        while True:
            text = input("\n> ").strip()
            if not text:
                break
            try:
                state = agent.run(text, mode)
            except Exception as e:  # noqa: BLE001 - keep the console alive
                print(f"\nERROR: {type(e).__name__}: {e}")
                continue
            _print_result(state, show_trace)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")
