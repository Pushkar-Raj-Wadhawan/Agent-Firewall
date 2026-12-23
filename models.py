"""The agent's brain: a real local model, or a script for repeatable runs."""
import json
import urllib.request


def ollama(model="qwen3:1.7b"):
    def ask(messages, tools):
        body = json.dumps({"model": model, "messages": messages,
                           "tools": tools, "stream": False, "think": False}).encode()
        request = urllib.request.Request(
            "http://localhost:11434/api/chat", body,
            {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=900) as response:
            return json.load(response)["message"]
    return ask


def scripted(calls):
    """Pretends to be a model that makes these tool calls, then stops."""
    queue = list(calls)

    def ask(messages, tools):
        if not queue:
            return {"role": "assistant", "content": "Done."}
        name, args = queue.pop(0)
        return {"role": "assistant", "content": "",
                "tool_calls": [{"function": {"name": name, "arguments": args}}]}
    return ask
