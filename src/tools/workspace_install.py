"""Launch local pip installations with only the project dependency tree writable."""
import os
from pathlib import Path
import re
import shlex
import sys


def pip_arguments(command):
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    for prefix in (["pip", "install"], ["pip3", "install"],
                   ["python", "-m", "pip", "install"], ["python3", "-m", "pip", "install"]):
        if words[:len(prefix)] == prefix:
            args = words[len(prefix):]
            if args and all(re.fullmatch(r"[A-Za-z0-9_./+=:@,~-]+", arg) for arg in args):
                return args
    return None


def bubblewrap():
    path = Path(os.environ.get("FORGE_AGENT_BWRAP", "/usr/bin/bwrap"))
    if sys.platform == "linux" and path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
        return str(path.resolve())
    return None


def workspace_command(binary, root, cwd, command, *, install=False):
    root = Path(root).resolve(strict=True)
    cwd = Path(cwd or root)
    cwd = (root / cwd).resolve(strict=True)
    cwd.relative_to(root)
    if Path(binary).resolve().is_relative_to(root):
        raise ValueError("Bubblewrap must be installed outside the repository being edited")
    if root == Path(root.anchor):
        raise ValueError("A filesystem root cannot be a package workspace")
    cmd = [binary, "--unshare-all", "--share-net", "--die-with-parent", "--new-session",
           "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/deps",
           "--setenv", "PIP_TARGET", "/deps/site", "--setenv", "PIP_CACHE_DIR", "/deps/cache",
           "--setenv", "TMPDIR", "/tmp", "--ro-bind", "/usr", "/usr"]
    for path in ("/lib", "/lib64", "/bin", "/etc/ssl/certs", "/etc/resolv.conf", "/etc/hosts"):
        if os.path.exists(path):
            cmd.extend(["--ro-bind", path, path])
    cmd.extend(["--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                "--ro-bind" if install else "--bind", str(root), "/workspace"])
    if install:
        deps = root / ".forge-deps"
        if deps.is_symlink():
            raise ValueError("Project dependency directory cannot be a symlink")
        deps.mkdir(exist_ok=True, mode=0o700)
        cmd.extend(["--bind", str(deps), "/deps"])
    else:
        cmd.extend(["--setenv", "HOME", "/tmp", "--setenv", "PYTHONPATH", "/workspace/.forge-deps/site"])
        git_dir = root / ".git"
        if git_dir.exists():
            cmd.extend(["--ro-bind", str(git_dir), "/workspace/.git"])
    cmd.extend(["--chdir", str(Path("/workspace") / cwd.relative_to(root)), *command])
    return shlex.join(cmd)
