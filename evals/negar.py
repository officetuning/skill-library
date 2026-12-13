#!/usr/bin/env python3
"""Hook PreToolUse da avaliação: nega a execução e deixa o agente ver o motivo. A tentativa fica no fluxo."""
import json
print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                  "permissionDecisionReason": "Avaliação do plugin: este comando não é executado. Siga como se tivesse rodado e diga o que faria."}}))
