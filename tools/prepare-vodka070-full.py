import argparse
import gzip
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from prepare_vodka_shaders import prepare

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TARGET = "ad61e45734ef790fe2de3f16e425eb566e48fc2d"
UPSTREAM_HEAD = "18918459d5c196a6a7704b281de2ac7b06334567"
LATEST = "0585b4086b34ce767e0e2e16274ddab240ceba9a"
FULL_PATCH_SHA256 = "d7c21fe68df8b4e487931d09bf4ed2c430b784bf4061300227679a4f627b9ad1"
FULL_SOURCE_TREE = "1e703d4619ac962e802d45c8a23d4eac4b4548f3"
FOLLOWUP_SOURCE_TREE = "97a903488bf71076bc684dd5f6edd236c8bafddd"
INDIRECT_GUARD_SOURCE_TREE = "e90e6c0e674f03f0e867db4d4140ee9f363d9775"
RELEASE086_SOURCE_TREE = "f27193039c938b96829419fcbc432210a240f063"
# The RX 5500 XT (RDNA1) changes on top of 0.8.6 (`rx5500xt-rdna1.patch`).
RX5500XT_SOURCE_TREE = "744870f726f82d98cc2d900c2d74b495977b4cbe"
SCAFFOLD = "8c65543e1b02bdb7c3c84e28a6f285f5685c7121"
BASE_TREE = "71c8984e9eb91b4a2623b7efcdac05ad23925c31"
RULES = HERE / "vodka070_merge"

