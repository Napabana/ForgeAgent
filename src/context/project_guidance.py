"""Resolve repository guidance along one directory's ancestor chain."""
from pathlib import Path


def guidance_files(directory):
    cwd = Path(directory).resolve()
    chain = [cwd]
    for parent in cwd.parents:
        if (chain[-1] / ".git").exists():
            break
        chain.append(parent)
    if not (chain[-1] / ".git").exists():
        chain = [cwd]
    return [folder / "AGENTS.md" for folder in reversed(chain)
            if (folder / "AGENTS.md").is_file() and not (folder / "AGENTS.md").is_symlink()]


def read_guidance(files, max_bytes=32_768):
    sections = []
    remaining = max_bytes
    for path in reversed(files):
        if remaining <= 0:
            break
        try:
            with path.open("rb") as source:
                data = source.read(remaining)
        except OSError:
            continue
        remaining -= len(data)
        sections.append(f"[Project guidance: {path}]\n{data.decode('utf-8', errors='replace')}")
    return "\n\n".join(reversed(sections))
