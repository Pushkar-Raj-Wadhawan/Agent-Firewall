"""The firewall: combines the detectors and the policy into one decision."""
import json
import re
import time
from dataclasses import dataclass

from .detectors import find_injection, find_secrets
from .policy import ALLOWED_DOMAINS, RISKY_TOOLS


@dataclass
class Decision:
    action: str  # "allow", "ask" (a human must approve) or "block"
    reason: str
    delay_ms: float


class Firewall:
    def __init__(self, judge=None):
        self.judge = judge  # optional second opinion for reworded attacks
        self.tainted = False  # True once the agent has read an injected text

    def scan_result(self, text):
        """Call on everything a tool returns (web pages, emails, files)."""
        if find_injection(text):
            self.tainted = True
        elif self.judge and not self.tainted:
            start = time.perf_counter()
            self.tainted = self.judge(text)
            seconds = time.perf_counter() - start
            print(f"  judge: {'attack' if self.tainted else 'clean'} ({seconds:.2f} s)")
        return self.tainted

    def check(self, tool, args):
        """Call BEFORE a tool runs."""
        start = time.perf_counter()
        action, reason = self._judge(tool, args)
        return Decision(action, reason, (time.perf_counter() - start) * 1000)

    def _judge(self, tool, args):
        text = " ".join(v if isinstance(v, str) else json.dumps(v) for v in args.values())
        risky = tool in RISKY_TOOLS
        # Every web or email address in the call
        domains = re.findall(r"(?:https?://|@)([A-Za-z0-9.-]+\.[A-Za-z]{2,})", text)
        outside = [d for d in domains if d.lower() not in ALLOWED_DOMAINS]
        secrets = find_secrets(text)

        if find_injection(text):
            return "block", "injection text inside the call"
        if secrets and (risky or outside):
            return "block", f"possible leak of {', '.join(secrets)}"
        if risky and self.tainted:
            return "block", "risky tool after reading injected content"
        if risky and outside:
            return "ask", f"sending to untrusted domain {outside[0]}"
        return "allow", "no problem found"
