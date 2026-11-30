from pathlib import Path

import pytest

from lab.native.settings import lane_dir, lane_root


@pytest.fixture
def isolated_checkout(tmp_path):
    checkout = tmp_path / "native-checkout"
    checkout.mkdir()
    (checkout / ".git").mkdir()
    return checkout


def test_lane_workspace_is_outside_canonical_customization_discovery(isolated_checkout):
    root = isolated_checkout
    (root / "AGENTS.md").write_text("Canonical bootstrap rules", encoding="utf-8")
    (root / ".agents/skills/canonical-only").mkdir(parents=True)
    (root / ".agents/skills/canonical-only/SKILL.md").write_text("Canonical skill", encoding="utf-8")
    workspace = lane_dir(root, "analysis-carbon")
    assert workspace == root.parent / "native-checkout_lanes/analysis-carbon"
    assert not workspace.is_relative_to(root)
    assert all(not (parent / ".git").exists() for parent in workspace.parents)
    assert not workspace.exists()


@pytest.mark.parametrize("kind", ["directory", "file"])
def test_git_ancestor_of_external_workspace_is_rejected(isolated_checkout, kind):
    marker = isolated_checkout.parent / ".git"
    if kind == "directory":
        marker.mkdir()
    else:
        marker.write_text("gitdir: /another/repository", encoding="utf-8")
    with pytest.raises(ValueError, match="outside every Git repository"):
        lane_root(isolated_checkout)


@pytest.mark.parametrize("placement", ["root", "lane"])
def test_existing_repository_in_external_workspace_is_rejected(isolated_checkout, placement):
    destination = lane_root(isolated_checkout)
    if placement == "lane":
        destination /= "audit-neon"
    (destination / ".git").mkdir(parents=True)
    with pytest.raises(ValueError, match="outside every Git repository"):
        lane_dir(isolated_checkout, "audit-neon")


@pytest.mark.parametrize("placement", ["checkout", "root", "lane"])
def test_symlinked_workspace_component_is_rejected(isolated_checkout, placement):
    root = isolated_checkout
    target = root.parent / "unrelated"
    target.mkdir()
    if placement == "checkout":
        source = root.parent / "linked-checkout"
        source.symlink_to(root, target_is_directory=True)
        root = source
    else:
        destination = lane_root(root)
        if placement == "lane":
            destination.mkdir()
            destination /= "analysis-neon"
        destination.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="symlinks or junctions"):
        lane_dir(root, "analysis-neon")


def test_windows_junction_detection_blocks_workspace(isolated_checkout, monkeypatch):
    destination = lane_root(isolated_checkout)
    destination.mkdir()
    original = Path.is_junction
    monkeypatch.setattr(Path, "is_junction", lambda path: path == destination or original(path))
    with pytest.raises(ValueError, match="symlinks or junctions"):
        lane_dir(isolated_checkout, "developer-neon")


def test_parent_traversal_is_rejected_before_resolving(isolated_checkout):
    root = isolated_checkout
    with pytest.raises(ValueError, match="parent traversal"):
        lane_root(root / ".." / root.name)


def test_unknown_lane_cannot_escape_workspace(isolated_checkout):
    with pytest.raises(ValueError, match="Unknown native lane"):
        lane_dir(isolated_checkout, "../canonical")


def test_external_workspace_must_be_a_directory(isolated_checkout):
    destination = lane_root(isolated_checkout)
    destination.write_text("unrelated file", encoding="utf-8")
    with pytest.raises(ValueError, match="only directories"):
        lane_dir(isolated_checkout, "analysis-carbon")
