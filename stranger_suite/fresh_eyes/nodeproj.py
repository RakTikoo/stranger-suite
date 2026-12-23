"""Node/npm project awareness for Fresh-Eyes.

A project with a package.json at its root is a Node project. Fresh-Eyes
reads that file the way it reads requirements.txt for a Python project:
the `scripts` table names the commands a stranger is expected to run,
`main` names the entry file, and the dependency tables say what
`npm install` is supposed to provide. package-lock.json is never parsed
— only its presence matters (`npm ci` cannot work without one).

A malformed package.json is bad input, not a crash: load_package_json
raises ValueError with a one-line message, which the CLI turns into its
usual exit-2 error (never a traceback).
"""

from __future__ import annotations

import json
import os
import re

_SCRIPT_EXTS = (".js", ".mjs", ".cjs")


def load_package_json(root):
    """Return the parsed package.json dict at *root*, or None if absent.

    Raises ValueError (one line) when the file exists but is not a JSON
    object — a broken package.json would stop a real stranger too, and
    naming it cleanly beats crashing on it.
    """
    path = os.path.join(root, "package.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"package.json is not valid JSON (line {e.lineno}: {e.msg}); "
            "fix package.json and try again") from None
    if not isinstance(data, dict):
        raise ValueError(
            "package.json must contain a JSON object at the top level")
    return data


def package_scripts(pkg):
    """The `scripts` table as {name: command}; {} when absent/misshapen."""
    scripts = (pkg or {}).get("scripts")
    if not isinstance(scripts, dict):
        return {}
    return {str(k): str(v) for k, v in scripts.items()}


def package_main(pkg):
    """The `main` entry file, or None."""
    main = (pkg or {}).get("main")
    return main if isinstance(main, str) and main else None


def package_dependencies(pkg):
    """All declared dependency names (dependencies + devDependencies)."""
    names = set()
    for key in ("dependencies", "devDependencies"):
        deps = (pkg or {}).get(key)
        if isinstance(deps, dict):
            names.update(str(k) for k in deps)
    return names


def is_install_command(command):
    """Install/setup steps (npm install, npm ci, pip install) — these
    prepare the project; they are not the run itself."""
    c = command.strip()
    return bool(
        re.match(r"^(npm|npx)\s+(install|ci|i)\b", c)
        or re.match(r"^(python3?\s+-m\s+)?pip3?\s+install\b", c)
    )


def is_project_run_command(command, scripts=None):
    """Does this command run the project itself (vs. a setup step)?

    Python: invokes a script file. Node: `node <file>`, `npm start`, or
    `npm run <script>` for a script package.json actually defines (any
    script name when the caller does not know the table).
    """
    c = command.strip()
    toks = c.replace("'", " ").replace('"', " ").split()
    if any(t.endswith((".py",) + _SCRIPT_EXTS) for t in toks):
        return True
    if re.match(r"^node\s+\S+", c):
        return True
    if re.match(r"^npm\s+start\b", c):
        return True
    m = re.match(r"^npm\s+run\s+([\w:.-]+)", c)
    if m:
        return scripts is None or m.group(1) in scripts
    return False
