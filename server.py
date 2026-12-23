"""The firewall as a web service, so any agent can call it."""
import logging

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from firewall.core import Firewall

app = FastAPI()
sessions = {}  # one firewall per agent session, kept in memory
counts = {"allow": 0, "ask": 0, "block": 0}
logging.basicConfig(filename="firewall.log", level=logging.INFO, format="%(asctime)s %(message)s")


class Scan(BaseModel):
    session: str
    text: str


class Call(BaseModel):
    session: str
    tool: str
    args: dict


@app.post("/scan")
def scan(item: Scan):
    fw = sessions.setdefault(item.session, Firewall())
    return {"tainted": fw.scan_result(item.text)}


@app.post("/check")
def check(call: Call):
    decision = sessions.setdefault(call.session, Firewall()).check(call.tool, call.args)
    counts[decision.action] += 1
    # Arguments are not logged, because they may hold secrets
    logging.info("%r %r %s %s", call.session, call.tool, decision.action, decision.reason)
    return decision


@app.get("/", response_class=HTMLResponse)
def page():
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in counts.items())
    return f"<h1>Agent firewall</h1><table border=1>{rows}</table>"
