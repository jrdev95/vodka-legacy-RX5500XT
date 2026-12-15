# Vodka 0.7.5 synchronization candidate (Legacy 0.8.8)

The development branch is based on Legacy candidate `a6bac01` and stock Vodka `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf` (0.7.5, 21 commits since 0.7.2). It does not advance the public release branch. The core integration tree is `861589d6715d2fd7afb4ef7092015aafe98a5cee` (1367 files). The community follow-up tree is `61047aef1eb4e3206f2894edab2e2f0ea10e7c72` (1368 files). The compatibility follow-up tree is `bfd78899020e3b4b88e103a49b2f33d49bdcf271` (1368 files).

## Synchronized

- 0.7.3/0.7.4/0.7.5 upstream launcher features, including Japanese, Auto subrender workers (retains the Legacy explicit async-compute preference), Rain Fix controls, Reflex 2 Frame Warp runtime installation, DLSS 5 runtime choices and localized status.
- Stock NVIDIA sun-tile unpromoted compute guard, runtime shader replacement binding/digest validation adapted to the three still-promoted Legacy shaders, and the Issue #128 ambient binding and unpromoted GI replacement fix.
- Fast BCPack 0.2.0 with the upstream exact decoder-parity guards, XMA/audio updates, DirectStorage scheduling, detile scratch pools, opt-in detile wave batching, mip background maintenance, sharded heap pools and descriptor change tracking, RAM telemetry, core-aware subrender scheduling, input, DXGI and settings fixes.
- Existing NoMesh mesh emulation (including replacement retention), Legacy barriers, cross-queue safety, HD/SD and wide/no-ray variants, pager pause-loan policy, graphics PSO compatibility, old launcher NVIDIA heap requests and independent updater restrictions are retained.

## Deliberate exceptions and risks

The follow-up core integration adds the upstream pager's arena publication, warm committed-block pool and off-lock bounded reclaim/retry while retaining Legacy category budgets, streaming-pause loans and refusal rollback. The upstream command-list recording ownership/pinning and thin direct translation now retain Legacy mesh batch ordering, indirect-emulation fallback and HUD-less cleanup. The new submission snapshot/card planner preserves Legacy indexed writes and its cross-queue synchronization. The promoted-stage cache, per-stage epoch checking, typed raw views and target-specific retirement invalidation are integrated; the cache is not used when mesh emulation binds a stage with different title and host root domains. The scoped texture/barrier experiment remains opt-in and is disabled on Legacy barriers; the upstream rain constant-buffer copy barriers run only with enhanced barrier support, while the existing explicit legacy transitions and UAV ordering are retained. Detile batching still respects ordering and remains opt-in.

The upstream auto-repair of stock shader sidecars and stock pack digest remain deliberately excluded, since Legacy has different compiled replacements and deliberately deletes four ambient promotion sidecars. Upstream stock cache snapshot tests are replaced by the Legacy VSH6 contract test plus pinned source and deployment checks. The upstream release claims of zero shader rebuild are not applicable to this fork. New architecture and GPU-dependent behavior require actual Windows/GPU regression testing before release.

## Validation

- Both integration patch SHA-256 digests and source tree replay from stock 0.7.5; all 1367 files checked against ledger.
- Windows-target Rust type checks for the app, GPU, HLE, game and tests with diagnostics/replay passed in an isolated cross-check that stubs native SDK, DXC, Opus, libdeflate and allocator build/link steps. This is not a complete Windows build.
- Linux x86-64 format library: 96 tests passed, 2 ignored by upstream.
- Launcher frontend: 167 tests passed and TypeScript check succeeded.
- First-pass native Windows CI passed shader, runtime type checks and runtime regression tests; the follow-up runs a separate gate including pager, barriers, thin recording, promoted stage cache, card planning and legacy copy tests. Native Windows CI is required for the follow-up shader compilation/runtime tests, launcher backend and package; actual GPU testing is still required. No release or tag is created.

## Reproduce

```powershell
git clone --branch rx5500xt-075 https://github.com/jrdev95/vodka-legacy-RX5500XT.git
cd vodka-legacy-RX5500XT
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate075.json --expected-tree 0aac688fa6073467c8d48c8a3226fe0d7942f759
```

