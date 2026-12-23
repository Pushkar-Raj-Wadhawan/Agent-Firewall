# Agent firewall
Checks each tool call of an AI agent for prompt injection and data leaks before it runs.

## Run
    python3 agent.py              # scripted demo
    python3 agent.py --live       # local model (Ollama)
    python3 evaluate.py           # rules only
    python3 evaluate.py --judge   # rules + model judge (delete results_judge.json to redo)

## Service
    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    uvicorn server:app            # open http://127.0.0.1:8000

## How it works
Tool result -> rules (+ optional judge) -> session marked tainted.
Tool call -> injection / secret / domain / taint checks -> allow, ask or block.

## Limits
- Small hand-written test set, not a benchmark.
- Regex rules miss rewording and other languages.
- Guards tool calls, not what the model says in its reply.
- The service has no login and forgets sessions on restart. It does not use the judge.
- Only tools listed as risky are restricted by taint.
