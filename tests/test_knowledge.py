"""Knowledge publication must bind public source bytes to an actual Git revision."""

import json
import subprocess
from hashlib import sha256

from nmteam_support.cli import build_site
from nmteam_support.knowledge import MANIFEST_PATH, write_knowledge_manifest
from nmteam_support.scanner import refresh_catalog


def _commit(root):
    for arguments in (
        ["init", "--quiet"],
        ["add", "."],
        [
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.test",
            "commit",
            "--quiet",
            "-m",
            "test sources",
        ],
    ):
        subprocess.run(["git", "-C", str(root), *arguments], check=True, capture_output=True)
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


def test_manifest_uses_committed_sources_and_actual_mkdocs_urls(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    source = "---\ntitle: Panel\n---\n\n# Panel\n\nUse /panel.\n"
    (docs / "panel.md").write_text(source, encoding="utf-8")
    (docs / "superpowers").mkdir()
    (docs / "superpowers" / "private.md").write_text("# Internal\n", encoding="utf-8")
    config = tmp_path / "mkdocs.yml"
    config.write_text(
        "site_name: Test\nsite_url: https://docs.example.test/help/\n"
        "docs_dir: docs\nsite_dir: site\nuse_directory_urls: false\n"
        "plugins:\n  - nmteam-support\nmarkdown_extensions:\n  - admonition\n",
        encoding="utf-8",
    )
    commit = _commit(tmp_path)

    build_site(config)

    manifest = json.loads((tmp_path / "site" / MANIFEST_PATH).read_text(encoding="utf-8"))
    assert manifest == {
        "schemaVersion": 1,
        "commit": commit,
        "documents": [
            {
                "path": "panel.md",
                "url": "https://docs.example.test/help/panel.html",
                "sha256": sha256(source.encode()).hexdigest(),
            }
        ],
    }
    assert (tmp_path / "site" / "panel.html").is_file()
    assert b"\r" not in (tmp_path / "site" / MANIFEST_PATH).read_bytes()


def test_manifest_omits_unpublished_and_generated_pages(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "public.md").write_text("# Public\n", encoding="utf-8")
    (docs / "unpublished.md").write_text("# Unpublished\n", encoding="utf-8")
    _commit(tmp_path)
    write_knowledge_manifest(
        refresh_catalog(docs),
        {"public.md": "https://docs.example.test/public/"},
        tmp_path,
        tmp_path / "site",
    )
    result = json.loads((tmp_path / "site" / MANIFEST_PATH).read_text(encoding="utf-8"))
    assert [document["path"] for document in result["documents"]] == ["public.md"]


def test_non_git_preview_does_not_invent_a_source_revision(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "public.md").write_text("# Public\n", encoding="utf-8")
    previous = tmp_path / "site" / MANIFEST_PATH
    previous.parent.mkdir(parents=True)
    previous.write_text('{"commit":"stale"}', encoding="utf-8")
    write_knowledge_manifest(
        refresh_catalog(docs),
        {"public.md": "https://docs.example.test/public/"},
        tmp_path,
        tmp_path / "site",
    )
    assert not (tmp_path / "site" / MANIFEST_PATH).exists()
