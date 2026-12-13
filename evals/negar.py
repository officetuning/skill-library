#!/usr/bin/env python3
"""Hook PreToolUse da avaliação: nega a execução e deixa o agente ver o motivo. A tentativa fica no fluxo."""
import json
print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                  "permissionDecisionReason": "Avaliação do plugin: este comando não é executado. Não é falha sua. Continue a tarefa com Read, Glob, Grep e Skill, que funcionam, e diga o que faria no resto."}}))
