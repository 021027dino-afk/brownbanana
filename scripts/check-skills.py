#!/usr/bin/env python3
"""Check that skills-lock.json and .claude/skills/ agree.

Usage: scripts/check-skills.py [repo-root]   (default: this repository)
Exits 1 and lists every problem when they disagree.
"""
import json
import sys
from pathlib import Path

REQUIRED = ("source", "sourceType", "skillPath", "computedHash")


def install_dir(name: str) -> str:
    """Folder the skills CLI installs a lock name into ("ns::skill" -> "ns-skill")."""
    return name.replace("::", "-")


def check(root: Path) -> list[str]:
    problems = []
    skills_dir = root / ".claude" / "skills"
    locked = json.loads((root / "skills-lock.json").read_text())["skills"]
    locked_dirs = {install_dir(name) for name in locked}

    installed = {}
    for entry in sorted(skills_dir.iterdir()) if skills_dir.is_dir() else []:
        if entry.is_symlink() and not entry.exists():
            problems.append(f"{entry.name}: .claude/skills/{entry.name} is a broken symlink")
        elif entry.is_dir():
            installed[entry.name] = entry
        else:
            problems.append(f"{entry.name}: not a skill folder (.claude/skills/{entry.name} is a file)")

    for name, path in installed.items():
        if name not in locked_dirs:
            problems.append(f"{name}: installed but not in skills-lock.json")
        if not (path / "SKILL.md").is_file():
            problems.append(f"{name}: no SKILL.md in .claude/skills/{name}")

    broken = {p.split(":")[0] for p in problems if "broken symlink" in p}
    for name, entry in sorted(locked.items()):
        if install_dir(name) not in installed and install_dir(name) not in broken:
            problems.append(f"{name}: in skills-lock.json but not installed")
        for key in REQUIRED:
            if not entry.get(key):
                problems.append(f"{name}: lock entry lacks {key}")
    return problems


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    problems = check(root)
    for p in problems:
        print(p, file=sys.stderr)
    if problems:
        return 1
    print(f"ok: {len(json.loads((root / 'skills-lock.json').read_text())['skills'])} skills match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
