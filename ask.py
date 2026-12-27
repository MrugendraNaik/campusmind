"""Ask from the terminal:  python ask.py "How many credits is the programme?" """
import argparse

from campusmind.assistant import DEFAULT_MODEL, Assistant

ap = argparse.ArgumentParser()
ap.add_argument("question", nargs="*")
ap.add_argument("--model", default=DEFAULT_MODEL, help="Ollama model name or path to a .gguf")
a = ap.parse_args()
bot = Assistant(a.model)


def show(q):
    r = bot.ask(q)
    print(f"\n{r['answer']}\n\nPassages used ({r['seconds']:.1f}s):")
    for s in r["sources"]:
        print(f"  page {'-'.join(map(str, s['pages']))}: {s['text'][:110]}...")


if a.question:
    show(" ".join(a.question))
else:
    print("Type a question, or press Enter on an empty line to stop.")
    while q := input("\n> ").strip():
        show(q)
