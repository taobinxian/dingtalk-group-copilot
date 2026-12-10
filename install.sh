#!/bin/sh
set -eu
repo_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec python3 - "$repo_dir" "$@" <<'PY'
import argparse
import os
from pathlib import Path
import shutil
import sys

if sys.version_info < (3, 9):
    raise SystemExit("Python >= 3.9 is required.")

repo = Path(sys.argv[1])
parser = argparse.ArgumentParser(description="Install the dingtalk-group-copilot skill.")
parser.add_argument("--skill-dir", action="append", type=Path)
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args(sys.argv[2:])

home = Path.home()
codex_home = Path(os.environ.get("CODEX_HOME") or home / ".codex")
roots = [home / ".agents", codex_home, home / ".claude", home / ".cursor", home / ".gemini" / "antigravity"]
available = [root / "skills" for root in roots if root.is_dir()]
destinations = args.skill_dir or available or [home / ".agents" / "skills"]
skill_dirs = sorted({(root.expanduser().resolve() / "dingtalk-group-copilot") for root in destinations})

for target in skill_dirs:
    print(f"Skill: {target}")

if args.dry_run:
    raise SystemExit(0)

for target in skill_dirs:
    scripts_dir = target / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(repo / "SKILL.md", target / "SKILL.md")
    poll_dst = scripts_dir / "poll_group.py"
    shutil.copyfile(repo / "scripts" / "poll_group.py", poll_dst)
    poll_dst.chmod(0o755)
PY
