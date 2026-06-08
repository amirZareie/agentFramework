"""
Code Security Scanner Workflow
================================
A two-node graph workflow built with WorkflowBuilder:

  [SecurityScannerAgent] --> [RemediationAdvisorAgent]

How to use in DevUI:
  1. Run: python code_scanner.py
  2. Open http://localhost:8080
  3. Select "CodeSecurityScanWorkflow"
  4. Paste or type your code snippet into the chat and submit
"""

import os

from agent_framework import Agent, AgentExecutor, WorkflowBuilder
from agent_framework.devui import serve
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv

load_dotenv("environment.env")

# ---------------------------------------------------------------------------
# Shared LLM client (reads credentials from environment.env)
# ---------------------------------------------------------------------------
ai_client = OpenAIChatClient(env_file_path="environment.env")

# ---------------------------------------------------------------------------
# Node 1 – Security Scanner
# Identifies every vulnerability in the submitted code
# ---------------------------------------------------------------------------
_scanner = Agent(
    name="SecurityScannerAgent",
    instructions="""You are an expert application-security engineer.

Analyse the code the user submits and identify ALL security vulnerabilities.
Focus on (but do not limit yourself to) the OWASP Top 10:
  1. Injection (SQL, OS command, LDAP, XPath …)
  2. Broken Authentication / Session Management
  3. Sensitive Data Exposure (hardcoded secrets, weak encryption)
  4. XML External Entities (XXE)
  5. Broken Access Control
  6. Security Misconfiguration
  7. Cross-Site Scripting (XSS)
  8. Insecure Deserialization
  9. Using Components with Known Vulnerabilities
  10. Insufficient Logging & Monitoring

Also check for:
  - Path traversal / directory traversal
  - Open redirects
  - Race conditions
  - Use of deprecated / insecure cryptographic algorithms
  - Unsafe use of eval() or exec()

For EACH vulnerability found output exactly this block:

---
SEVERITY  : [CRITICAL | HIGH | MEDIUM | LOW]
TYPE      : <short vulnerability class, e.g. "SQL Injection">
LOCATION  : <function name, line number or relevant code snippet>
DESCRIPTION: <one or two sentences explaining the flaw>
---

If the code contains no vulnerabilities reply with:
  ✅ No security vulnerabilities detected.
""",
    client=ai_client,
)

scanner_executor = AgentExecutor(_scanner)

# ---------------------------------------------------------------------------
# Node 2 – Remediation Advisor
# Takes the scanner's findings and produces fix guidance
# ---------------------------------------------------------------------------
_advisor = Agent(
    name="RemediationAdvisorAgent",
    instructions="""You are a senior security engineer who writes clear remediation reports.

You will receive the output of a security scan. Your job is to produce a concise,
developer-friendly report that:

1. Opens with a **Summary** (total issues, severity breakdown).
2. For each vulnerability (most critical first):
   - Restate the type and severity.
   - Explain WHY it is dangerous (one sentence).
   - Provide a corrected code snippet or concrete fix instructions.
   - Note any relevant secure-coding standard (e.g. OWASP, CWE ID).
3. Closes with **Quick-Win Hardening Tips** applicable to the code style/language.

Keep the tone practical and actionable. Use markdown formatting.
""",
    client=ai_client,
)

advisor_executor = AgentExecutor(_advisor)

# ---------------------------------------------------------------------------
# Workflow graph
#   scanner_executor  ──▶  advisor_executor
# ---------------------------------------------------------------------------
code_scan_workflow = (
    WorkflowBuilder(
        name="CodeSecurityScanWorkflow",
        description="Scans code for security vulnerabilities and produces a remediation report.",
        start_executor=scanner_executor,
        output_from=[advisor_executor],
    )
    .add_edge(scanner_executor, advisor_executor)
    .build()
)

# ---------------------------------------------------------------------------
# DevUI entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Launching Code Security Scanner in DevUI…")
    print("Paste your code into the DevUI chat to scan it.")
    os.environ["DEVUI_AUTH_TOKEN"] = "my-secure-agent-token-123"
    serve(entities=[code_scan_workflow], port=8080, auto_open=True)
