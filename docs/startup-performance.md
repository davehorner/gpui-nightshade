# Startup performance

Measured November 29, 2026 on an NVIDIA GeForce RTX 4080 using Vulkan.
The 640Ãƒâ€”480 embedded viewer benchmark runs without a model argument, agent,
settings persistence or remote catalogs. It excludes Cargo compilation, GPUI
window creation and display presentation. Each sample starts a new process.

Eight alternating before/after pairs follow one warm-up pair. No builds or
validation commands ran during the measured comparison. Both binaries use the
same deferred-effect implementation and application code at dev opt-level 0.
The after binary optimizes only `naga` and `naga_oil` at opt-level 3.

| Median | Before | After | Reduction |
| --- | ---: | ---: | ---: |
| First render submitted | 3.410 s | 2.028 s | 40.5% |
| First render GPU-complete | 3.438 s | 2.056 s | 40.2% |
| First frame read back | 3.453 s | 2.075 s | 39.9% |

GPU-complete ranges were 3.321Ã¢â‚¬â€œ3.918 s before and 1.738Ã¢â‚¬â€œ2.247 s after.
All eighteen samples, including warm-ups, produced the same pixel hash:
`c1a0aed562d98a02`. See [raw samples and summary](startup-benchmark-results.json).

This saves about **1.38 seconds** from repeat development startup. The first
observed launch of each binary remained slow: 10.893 s before and 10.657 s after.
Those single observations are not controlled cold-cache measurements. Release
and browser builds have not been measured by this benchmark.

Startup prepares shaders and pipelines for sky, meshes, skinning, SDF and
particles before rendering. Profiling identified shader/render-graph setup as
the large stage. Optimizing its CPU shader toolchain reduces this cost while
leaving application code debuggable. It adds a one-time dependency rebuild;
release settings are unaffected. Deferring four postprocess effects alone did
not demonstrate an improvement in the earlier exploratory comparison.

## Reproduce

Build `cargo build -p nightshade-viewer-core --example startup_benchmark` with
and without the two `profile.dev.package` overrides in the root Cargo.toml,
saving the executable from each build. Keep all other source and settings fixed.
Then run:

```text
python scripts/benchmark-startup.py --before PATH_TO_BEFORE_EXE --after PATH_TO_AFTER_EXE --pairs 8 --output target/startup-comparison
```

The runner alternates order, excludes one warm-up per binary, records individual
samples and checks identical pixel hashes. Do not run builds during sampling.
Set `NIGHTSHADE_STARTUP_TRACE=1` for diagnostic stage logs in a separate profiling
run; do not mix instrumented and uninstrumented timings.

Without `--before`/`--after`, the script builds the current deferred renderer and
an eager-effect baseline from the pinned upstream versions of the four effect
files. It restores those source files in a `finally` block after building.

The remaining startup work includes creating pipelines for features unused by
the initial scene. Deferring those larger passes and persisting supported
pipeline caches are candidates for further work; neither saving is measured here.


## Browser startup improvement

Chrome 157.0.8103.79, WebGPU, RTX 4080 (ANGLE D3D11), November 29, 2026.
Four alternating page-load pairs followed a warm-up pair in one headless browser.
Each page used a new target. A local HTTP server served uncompressed WASM; no
builds ran during measurements. The measurement spans navigation through the
first scene `ready` event, with the startup screen hidden and canvas present.
The default scene was used; asynchronous model/texture loading can continue
beyond this first frame. First-frame screenshots were visually checked.

| First visible scene | Before | After |
| --- | ---: | ---: |
| Median | 8.815 s | 3.466 s |
| Range | 8.014â€“9.673 s | 2.508â€“4.910 s |
| WASM file | 49,749,643 bytes | 48,964,697 bytes |

The combined change saves **5.35 seconds (60.7%)** at the median in this test:
`naga` and `naga_oil` use opt-level 3 in the web profile, and compact materials are selected. Full rendering remains the browser default;
compact mode is opt-in through `?materials=compact`. The larger observed stage was GPU startup completion;
compact shaders reduce the complexity of the browser's pipeline preparation.
These measurements do not isolate each change's contribution. The WASM file is
784,946 bytes smaller despite the higher compiler optimization setting.

Compact materials preserve skinning/morphs, vertex/instance colors, base and
emissive textures, alpha modes, geometric normals and basic diffuse lighting.
They omit normal/occlusion maps, PBR reflections, IBL, light cookies and advanced
material lobes. Use `?materials=compact` to opt into this quality tradeoff for startup speed.
Full rendering is the default; `?materials=full` also selects it explicitly. Native defaults are unchanged.

This is a local desktop Chrome result, not a mobile or public-site/network
benchmark. Browser/driver caches were not forcibly cleared. The first observed
loads were 13.371 s before and 4.911 s after; these are single observations,
not controlled cold-start statistics. See [browser samples](wasm-startup-benchmark-results.json).

To reproduce:

```text
node scripts/benchmark-web-startup.mjs target/wasm-startup-before target/nightshade-web 4 target/wasm-startup-comparison compact-after
```

The harness uses a separate headless Chrome profile, records GPU information,
stage timings and WASM resources, checks readiness, and captures final screenshots.
The optional final argument `full-before` tests `?materials=full` on the before
URL; `compact-after` selects compact mode on the after URL. `BEFORE_QUERY` and `AFTER_QUERY` can supply other query strings.


### Full mode remains the default

A separate three-pair comparison measured the original full mode against the
final full-default build with optimized shader compiler dependencies:
10.358 s versus 9.351 s median to the first scene (9.7% lower). Ranges overlap:
9.235–10.542 s before and 9.252–9.643 s after. This small sample does not
establish a reliable 10% improvement; the much larger 60.7% result above requires
opting into compact rendering. Both builds stayed in full mode, with no compact
shader checkpoint, no startup error, and a visible canvas in every run.
See [full-mode samples](wasm-full-startup-benchmark-results.json).

The final build is available in `target/nightshade-web`. Full materials are the
default on desktop and mobile; `?materials=compact` and `?safe=1` explicitly
select compact mode, and `?materials=full` overrides the safe setting.
