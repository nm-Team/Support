"""Publish the source revision and canonical URLs used by the support indexer."""

from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path

from nmteam_support.scanner import DocumentCatalog

logger = logging.getLogger("mkdocs.plugins.nmteam_support.knowledge")
MANIFEST_PATH = ".well-known/support-knowledge.json"


class KnowledgeManifestError(RuntimeError):
    """The build revision could not be read reliably."""


def read_commit(root: Path) -> str | None:
    """Read the exact checkout revision; local non-Git previews have no manifest."""
    if shutil.which("git") is None or not any(
        (parent / ".git").exists() for parent in (root, *root.parents)
    ):
        logger.info("Knowledge manifest omitted: Git checkout is unavailable.")
        return None
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise KnowledgeManifestError("Cannot read the knowledge manifest Git revision.") from error
    if result.returncode == 1:
        logger.info("Knowledge manifest omitted: the repository has no commits.")
        return None
    commit = result.stdout.strip()
    if result.returncode != 0 or re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise KnowledgeManifestError("Git returned an invalid knowledge manifest revision.")
    return commit


def write_knowledge_manifest(
    catalog: DocumentCatalog,
    urls: dict[str, str],
    root: Path,
    site_dir: Path,
) -> None:
    """Describe real public sources only, without indexing generated directory pages."""
    target = site_dir / MANIFEST_PATH
    commit = read_commit(root)
    if commit is None or not urls:
        # MkDocs preserves hidden directories, so an earlier manifest may remain.
        target.unlink(missing_ok=True)
        return
    documents = [
        {
            "path": path,
            "url": urls[path],
            "sha256": sha256(source.text.encode("utf-8")).hexdigest(),
        }
        for path, source in sorted(catalog.pages.items())
        if path in urls
    ]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"schemaVersion": 1, "commit": commit, "documents": documents},
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
