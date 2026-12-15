import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from prepare_vodka_shaders import prepare

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UPSTREAM = "926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf"
UPSTREAM_TREE = "c7d1d185c47afc94601d5f23bf6a6912ceb64547"
FIRST_SOURCE_TREE = "3c6343dbd3201cce9c3aa887fb53ac9f55be388b"
CORE_SOURCE_TREE = "861589d6715d2fd7afb4ef7092015aafe98a5cee"
PEER_SOURCE_TREE = "61047aef1eb4e3206f2894edab2e2f0ea10e7c72"
COMPAT_SOURCE_TREE = "bfd78899020e3b4b88e103a49b2f33d49bdcf271"
TERRAIN_SOURCE_TREE = "5b8797af2395ada500cfc6059fd26183bd66673d"
# The RX 5500 XT (RDNA1) changes on top of the vodka-dev candidate (docs/rx5500xt.md).
SOURCE_TREE = "0aac688fa6073467c8d48c8a3226fe0d7942f759"
RX5500XT_PATCH_SHA256 = "276ccd2c39bb404319c03e6491a71c0dc708fc23579263d8785cb7cace37d92f"
TERRAIN_PATCH_SHA256 = "23d44f4901f8f891a6171c04194df247196034b0479d521938a01d657e5c62bf"
COMPAT_PATCH_SHA256 = "a712673d6b15045a7c96417391bdb07d4d7bee4cc1fce5764763bd91c17125d4"
PEER_PATCH_SHA256 = "269ce6c82ee6eaa03549b8344dca7201a6ddb7eba290fa9168558f7bd9383e6f"
CORE_PATCH_SHA256 = "cc98807d3c7a38164e84c4ef040c8929c7cb1950a04bfc50290563aaa1888fb6"
CORE_PARTS = 3
PATCH_SHA256 = "67d3746d9ce0372aa3eecf626aa0c086805cf04cc7e55194c4528d0c7e407c09"
PARTS = 12