Compare against the validated 0.7.2 Legacy candidate `a6bac01` before switching hardware testing over. In particular, check the Issue #128 day/night and vehicle geometry, shader-cache warm and cold behavior, long driving, pressure and frame-time pacing. The branch contains source integration and a CI gate, not a tested public build.

## Community contribution follow-up

Credit: [@65tiankehan](https://github.com/65tiankehan), [larp-gtx10xx source and documented measurements at 47d541b](https://github.com/65tiankehan/larp-gtx10xx/blob/47d541b639d08ba740ecf2a35d1fb1156bb87a67/docs/fork.md), GPL-3.0-or-later.

- [Warm manifest checkpoint (477d4fe)](https://github.com/65tiankehan/larp-gtx10xx/commit/477d4fe): keep Legacy's existing asynchronous startup and render-phase checkpoint; incorporate explicit disk-cache-disabled and missing-host messages. This avoids adding synchronous I/O.
- [Descriptor reservations (d7c6288)](https://github.com/65tiankehan/larp-gtx10xx/commit/d7c6288): the fixed experimental 1M-slot compact profile already enlarges title capacity from 606,782 to 901,694 slots; preserve separate matching shader packs. It remains opt-in; no arbitrary reservation values or heap-limit override.
- [Descriptor table demand (f40fe1c)](https://github.com/65tiankehan/larp-gtx10xx/commit/f40fe1c): adapt the peer's counters to the shared direct/thin state application point. Set `LARP_DESC_STATS=1` for a diagnostic run; normal frame reports log interval request counts, same-slot repeats without a refill, and distinct title base handles. The set is bounded to 65,536 distinct handles; `truncated=true` means a lower bound, not a precise working-set size. No raw addresses are written and the diagnostic does not change cache identity, heap layout, or bindings. Turn it off for performance benchmarks.
- Software BVH traversal (3e0212b) is not enabled: bypassing all recognized ray sites on the newer architecture can change non-RT replacement/AS behavior. Dual heaps (5a–5e) crashed on the peer’s actual GTX 1060. The paging dry run is not actual paging; these experimental paths are not merged.

The peer follow-up contains no shader source edits and changes neither default rendering nor heap reservations. Rebuilding the executable can change the existing warm-manifest executable identity. Its new Rust tests and the compact generator are included in native CI. Actual GPU validation is still required.


## Compatibility follow-up: community comparisons

No public release was created. The following are independently adapted changes, not cherry-picks. All cited compatibility forks are GPL-3.0-compatible:

| Reference | Finding and decision |
|---|---|
| [vix0e0e/VIctory-LITE](https://github.com/vix0e0e/VIctory-LITE), [issue #4](https://github.com/vix0e0e/VIctory-LITE/issues/4) | Their post-scene OOM investigation uses WDDM non-local pressure and idle window reclamation. Legacy already normalizes placed SRV/UAV and resource description padding and already samples non-local pressure (80/88% with hysteresis), but the latter previously only logged. Connect it to idle upload pools and loose shadow windows; at critical pressure also trim empty host heaps and completed staging arenas. Existing reference/fence/idle checks remain required. Do not lower live texture resolution or shrink the title's descriptor capacity as part of this change. |
| [bymsec/victory-rx580 technical notes](https://github.com/bymsec/victory-rx580/blob/main/rx580/NOTES.md), [RX5700XT-Larp's comparison](https://github.com/ahmedahah4/RX5700XT-Larp/blob/main/docs/oldwolf-v0.3.3-review.md) | On six-thread CPUs overly aggressive scheduling and undersized mesh output slots caused periodic missing geometry and stalls. Legacy already splits oversized emulated mesh dispatches and caps title priority on small CPUs. Its opt-in submit-ahead worker still used HIGHEST unconditionally; use NORMAL with at most eight available logical processors, retaining the former priority on larger pools. Do not adopt half-rate shadows, unverified skip lists or incompatible shader replacement descriptor layouts. |
| [gabztoo/LumeGX-RDNA1](https://github.com/gabztoo/LumeGX-RDNA1), [ahmedahah4/RX5700XT-Larp](https://github.com/ahmedahah4/RX5700XT-Larp) | Measured RDNA1 nonuniform heap index hang. The existing AMD first-lane/no-live-quads defaults and guarded non-RT lighting are retained. No interior stencil-mask port yet: the peer's own tests did not establish the interior bit on character faces. |
| [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton) | Linux/Proton translation context: keep removal detection separate from successful fence completion. Legacy had unchecked fallback Win32 event waits. All host card waits now require WAIT_OBJECT_0; device removal is checked even in report/off modes. No new time limit is imposed in those modes. |

Additional local defects addressed: the legacy buffer read state is restricted to compute-legal bits on compute lists; resolve validates host sample counts/subresource ranges and uses actual mip extents rather than base dimensions before recording (invalid host resolves are logged and omitted). Thin-list and frame-generation fence waits now report their own stall categories. The resolve guard can leave a destination unchanged when the title sends an invalid host resolve; the warning identifies the case for follow-up rather than claiming the image is correct.

**Still open:** the exact cause of the Vega invalid command-list close (#142/#152), GTX 1070M stalls/removal (#137), RDNA1 descriptor overflow/lighting (#154), and night/geometry flicker (#158). Neither the 1M host heap nor its compact experimental layout covers every declared title slot; actual descriptor paging/binding coverage requires hardware validation and matching shader ABI. Do not increase the driver heap limit, disable the AMD pixel-shader workarounds, or change exposure defaults to mask these issues without measurements.

Source replay/ledger verification succeeded locally for all 1368 files; memory lifecycle (8) and compact layout generator (2) tests passed. This environment does not contain Rust/MSVC or a physical GPU. Native Windows CI now includes the new `compat_` tests and the modified upload pool test, but those tests and actual GPU playback of this follow-up are not yet verified.


## Terrain, lighting and XeSS follow-up

Final candidate tree: `5b8797af2395ada500cfc6059fd26183bd66673d` (1368 tracked source files). The artifact, VERSION.txt and source ledger now consistently identify the unpublished 0.8.8 candidate rather than the previous 0.8.7 sync label.

- [Vodka PR #2571](https://github.com/skuza-oss/vodka/pull/2571), [@ripsnortntear](https://github.com/ripsnortntear): apply the existing sun-tile unpromoted guard to the same two single-compute pipelines on every adapter. Binding layout and translation are selected together; all unrelated promotion remains enabled. Neither hash has a deployed replacement in this candidate. Upstream issue #2516 reports that disabling promotion globally helped RDNA4; this narrow guard still needs hardware validation.
- [Vodka PR #2209](https://github.com/skuza-oss/vodka/pull/2209), [@HombaGay420](https://github.com/HombaGay420): match the required shoreline RGBA32F UAV and R11G11B10_FLOAT RTV+UAV flags by containment instead of equality. Keep the existing full-overlap exception and other format/dimension exclusions. This can allocate separate memory for affected partial overlaps.
- [Vodka PR #1910](https://github.com/skuza-oss/vodka/pull/1910), [@whiledos](https://github.com/whiledos): include a live XeSS frame-generation swapchain in the existing 512 MiB copy-placement reserve on budgets under 10 GiB; no reserve is added on larger budgets and multiple upscalers do not stack the reserve. Also adapt the 35 exact terrain-transform / cascade shader hashes from the PR. On AMD using the strict floating-point defaults these use the existing legacy multiplication shortcut only if the current bounded-operand, class-check and finite-value guards allow it. No global fast-math change. Set `LARP_SHORE_MUL=0` for a comparison run; explicit `LARP_SHADER_OPT` or `LARP_AMD_FAST_FP` takes precedence. The per-shader rule and effective translation settings participate in shader and warm-manifest cache identity. Changing translator source can require recompilation.
- The packed fog/water coordinate UINT view transport from #1910 requires matching producer/consumer descriptors, host binding and cache serialization changes. It is not ported in this follow-up. The original terrain disappearance reported by Legacy #146/#153/#155/#159 and stock Vodka #2058/#2369/#2839 cannot yet be marked fixed. In particular, the sun guard was introduced after the initial 0.7.1 regression.

Native CI includes the new exact compute guard, shoreline alias, XeSS budget and per-shader selection tests. Test the same beach/mud/forest and indoor scenes with 0.8.5, 0.8.7 and this 0.8.8 candidate, cold and warm cache; then compare `LARP_SHORE_MUL=0` on AMD at the same settings. Check 8 GB RDNA1 with XeSS FG off/on and record actual base FPS and DXGI budget. No public release was created; no local GPU playback is claimed.
