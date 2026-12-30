"""Development metadata and release boundaries for the local package."""

import json
import tomllib
from pathlib import Path

import yaml

from for_your_eyes_only import __version__, mission

ROOT = Path(__file__).resolve().parents[1]


def test_development_version() -> None:
    package = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    version = package["version"]
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    own = [p for p in lock["package"] if p["name"] == package["name"].replace("_", "-")]
    assert len(own) == 1 and own[0]["version"] == version
    assert version == __version__ == mission._PACKAGE_VERSION
    for name in ("codemeta.json", ".zenodo.json"):
        assert (
            json.loads((ROOT / name).read_text(encoding="utf-8"))["version"] == version
        )
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert citation["version"] == version
    config = yaml.safe_load(
        (ROOT / "docs/manuscript/config.yaml").read_text(encoding="utf-8")
    )
    assert (
        config["paper"]["version"]
        == config["publication"]["intended_version"]
        == version
    )
    if (
        f"## [{version}] (planned)"
        in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    ):
        assert config["publication"]["release_status"] == "unreleased"
        assert "date-released" not in citation


def test_generated_edition_matches_tracked_copy(tmp_path: Path) -> None:
    from for_your_eyes_only.manuscript_variables import (
        generate_variables,
        resolve_manuscript_tree,
    )

    output, files = resolve_manuscript_tree(
        generate_variables(require_outputs=True), output_dir=tmp_path
    )
    assert files == sorted(
        p.name for p in (ROOT / "docs/manuscript/resolved").glob("*.md")
    )
    name = "03_results.md"
    generated = (output / name).read_text(encoding="utf-8")
    tracked = (ROOT / "docs/manuscript/resolved" / name).read_text(encoding="utf-8")
    assert generated.replace("](../figures/", "](../../../output/figures/") == tracked
    assert generated.count("](../figures/") == 4
    setup = ROOT / "docs/manuscript/resolved/05_experimental_setup.md"
    assert __version__ in setup.read_text(encoding="utf-8").split()
