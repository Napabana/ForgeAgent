from context.project_guidance import guidance_files, read_guidance


def test_project_guidance_follows_one_branch_and_refreshes(tmp_path):
    (tmp_path / ".git").mkdir()
    sub = tmp_path / "src"
    sub.mkdir()
    other = tmp_path / "test"
    other.mkdir()
    for folder in (tmp_path, sub, other):
        (folder / "AGENTS.md").write_text(folder.name)
    files = guidance_files(sub)
    assert files == [tmp_path / "AGENTS.md", sub / "AGENTS.md"]
    (sub / "AGENTS.md").write_text("new child")
    assert read_guidance(files).endswith("new child")
