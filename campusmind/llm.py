"""Talks to a small model on this machine only.

ollama  default. Calls the Ollama server on 127.0.0.1.
gguf    optional. Loads a .gguf file through llama-cpp-python, no server at all.
"""
import json
import os
import urllib.error
import urllib.request

import psutil

ERROR = "[model error]"
HOST = "http://127.0.0.1:11434"
OPTIONS = {"temperature": 0, "seed": 7, "num_ctx": 4096, "num_predict": 160}
# A system-wide proxy must never see a request, so proxies are switched off here.
_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


class Ollama:
    def __init__(self, model):
        self.name = model
        try:
            names = [m["name"] for m in self._call("/api/tags")["models"]]
        except urllib.error.URLError:
            raise SystemExit("Ollama is not running. Install it from https://ollama.com, "
                             "open it once, then try again.")
        if model not in names and f"{model}:latest" not in names:
            raise SystemExit(f"Model not found. Run:  ollama pull {model}")

    def _call(self, path, body=None):
        data = json.dumps(body).encode() if body else None
        req = urllib.request.Request(HOST + path, data, {"Content-Type": "application/json"})
        with _open(req, timeout=600) as r:
            return json.load(r)

    def chat(self, system, user):
        try:
            out = self._call("/api/chat", {
                "model": self.name, "stream": False, "options": OPTIONS,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]})
        except urllib.error.HTTPError as e:      # e.g. Ollama stops a model stuck in a loop
            return f"{ERROR} {e.read().decode(errors='replace')[:200]}"
        return out["message"]["content"].strip()

    def memory_mb(self):
        """Loaded model size as Ollama reports it (RAM + VRAM), plus this program."""
        loaded = [m for m in self._call("/api/ps")["models"]
                  if m["name"].split(":latest")[0] == self.name.split(":latest")[0]]
        model = sum(m.get("size", 0) for m in loaded)
        return (model + psutil.Process().memory_info().rss) / 1e6


class Gguf:
    def __init__(self, path):
        from llama_cpp import Llama
        self.name = os.path.basename(path)
        self.model = Llama(path, n_ctx=OPTIONS["num_ctx"], seed=7, verbose=False)

    def chat(self, system, user):
        out = self.model.create_chat_completion(
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0, max_tokens=OPTIONS["num_predict"])
        return out["choices"][0]["message"]["content"].strip()

    def memory_mb(self):
        return psutil.Process().memory_info().rss / 1e6


def load(model):
    return Gguf(model) if model.endswith(".gguf") else Ollama(model)
