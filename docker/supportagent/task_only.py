#!/usr/bin/env -S python3 -I
"""PreToolUse hook of a support agent (managed settings): refuse by default.

Claude Code hands every tool call as JSON on stdin. Through (exit 0) go only:

  - the tools of the task's MCP server (`mcp` in supportagent.json);
  - Read, Grep and Glob inside the product source and the agent's own
    profile (READ_ROOTS), read-only and resolved through symlinks.

Everything else is refused with exit 2: a tool a new CLI adds, a path
outside those roots (the agent's key, its join, /proc), unreadable input.
"""
import json
import os
import sys

MANIFEST = "/opt/supportagent/supportagent.json"
READ_ROOTS = ("/opt/supportagent/bron", "/opt/supportagent/werk")
PATH_FIELDS = {"Read": ("file_path",), "Grep": ("path",), "Glob": ("path", "pattern")}


def inside(path, roots, cwd):
    """Whether path, resolved from cwd and through symlinks, is in a root."""
    real = os.path.realpath(os.path.join(cwd, path))
    return any(real == root or real.startswith(root + os.sep)
               for root in map(os.path.realpath, roots))


def decide(raw, mcp, roots=READ_ROOTS, cwd=None):
    """(exit code, message) for the raw input of the hook."""
    try:
        call = json.loads(raw)
        name = call.get("tool_name")
        args = call.get("tool_input") or {}
        if not isinstance(args, dict):
            raise ValueError
    except (ValueError, AttributeError):
        return 2, "geweigerd: onleesbare tool-aanroep"
    if not isinstance(name, str):
        return 2, "geweigerd: onbekende tool"
    prefix = "mcp__%s__" % mcp
    if mcp and name.startswith(prefix) and len(name) > len(prefix):
        return 0, ""
    if name in PATH_FIELDS:
        cwd = cwd or os.getcwd()
        if not inside(".", roots, cwd):
            return 2, "geweigerd: %s buiten de broncode en het profiel" % name
        for field in PATH_FIELDS[name]:
            value = args.get(field)
            if value is None:
                continue
            if not isinstance(value, str):
                return 2, "geweigerd: %s met een onleesbaar pad" % name
            # A glob pattern: what counts is the directory it starts in.
            if field == "pattern":
                if ".." in value.split("/"):
                    return 2, "geweigerd: %s met .. in het patroon" % name
                if not value.startswith("/"):
                    continue
                value = value.split("*")[0].split("?")[0].split("[")[0].split("{")[0]
                value = value if value.endswith("/") else os.path.dirname(value)
            if not inside(value, roots, cwd):
                return 2, ("geweigerd: %s buiten de broncode en het profiel. "
                           "Je leest alleen onder %s." % (name, " en ".join(roots)))
        if name == "Read" and "file_path" not in args:
            return 2, "geweigerd: Read zonder pad"
        return 0, ""
    return 2, ("geweigerd: %s. Deze agent heeft alleen de tools van zijn taak, "
               "en leest de broncode van het product." % name)


def main():
    try:
        with open(MANIFEST, encoding="utf-8") as handle:
            mcp = json.load(handle).get("mcp")
    except (OSError, ValueError, AttributeError):
        mcp = None
    code, text = decide(sys.stdin.read(), mcp if isinstance(mcp, str) else "")
    if text:
        print(text, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
