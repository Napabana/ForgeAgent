from click.testing import CliRunner

from entry.cli import cli


def test_roundtrip_config_edit(tmp_path):
    path = tmp_path / "user.yaml"
    path.write_text("# model preferences\nagent:\n  skills_enabled: false # local\n", encoding="utf-8")
    runner = CliRunner()
    prefix = ["--config", str(path), "config"]
    assert runner.invoke(cli, [*prefix, "set", "agent.skills_enabled", "true"]).exit_code == 0
    assert runner.invoke(cli, [*prefix, "get", "agent.skills_enabled"]).output.strip() == "true"
    valid = path.read_bytes()
    assert b"# local" in valid and b"# model preferences" in valid
    for key, value in [("context.compaction_threshold", "0.1"), ("agent.skills_enabled", "1"),
                       ("llm.api_key", "secret")]:
        assert runner.invoke(cli, [*prefix, "set", key, value]).exit_code != 0
        assert path.read_bytes() == valid