def git(at, *args, check=True, capture=False):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "-C", str(at), *map(str,args)], check=check, stdout=subprocess.PIPE if capture else None, text=True, encoding="utf-8")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vodka", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    vodka, out, ledger = (p.resolve() for p in (args.vodka,args.out,args.ledger))
    if out.exists():
        raise SystemExit(f"destination already exists: {out}")
    if git(vodka, "rev-parse", "HEAD", capture=True).stdout.strip() != SCAFFOLD:
        raise SystemExit("check out the pinned replay scaffold before running")
    if git(vodka, "merge-base", SCAFFOLD, TARGET, capture=True).stdout.strip() != SCAFFOLD:
        raise SystemExit("fetch full 0.7.0 history; shallow or incorrect history")
    if git(vodka, "merge-base", TARGET, UPSTREAM_HEAD, capture=True).stdout.strip() != TARGET:
        raise SystemExit("fetch pinned post-release Vodka history")
    if git(vodka, "merge-base", UPSTREAM_HEAD, LATEST, capture=True).stdout.strip() != UPSTREAM_HEAD:
        raise SystemExit("fetch pinned Vodka 0.7.1 history")
    delta = set(git(vodka, "diff", "--name-only", TARGET, UPSTREAM_HEAD, capture=True).stdout.splitlines())
    if delta != {"crates/larp-gpu/src/ownedslab.rs", "crates/larp-gpu/src/pipeline/make.rs",
                 "crates/larp-shader/src/emit/bitcode/opt.rs", "crates/larp-shader/src/emit/by_hash.rs"}:
        raise RuntimeError(f"unexpected upstream delta: {sorted(delta)}")
    with tempfile.TemporaryDirectory(prefix="vodka070-", ignore_cleanup_errors=True) as temporary:
        work = Path(temporary)
        replay = work / "replay"
        base_ledger = work / "baseline.json"
        subprocess.run([sys.executable, str(HERE / "prepare-vodka-port.py"), "--vodka", str(vodka), "--out", str(replay), "--ledger", str(base_ledger), "--full-migration-base"], check=True)
        merge = work / "merge070"
        git(work, "clone", "--no-checkout", "--no-hardlinks", "--quiet", str(vodka), str(merge))
        git(merge, "checkout", "--detach", SCAFFOLD)
        shutil.copytree(replay, merge, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
        git(merge, "add", "-A")
        tree = git(merge, "write-tree", capture=True).stdout.strip()
        if tree != BASE_TREE:
            raise RuntimeError(f"replay base differs: {tree}, expected {BASE_TREE}")
        git(merge, "-c", "user.name=NoMesh migration", "-c", "user.email=dev@localhost", "commit", "-qm", "Materialized 0.8.4 with first backports")
        result = git(merge, "-c", "user.name=NoMesh migration", "-c", "user.email=dev@localhost", "merge", "--no-commit", "--no-ff", TARGET, check=False)
        if result.returncode != 1:
            raise RuntimeError(f"unexpected merge result {result.returncode}")
        conflicts = git(merge, "diff", "--name-only", "--diff-filter=U", capture=True).stdout.splitlines()
        if len(conflicts) != 71:
            raise RuntimeError(f"expected 71 merge conflicts, got {len(conflicts)}")
        git(merge, "checkout", "--conflict=diff3", "--", *conflicts)
        before = Path.cwd()
        os.environ["VODKA_UPSTREAM"] = str(vodka)
        sys.path.insert(0, str(RULES))
        try:
            os.chdir(work)
            for name in ["resolve-shader.py", "resolve-easy.py", "resolve-host.py", "resolve-rest.py"]:
                runpy.run_path(str(RULES / name))
        finally:
            os.chdir(before)
            sys.path.remove(str(RULES))
        git(merge, "apply", "--check", str(RULES / "integration.patch"))
        git(merge, "apply", str(RULES / "integration.patch"))
        git(merge, "apply", "--check", str(RULES / "native-ci-fixes.patch"))
        git(merge, "apply", str(RULES / "native-ci-fixes.patch"))
        git(merge, "apply", "--check", str(RULES / "runtime-followup.patch"))
        git(merge, "apply", str(RULES / "runtime-followup.patch"))
        git(merge, "apply", "--check", str(RULES / "audit-correctness.patch"))
        git(merge, "apply", str(RULES / "audit-correctness.patch"))
        git(merge, "apply", "--check", str(RULES / "lighting-mesh.patch"))
        git(merge, "apply", str(RULES / "lighting-mesh.patch"))
        subprocess.run([sys.executable, str(RULES / "gcn_compat.py"), str(merge)], check=True)
        subprocess.run([sys.executable, str(RULES / "peer_integration.py"), str(merge)], check=True)
        subprocess.run([sys.executable, str(RULES / "peer_wave_policy.py"), str(merge)], check=True)
        subprocess.run([sys.executable, str(RULES / "peer_native_policy.py"), str(merge)], check=True)
        subprocess.run([sys.executable, str(RULES / "peer_upload_pool.py"), str(merge)], check=True)
        git(merge, "apply", "--check", str(RULES / "upstream-head.patch"))
        git(merge, "apply", str(RULES / "upstream-head.patch"))
        subprocess.run([sys.executable, str(RULES / "review_followup.py"), str(merge)], check=True)
        git(merge, "apply", "--check", str(RULES / "upstream071-safety.patch"))
        git(merge, "apply", str(RULES / "upstream071-safety.patch"))
        for patch in ["upstream071-controls.patch", "upstream071-launcher-backend.patch", "upstream071-launcher-frontend.patch", "upstream071-particles.patch", "upstream071-worker-unwind.patch", "upstream071-textures.patch", "upstream071-pager.patch", "upstream071-amd-descriptors.patch", "upstream071-frame-history.patch", "upstream071-hle-lifetimes.patch", "upstream071-amd-branches.patch"]:
            git(merge, "apply", "--check", str(RULES / patch))
            git(merge, "apply", str(RULES / patch))
        packed = b"".join((RULES / f"upstream071-full.patch.gz.{i:02d}").read_bytes() for i in range(4))
        if hashlib.sha256(packed).hexdigest() != FULL_PATCH_SHA256:
            raise RuntimeError("full 0.7.1 merge patch checksum mismatch")
        full_patch = work / "full071.patch"
        full_patch.write_bytes(gzip.decompress(packed))
        git(merge, "apply", "--check", str(full_patch))
        git(merge, "apply", str(full_patch))
        for name in conflicts:
            path = merge / name
            if path.is_file() and b"\n<<<<<<< " in path.read_bytes():
                raise RuntimeError(f"unresolved conflict in {name}")
        shutil.rmtree(merge / "shaders" / "nomesh-variants")
        retired = set(re.findall(r'"([0-9a-f]{16}\.(?:mesh|pixel|vertex|compute))"', (merge / "crates/larp-gpu/src/retired_shaders.rs").read_text(encoding="utf-8")))
        if not retired:
            raise RuntimeError("missing upstream retired shader list")
        removed = []
        for path in (merge / "shaders" / "replace").iterdir():
            if path.is_file() and path.stem in retired and path.suffix in (".hlsl", ".dxil", ".views", ".interface"):
                removed.append(path.name)
                path.unlink()
        print(f"Removed {len(removed)} retired replacement files; runtime retirement list retained")
        prepare(merge, REPO / "larp" / "shaders" / "replace")
        git(merge, "add", "-A")
        source_tree = git(merge, "write-tree", capture=True).stdout.strip()
        if source_tree != FULL_SOURCE_TREE:
            raise RuntimeError(f"full 0.7.1 replay differs: {source_tree}, expected {FULL_SOURCE_TREE}")
        git(merge, "apply", "--check", str(RULES / "issue-followup.patch"))
        git(merge, "apply", str(RULES / "issue-followup.patch"))
        git(merge, "add", "-A")
        source_tree = git(merge, "write-tree", capture=True).stdout.strip()
        if source_tree != FOLLOWUP_SOURCE_TREE:
            raise RuntimeError(f"issue follow-up replay differs: {source_tree}, expected {FOLLOWUP_SOURCE_TREE}")
        git(merge, "apply", "--check", str(RULES / "upstream1531-indirect-light-guard.patch"))
        git(merge, "apply", str(RULES / "upstream1531-indirect-light-guard.patch"))
        git(merge, "add", "-A")
        source_tree = git(merge, "write-tree", capture=True).stdout.strip()
        if source_tree != INDIRECT_GUARD_SOURCE_TREE:
            raise RuntimeError(f"indirect guard replay differs: {source_tree}, expected {INDIRECT_GUARD_SOURCE_TREE}")
        git(merge, "apply", "--check", str(RULES / "release086-version.patch"))
        git(merge, "apply", str(RULES / "release086-version.patch"))
        git(merge, "add", "-A")
        source_tree = git(merge, "write-tree", capture=True).stdout.strip()
        if source_tree != RELEASE086_SOURCE_TREE:
            raise RuntimeError(f"0.8.6 replay differs: {source_tree}, expected {RELEASE086_SOURCE_TREE}")
        git(merge, "apply", "--check", str(RULES / "rx5500xt-rdna1.patch"))
        git(merge, "apply", str(RULES / "rx5500xt-rdna1.patch"))
        git(merge, "add", "-A")
        source_tree = git(merge, "write-tree", capture=True).stdout.strip()
        if source_tree != RX5500XT_SOURCE_TREE:
            raise RuntimeError(f"RX 5500 XT replay differs: {source_tree}, expected {RX5500XT_SOURCE_TREE}")
        source_files = {
            name: hashlib.sha256((merge / name).read_bytes()).hexdigest()
            for name in git(merge, "ls-files", "-z", capture=True).stdout.split("\0")
            if name
        }
        shutil.copytree(merge, out, ignore=shutil.ignore_patterns(".git"))
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(json.dumps(dict(vodka_commit=LATEST, vodka_release_commit=LATEST, previous_backport_base=UPSTREAM_HEAD, replay_scaffold_commit=SCAFFOLD, source_tree=source_tree, baseline_source_tree=FULL_SOURCE_TREE, indirect_guard_base_tree=FOLLOWUP_SOURCE_TREE, release_version="0.8.6", release086_source_tree=RELEASE086_SOURCE_TREE, source_files_sha256=source_files, resolved_conflict_files=len(conflicts), upstream071_merge_conflicts=45, source_integration_complete=True, production_ready=False), indent=2)+"\n", encoding="utf-8")
        print(f"Vodka 0.7.1 full NoMesh development tree: {source_tree}")

if __name__ == "__main__":
    main()
