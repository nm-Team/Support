"""Rendering regression for the nmBot about page."""

from pathlib import Path

import markdown

from nmteam_support.contributing import render_doc_body
from nmteam_support.frontmatter import split_frontmatter


def test_nmbot_about_renders_branding_and_contribution_note_separately():
    repo_root = Path(__file__).resolve().parents[1]
    path = "nmbot-telegram/about.md"
    source = (repo_root / "docs" / path).read_text(encoding="utf-8")
    _, body = split_frontmatter(source)

    rendered = markdown.markdown(
        render_doc_body(body, path),
        extensions=["admonition", "md_in_html", "toc", "nmteam_support.heading_anchors"],
    )

    assert "<h2>nmBot</h2>" in rendered
    assert 'class="legacy-heading-anchor" id="nmbot"' in rendered
    assert rendered.index('<h2 id="关于-nmbot-帮助文档">') < rendered.index(
        '<div class="admonition tip">'
    )