def git(repo, *args, capture=False):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "-C", str(repo), *map(str, args)], check=True, stdout=subprocess.PIPE if capture else None, text=True, encoding="utf-8").stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vodka", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    repo, out, ledger = map(Path.resolve, (args.vodka, args.out, args.ledger))
    if out.exists():
        raise SystemExit(f"destination already exists: {out}")
    if git(repo, "rev-parse", f"{UPSTREAM}^{{tree}}", capture=True).strip() != UPSTREAM_TREE:
        raise SystemExit("pinned upstream 0.7.5 tree mismatch")
    packed = b"".join((HERE / "vodka075_candidate" / f"legacy.patch.gz.{i:02d}").read_bytes() for i in range(PARTS))
    if hashlib.sha256(packed).hexdigest() != PATCH_SHA256:
        raise SystemExit("candidate integration patch digest mismatch")
    core_packed = b"".join((HERE / "vodka075_candidate" / f"core.patch.gz.{i:02d}").read_bytes() for i in range(CORE_PARTS))
    if hashlib.sha256(core_packed).hexdigest() != CORE_PATCH_SHA256:
        raise SystemExit("core integration patch digest mismatch")
    peer_patch = HERE / "vodka075_candidate" / "peer-diagnostics.patch"
    if hashlib.sha256(peer_patch.read_bytes()).hexdigest() != PEER_PATCH_SHA256:
        raise SystemExit("peer diagnostic patch digest mismatch")
    compat_patch = HERE / "vodka075_candidate" / "compat-followup.patch"
    if hashlib.sha256(compat_patch.read_bytes()).hexdigest() != COMPAT_PATCH_SHA256:
        raise SystemExit("compatibility patch digest mismatch")
    terrain_patch = HERE / "vodka075_candidate" / "terrain-followup.patch"
    if hashlib.sha256(terrain_patch.read_bytes()).hexdigest() != TERRAIN_PATCH_SHA256:
        raise SystemExit("terrain patch digest mismatch")
    rx5500xt_patch = HERE / "vodka075_candidate" / "rx5500xt-rdna1.patch"
    if hashlib.sha256(rx5500xt_patch.read_bytes()).hexdigest() != RX5500XT_PATCH_SHA256:
        raise SystemExit("RX 5500 XT patch digest mismatch")
    with tempfile.TemporaryDirectory(prefix="vodka075-") as directory:
        stage = Path(directory) / "source"
        patch = Path(directory) / "legacy.patch"
        patch.write_bytes(gzip.decompress(packed))
        git(repo, "worktree", "add", "--detach", stage, UPSTREAM)
        try:
            git(stage, "apply", "--check", patch)
            git(stage, "apply", patch)
            variants = stage / "shaders" / "nomesh-variants"
            if variants.exists():
                shutil.rmtree(variants)
            prepare(stage, ROOT / "larp" / "shaders" / "replace")
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != FIRST_SOURCE_TREE:
                raise RuntimeError(f"first-pass tree differs: {tree}, expected {FIRST_SOURCE_TREE}")
            core_patch = Path(directory) / "core.patch"
            core_patch.write_bytes(gzip.decompress(core_packed))
            git(stage, "apply", "--check", core_patch)
            git(stage, "apply", core_patch)
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != CORE_SOURCE_TREE:
                raise RuntimeError(f"core source tree differs: {tree}, expected {CORE_SOURCE_TREE}")
            git(stage, "apply", "--check", peer_patch)
            git(stage, "apply", peer_patch)
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != PEER_SOURCE_TREE:
                raise RuntimeError(f"peer source tree differs: {tree}, expected {PEER_SOURCE_TREE}")
            git(stage, "apply", "--check", compat_patch)
            git(stage, "apply", compat_patch)
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != COMPAT_SOURCE_TREE:
                raise RuntimeError(f"compatibility source tree differs: {tree}, expected {COMPAT_SOURCE_TREE}")
            git(stage, "apply", "--check", terrain_patch)
            git(stage, "apply", terrain_patch)
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != TERRAIN_SOURCE_TREE:
                raise RuntimeError(f"terrain source tree differs: {tree}, expected {TERRAIN_SOURCE_TREE}")
            git(stage, "apply", "--check", rx5500xt_patch)
            git(stage, "apply", rx5500xt_patch)
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != SOURCE_TREE:
                raise RuntimeError(f"release candidate tree differs: {tree}, expected {SOURCE_TREE}")
            names = [n for n in git(stage, "ls-files", "-z", capture=True).split("\0") if n]
            files = {n: hashlib.sha256((stage / n).read_bytes()).hexdigest() for n in names}
            shutil.copytree(stage, out, ignore=shutil.ignore_patterns(".git"))
            ledger.parent.mkdir(parents=True, exist_ok=True)
            ledger.write_text(json.dumps(dict(vodka_commit=UPSTREAM, vodka_release_commit=UPSTREAM, upstream_tree=UPSTREAM_TREE, legacy_base_commit="a6bac01298f471f584032acf21d64d14b9f74701", integration_patch_sha256=PATCH_SHA256, first_source_tree=FIRST_SOURCE_TREE, core_patch_sha256=CORE_PATCH_SHA256, core_source_tree=CORE_SOURCE_TREE, peer_patch_sha256=PEER_PATCH_SHA256, peer_source_tree=PEER_SOURCE_TREE, compat_patch_sha256=COMPAT_PATCH_SHA256, compat_source_tree=COMPAT_SOURCE_TREE, terrain_patch_sha256=TERRAIN_PATCH_SHA256, terrain_source_tree=TERRAIN_SOURCE_TREE, rx5500xt_patch_sha256=RX5500XT_PATCH_SHA256, source_tree=tree, source_files_sha256=files, release_version="0.8.8", candidate=True, production_ready=False), indent=2) + "\n", encoding="utf-8")
            print(f"Vodka 0.7.5 Legacy sync candidate: {tree} ({len(names)} tracked source files)")
        finally:
            git(repo, "worktree", "remove", "--force", stage)

if __name__ == "__main__":
    main()
