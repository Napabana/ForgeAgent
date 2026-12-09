import os
from pathlib import Path
import shutil
import pytest

from tools import workspace_install
from tools.shell_tool import ShellTool, matches_deny_pattern


def test_privilege_command_and_search_arguments():
    assert not matches_deny_pattern("rg easysudoku", "sudo")
    assert not matches_deny_pattern("rg 'sudo' sudoku.py", "sudo")
    assert matches_deny_pattern("ls && /usr/bin/sudo true", "sudo")
    assert matches_deny_pattern("FOO=1 sudo true", "sudo")


def test_install_confined_from_source_and_host(tmp_path, monkeypatch):
    binary = shutil.which("bwrap")
    if not binary:
        pytest.skip("requires bubblewrap")
    monkeypatch.setattr(workspace_install, "bubblewrap", lambda: binary)
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "outside"
    (repo / "setup.py").write_text(
        "from pathlib import Path\nfrom setuptools import setup\n"
        "Path('/deps/install-ran').touch()\n"
        f"for path in ['/workspace/unwanted', {str(outside)!r}]:\n"
        "    try: Path(path).touch()\n"
        "    except OSError: continue\n"
        "    raise RuntimeError('write escaped dependency directory')\n"
        "setup(name='local-probe',version='1')\n")
    tool = ShellTool(default_cwd=str(repo))
    # Build from a writable private copy: source-only legacy builds can need egg-info writes.
    import tarfile
    with tarfile.open(repo / "probe.tar.gz", "w:gz") as tar:
        tar.add(repo / "setup.py", arcname="local-probe/setup.py")
    result = tool.execute({"cmd": "pip install --no-index --no-deps --no-build-isolation ./probe.tar.gz"})
    assert result.success, result.output
    assert (repo / ".forge-deps/install-ran").exists()
    assert not outside.exists() and not (repo / "unwanted").exists()


def test_workspace_script_follows_only_in_workspace_symlinks(tmp_path, monkeypatch):
    binary = shutil.which("bwrap")
    if not binary:
        pytest.skip("requires bubblewrap")
    monkeypatch.setattr(workspace_install, "bubblewrap", lambda: binary)
    repo = tmp_path / "project"
    repo.mkdir()
    (repo / "link").symlink_to(tmp_path)
    shell = ShellTool(default_cwd=str(repo), workspace_shell=True)
    assert shell.execute({"cmd": "touch local"}).success
    assert (repo / "local").is_file()
    assert not shell.execute({"cmd": "touch link/external"}).success
    assert not (tmp_path / "external").exists()


def test_launcher_helper_cannot_be_supplied_by_target_repo(tmp_path, monkeypatch):
    helper = tmp_path / "bwrap"
    helper.write_text("fixture")
    helper.chmod(0o700)
    monkeypatch.setenv("FORGE_AGENT_BWRAP", str(helper))
    if os.name == "posix":
        assert workspace_install.bubblewrap() == str(helper)
    with pytest.raises(ValueError, match="outside"):
        workspace_install.workspace_command(str(helper), tmp_path, tmp_path, ["true"])
