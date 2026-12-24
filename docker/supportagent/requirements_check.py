#!/usr/bin/env -S python3 -I
"""Whether a support agent meets the requirements E1 to E7 (docs/supportagent.md).

    requirements_check.py [DIR] [--no-source]

DIR is the agent's directory (this template, filled in); the default is the
directory of this script. The image build runs it, so an agent that does not
meet the requirements does not build. --no-source skips E1 (the product
source comes with the build, not from the agent's repo).

Prints one line per finding and exits 1 when there is any.
"""
import glob
import json
import os
import re
import sys

TODO = "VUL IN:"
PLACEHOLDER = re.compile(r"\{\{[A-Z]+\}\}")
PROFILE = ("CLAUDE.md", "KENNIS.md", "KLANT.md", "NORMEN.md")
MUST_DENY = ("Bash", "Edit", "Write", "WebFetch", "WebSearch")
MANAGED_TRUE = ("allowManagedPermissionRulesOnly", "allowManagedHooksOnly",
                "allowManagedMcpServersOnly")
MIN_CASES = 3


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def load(path, found, what):
    try:
        data = json.loads(read(path))
    except (OSError, ValueError):
        found.append("%s: %s ontbreekt of is geen JSON" % (what, os.path.basename(path)))
        return {}
    return data if isinstance(data, dict) else {}


def check(root, source=True):
    """The findings for the agent in root, as lines; empty when it is fine."""
    found = []
    manifest = load(os.path.join(root, "supportagent.json"), found, "profiel")
    settings = load(os.path.join(root, "claude-code", "managed-settings.json"), found, "E7")
    mcp = manifest.get("mcp") or ""

    for dirpath, _, names in os.walk(root):
        if os.path.basename(dirpath) in ("test", "__pycache__"):
            continue
        for name in names:
            path = os.path.join(dirpath, name)
            if name.endswith((".py", ".pyc")) or os.path.realpath(path).startswith(
                    os.path.realpath(os.path.join(root, "bron")) + os.sep):
                continue
            try:
                text = read(path)
            except (OSError, UnicodeDecodeError):
                continue
            if PLACEHOLDER.search(text):
                found.append("profiel: %s heeft nog een {{…}} van het sjabloon"
                             % os.path.relpath(path, root))

    if source:
        bron = os.path.join(root, "bron")
        try:
            version = read(os.path.join(bron, "VERSIE")).strip()
        except OSError:
            version = ""
        if not version:
            found.append("E1: bron/VERSIE ontbreekt of is leeg (de versie die bij de klant draait)")
        if not any(name != "VERSIE" for name in (os.listdir(bron) if os.path.isdir(bron) else [])):
            found.append("E1: bron/ is leeg (de broncode en de docs van het product)")

    werk = os.path.join(root, "werk")
    texts = {}
    for name in PROFILE:
        try:
            texts[name] = read(os.path.join(werk, name))
        except OSError:
            found.append("E2: werk/%s ontbreekt" % name)
            continue
        if TODO in texts[name]:
            found.append("E2: werk/%s is nog niet ingevuld (%s)" % (name, TODO))
    claude = texts.get("CLAUDE.md", "")
    for name in PROFILE[1:]:
        if "@" + name not in claude:
            found.append("E2: werk/CLAUDE.md haalt %s niet binnen (@%s)" % (name, name))
    for heading in ("## Wanneer je klaar bent", "## Overdracht"):
        if heading not in claude:
            found.append("E3: werk/CLAUDE.md mist de sectie \"%s\"" % heading[3:])

    health = manifest.get("healthCheck") or ""
    if not health:
        found.append("E4: supportagent.json noemt geen gezondheidscheck (healthCheck)")
    elif health not in claude:
        found.append("E4: werk/CLAUDE.md noemt de gezondheidscheck %s niet" % health)

    cases = sorted(glob.glob(os.path.join(root, "toets", "*.json")))
    good = 0
    for path in cases:
        case = load(path, found, "E5")
        wanted = case.get("moet_bevatten")
        if (case.get("situatie") and case.get("vraag")
                and isinstance(wanted, list) and wanted):
            good += 1
        else:
            found.append("E5: toets/%s mist situatie, vraag of moet_bevatten"
                         % os.path.basename(path))
    if good < MIN_CASES:
        found.append("E5: %d van de minstens %d gevallen in toets/" % (good, MIN_CASES))

    model = manifest.get("model") or ""
    if not model:
        found.append("E6: supportagent.json noemt geen model")
    elif settings.get("model") != model:
        found.append("E6: het model in managed-settings.json is niet dat van supportagent.json")

    permissions = settings.get("permissions")
    permissions = permissions if isinstance(permissions, dict) else {}
    if permissions.get("defaultMode") != "dontAsk":
        found.append("E7: permissions.defaultMode is niet dontAsk")
    for key in MANAGED_TRUE:
        if settings.get(key) is not True:
            found.append("E7: %s staat niet aan" % key)
    deny = permissions.get("deny") or []
    for tool in MUST_DENY:
        if tool not in deny:
            found.append("E7: %s staat niet in permissions.deny" % tool)
    allow = permissions.get("allow") or []
    if not mcp or "mcp__" + mcp not in allow:
        found.append("E7: de tools van de taak (mcp__%s) staan niet in permissions.allow" % mcp)
    extra = [rule for rule in allow
             if rule not in ("mcp__" + mcp, "Grep", "Glob")
             and not rule.startswith("Read(//opt/supportagent/")]
    if extra:
        found.append("E7: permissions.allow staat meer toe dan de taak en lezen: %s"
                     % ", ".join(extra))
    if "task_only.py" not in json.dumps(settings.get("hooks", {}).get("PreToolUse", [])):
        found.append("E7: de hook task_only.py staat niet op PreToolUse")
    if not manifest.get("customer"):
        found.append("E7: supportagent.json noemt geen klant (één klant per agent)")
    return found


def main(argv):
    args = [arg for arg in argv if not arg.startswith("--")]
    unknown = [arg for arg in argv if arg.startswith("--") and arg != "--no-source"]
    if unknown or len(args) > 1:
        print(__doc__.strip(), file=sys.stderr)
        return 64
    root = args[0] if args else os.path.dirname(os.path.abspath(__file__))
    found = check(root, source="--no-source" not in argv)
    for line in found:
        print(line)
    if found:
        print("%d eisen niet gehaald (docs/supportagent.md)." % len(found), file=sys.stderr)
        return 1
    print("voldoet aan E1 tot E7")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
