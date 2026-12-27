"""OpenAI-compatible tool function schemas for asr-to-tool-bench."""

from __future__ import annotations

from typing import Any

TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "read_file": {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file at the given repository or filesystem path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path to read"},
                    "start_line": {
                        "type": "integer",
                        "description": "Optional 1-based start line",
                    },
                    "end_line": {
                        "type": "integer",
                        "description": "Optional 1-based end line",
                    },
                },
                "required": ["path"],
            },
        },
    },
    "search_code": {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": "Search code in the repository using ripgrep-style pattern matching.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Search pattern or symbol",
                    },
                    "path": {
                        "type": "string",
                        "description": "Optional directory or file glob",
                    },
                },
                "required": ["pattern"],
            },
        },
    },
    "git_status": {
        "type": "function",
        "function": {
            "name": "git_status",
            "description": "Inspect working tree status for a repository.",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {
                        "type": "string",
                        "description": "Repository name or path",
                    },
                    "short": {
                        "type": "boolean",
                        "description": "Use short status format",
                    },
                },
                "required": ["repo"],
            },
        },
    },
    "run_tests": {
        "type": "function",
        "function": {
            "name": "run_tests",
            "description": "Run the test suite for a project or specific test target.",
            "parameters": {
                "type": "object",
                "properties": {
                    "runner": {
                        "type": "string",
                        "enum": ["pytest", "unittest", "npm", "cargo", "nix"],
                    },
                    "target": {
                        "type": "string",
                        "description": "Optional test file or filter",
                    },
                    "verbose": {
                        "type": "boolean",
                        "description": "Enable verbose output",
                    },
                },
                "required": ["runner"],
            },
        },
    },
    "service_status": {
        "type": "function",
        "function": {
            "name": "service_status",
            "description": "Check or restart a systemd service on a host.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {"type": "string", "description": "Systemd unit name"},
                    "host": {"type": "string", "description": "Target hostname"},
                    "action": {"type": "string", "enum": ["status", "restart", "logs"]},
                },
                "required": ["service", "action"],
            },
        },
    },
    "k8s_get": {
        "type": "function",
        "function": {
            "name": "k8s_get",
            "description": "List Kubernetes resources in a namespace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resource": {
                        "type": "string",
                        "enum": ["pods", "deployments", "services", "nodes"],
                    },
                    "namespace": {
                        "type": "string",
                        "description": "Kubernetes namespace",
                    },
                    "all_namespaces": {"type": "boolean"},
                },
                "required": ["resource"],
            },
        },
    },
    "http_probe": {
        "type": "function",
        "function": {
            "name": "http_probe",
            "description": "Send an HTTP health/status probe to a local or remote endpoint.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Target URL including scheme and port",
                    },
                    "method": {"type": "string", "enum": ["GET", "HEAD", "POST"]},
                    "timeout_sec": {"type": "integer"},
                },
                "required": ["url", "method"],
            },
        },
    },
    "home_assistant": {
        "type": "function",
        "function": {
            "name": "home_assistant",
            "description": "Control or query a Home Assistant entity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "enum": ["light", "switch", "climate", "sensor"],
                    },
                    "entity_id": {
                        "type": "string",
                        "description": "Full Home Assistant entity ID",
                    },
                    "service": {
                        "type": "string",
                        "enum": ["turn_on", "turn_off", "toggle", "get_state"],
                    },
                },
                "required": ["domain", "entity_id", "service"],
            },
        },
    },
    "create_issue": {
        "type": "function",
        "function": {
            "name": "create_issue",
            "description": "Create a GitHub issue in a repository.",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "owner/repo slug"},
                    "title": {"type": "string"},
                    "labels": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["repo", "title"],
            },
        },
    },
    "schedule_timer": {
        "type": "function",
        "function": {
            "name": "schedule_timer",
            "description": "Schedule a one-shot reminder or timer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "duration_minutes": {"type": "integer"},
                    "label": {"type": "string"},
                },
                "required": ["duration_minutes", "label"],
            },
        },
    },
}
