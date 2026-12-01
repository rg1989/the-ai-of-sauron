"""The art and the music as one archive (tools/assets.py): which files go in, the archive itself, and the proof
that a fresh clone can start with it. Every tree is made in tmp_path; nothing reads the real art/."""

import io
import tarfile

from tools.assets import NAME, chosen, main, pack, unpacked_problems

TREE = (
    "art/models/runaway-bestiary/nib.rigged.glb",
    "art/kit/models/town/wall.gltf",
    "art/kit/models/town/wall.bin",
    "art/vendor/polypizza-quaternius-animals/rat.glb",
    "music/village/grim/track.mp3",
    # left out: the packs as they came, raw files, a campaign that is not on main, old takes, Finder's files
    "art/vendor/kenney-nature-kit/pack.zip",
    "art/kit/raw/made/mace.glb",
    "art/models/hive-karrow/kray.rigged.glb",
    "art/faces/hive-karrow/kray.jpg",
    "art/portraits/runaway-bestiary/nina.old1.jpg",
    "art/models/.DS_Store",
    # not art and not music: never packed
    "data/settings.json",
    "saves/current.json",
)
PACKED = sorted(TREE[:5])


def tree(root):
    for name in TREE:
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(name.encode())
    return root


def names_in(archive) -> list[str]:
    with tarfile.open(archive) as tar:
        return sorted(tar.getnames())


def test_the_art_and_the_music_are_chosen_without_the_packs_the_raw_files_and_the_old_takes(tmp_path):
    assert chosen(tree(tmp_path)) == PACKED


def test_pack_writes_those_files_and_no_other(tmp_path):
    out = tmp_path / "out" / NAME
    assert pack(tree(tmp_path / "root"), out) == len(PACKED)
    assert names_in(out) == PACKED


def test_the_proof_runs_the_check_on_the_unpacked_archive(tmp_path):
    out = tmp_path / NAME
    pack(tree(tmp_path / "root"), out)
    seen = []

    def check(folder):
        seen.extend(sorted(str(file.relative_to(folder)) for file in folder.rglob("*") if file.is_file()))
        return ["act: figure x: file art/x.glb is missing"]

    assert unpacked_problems(out, check) == ["act: figure x: file art/x.glb is missing"]
    assert seen == PACKED


def test_main_keeps_a_sound_archive_and_says_where_it_is(tmp_path):
    said = io.StringIO()
    out = tmp_path / NAME
    code = main(["pack", "--root", str(tree(tmp_path / "root")), "--out", str(out)], said, check=lambda folder: [])
    assert code == 0
    assert out.is_file()
    assert f"{len(PACKED)} files" in said.getvalue()
    assert str(out) in said.getvalue()


def test_main_removes_an_archive_that_a_fresh_clone_cannot_start_with(tmp_path):
    said = io.StringIO()
    out = tmp_path / NAME
    missing = ["the-invitation: figure lord: file art/models/karnholt-vale/lord.glb is missing"]
    code = main(["pack", "--root", str(tree(tmp_path / "root")), "--out", str(out)], said, check=lambda folder: missing)
    assert code == 1
    assert not out.exists()
    assert missing[0] in said.getvalue()


def test_main_refuses_a_root_with_no_art(tmp_path):
    said = io.StringIO()
    code = main(["pack", "--root", str(tmp_path), "--out", str(tmp_path / NAME)], said, check=lambda folder: [])
    assert code == 1
    assert "art" in said.getvalue()
