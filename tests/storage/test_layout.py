import dataclasses

import pytest

from llm_memory.storage import Layout, StorageError


def test_layout_paths_are_memory_db_and_heads_inside_home(tmp_path):
    layout = Layout(tmp_path / "dados")

    assert layout.db_path == tmp_path / "dados" / "memory.db"
    assert layout.heads_dir == tmp_path / "dados" / "heads"


def test_layout_is_immutable(tmp_path):
    layout = Layout(tmp_path)

    with pytest.raises(dataclasses.FrozenInstanceError):
        layout.home = tmp_path / "outra"


def test_building_a_layout_creates_nothing(tmp_path):
    home = tmp_path / "dados"

    layout = Layout(home)
    _ = (layout.db_path, layout.heads_dir)

    assert not home.exists()


def test_create_makes_home_and_heads_on_demand_including_missing_parents(tmp_path):
    home = tmp_path / "a" / "b" / "dados"

    Layout(home).create()

    assert home.is_dir()
    assert (home / "heads").is_dir()
    assert not (home / "memory.db").exists()


def test_create_twice_keeps_existing_content(tmp_path):
    layout = Layout(tmp_path / "dados")
    layout.create()
    kept = layout.heads_dir / "x.md"
    kept.write_bytes(b"conteudo")

    layout.create()

    assert kept.read_bytes() == b"conteudo"


def test_create_with_existing_home_adds_only_heads(tmp_path):
    home = tmp_path / "dados"
    home.mkdir()

    Layout(home).create()

    assert sorted(p.name for p in home.iterdir()) == ["heads"]


def test_create_fails_with_storage_error_when_home_is_a_file(tmp_path):
    home = tmp_path / "dados"
    home.write_bytes(b"x")

    with pytest.raises(StorageError, match="cannot create the data folders") as error:
        Layout(home).create()

    assert str(home) in str(error.value)


def test_create_fails_with_storage_error_when_heads_is_a_file(tmp_path):
    home = tmp_path / "dados"
    home.mkdir()
    (home / "heads").write_bytes(b"x")

    with pytest.raises(StorageError, match="cannot create the data folders"):
        Layout(home).create()
