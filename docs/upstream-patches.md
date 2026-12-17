# Upstream patches

## Nightshade

`patches/nightshade/0001-external-output.patch` applies to the pinned trunk submodule. `scripts/init.ps1` verifies the exact revision and applies the patch idempotently; it refuses conflicts rather than overwriting local changes.

Changes are isolated to nightshade-wgpu: optional-surface initialization retaining the native constructor, surface-free creation with explicit backend selection, validated owned/external output attachment, external-target availability in frame dispatch, clearing external output on native surface recreation, and a public re-export of existing depth-pick readback.

`0002-embedded-viewer-core.patch` separates the viewer schedules from native UI, introduces owned snapshots/action submission and embedded application composition, and retains `ViewerPlugin` as the original frontend composition. Tests exercise native startup and UI-free edits/undo. The original trunk viewer passes a cargo check with the rendering patch. `0003-deferred-spawn-selection.patch` fixes inspector registration before queued spawn components exist, so new lights expose their properties and correct names immediately. Core tests cover light/camera edits and history as well as native HTTP MCP servicing. Existing applications are not claimed runtime regression-tested. The native constructor still queries native surface capabilities and configures/presents normally. Output rendering reuses the existing graph instead of replacing postprocessing.

`0004-mcp-alignment.patch` aligns the existing native MCP tools with inspector transform/material/light history, preserves selection for targeted edits, reports tool failures accurately, validates arguments and bounds, expires unstarted calls, and adds animation/morph controls. Protocol, schema, queue and native HTTP regressions cover errors and frontend-world undo/redo. See [MCP contract](mcp.md). The existing legacy HTTP endpoint and protocol version are preserved.

`0005-mcp-transform-batches.patch` adds bounded, prevalidated transform batches through the shared inspector mutation helper. A batch records one grouped history edit and returns all post-edit transforms. HTTP regressions cover invalid/duplicate targets, numeric overflow, no partial writes and grouped undo/redo. Procedural clients can use this tool for synchronized updates; the [cinematic example](../examples/mcp-cinematic/README.md) now uses native animation clips for its object/camera tracks and MCP morph controls.

`0006-frontend-camera-access.patch` exposes the persistent editor camera and registers frontend camera names in the existing viewer snapshot. This lets camera tiles share native camera discovery without exposing private viewer resources.

`0007-dx12-indirect-builtins.patch` disables the pinned wgpu 29 DirectX 12 indirect-count feature to retain correct vertex/instance base builtins through the existing indirect fallback. This fixes visible morph deformation in the bundled animated cube; rendered-pixel regressions cover explicit weights and playing clips in all four cameras. Vulkan negotiation remains unchanged and has a unit regression. See [shared cameras](shared-cameras.md).

`0008-mcp-operation-tracking.patch` adds bounded operation IDs for queued scene edits, generation-aware target checks, retained effective-state results and an explicit scene-application completion boundary. It adds idempotent playback and keeps file/renderer worker acknowledgements untracked. Native HTTP and core regressions cover retained results, invalid IDs, tracker bounds, stale-target failure and repeated playback commands. See [MCP contract](mcp.md).

`0009-mcp-camera-views.patch` adds frontend camera-tile state and a bounded request bridge to the existing native endpoint. Four tools query/change layout, focus and camera assignment. Frontends publish actual camera IDs/rectangles and complete operation records only after application. The original native frontend reports unsupported rather than claiming tile control. GPUI uses the existing shared-scene camera implementation. See [shared camera tools](mcp.md#shared-camera-tiles).

## GPUI

Nightshade `0010-mcp-material-values.patch` extends material query/results with all previously omitted editable scalar values. The native HTTP regression initializes nondefault advanced material values through the action dispatcher and verifies their query values. Existing argument schemas remain unchanged.

`patches/gpui/0001-shared-external-images.patch` is a reviewable diff against the pristine `gpui-pre` and `gpui-pre-windows` 0.3.14 source exports. Paths are relative to `upstream/gpui-snapshot`; the source changes are already applied there. Export provenance is Zed `f126950f9d3b62666f97437ae5d4ccac2272c4db`, as declared by those published packages. Root Cargo patches select the local exports. Their normalized manifests are kept so the exact matching registry family remains usable without cloning the entire Zed dependency workspace.

Generic changes: owned `ExternalTexture` images, external atlas import with explicit unsupported errors, and a cache insertion helper. The Windows atlas allocates a whole imported texture as a polychrome tile. Existing sprite shaders/order/masks handle it. Windows-only code owns NT handles, checks LUIDs and descriptors, and enqueues producer/consumer fence operations around sprite drawing. Last-frame eviction retires imported native objects and the producer lease until consumer completion.

## Unsafe review notes

Interop is confined to the Windows producer module and GPUI's `shared_texture.rs` importer. Native D3D allocations use BGRA8, one sample/layer/mip, shared heaps and simultaneous access. wgpu import occurs on the allocating device. The imported descriptor matches the native resource; native COM and NT handle ownership survive asynchronous commands. A normal wgpu copy is followed by a tracked transition to COMMON before signaling the shared fence.

`0002-shared-frame-synchronization.patch` follows the initial GPUI patch. It splits producer/consumer fence timelines, retains producer objects in exported frames, validates completed publication before drawing, and adds bounded D3D11 failure diagnostics. Matching producer changes retain at most two retired rings until consumer completion and lease expiration. D3D11 signals a fresh consumer value for each draw; no foreign-queue GPU wait is enqueued. CPU fence polling provides backpressure without blocking the UI thread. A native import test reads actual rendered pixels and checks pending publication, reuse and retirement. These corrections do not resolve the full-scene D3D11 hang; see [GPU validation](windows-gpu-validation.md).

This is a source/lifetime self-review and runtime validation on one adapter. Independent review, debug-layer validation, device-loss handling and broad-driver testing remain outstanding. The GetCompletedValue device-removal sentinel stops shared presentation with an error; native device recreation is not implemented.


`0003-consumer-sampling-isolation.patch` pins each sampled view with its matching synchronization owner in one atlas lookup, unbinds shared shader resources before signaling, and exposes draw hooks for native sampling validation. Opt-in interop probes isolate import/signaling/frozen sampling from live scene drawing; these modes are diagnostic only. A separate serialized fullscreen D3D11 sampling test passes 600 changing-camera cube frames, while full-viewer shared presentation remains failing.

`0004-retain-evicted-shared-imports.patch` keeps evicted external atlas entries out of drawable lookup while retaining native D3D11 objects and their producer lease until consumer fence completion. Collection runs before rendering/import; producer leases provide backpressure. A shared-fence-gated WARP regression verifies eviction/retention/release. Opt-in diagnostics count successful Present submissions. The matching application stress driver exercises native resize, dock reset and minimize/restore; fresh full-viewer checks now pass on the tested RTX 4080. See [current GPU validation](windows-gpu-validation.md).

`0005-remove-investigation-probes.patch` removes the temporary runtime probe modes and public sampling hooks while retaining normal sprite binding, unbinding, retirement and failure diagnostics. The standalone six-stage sampling harness and test-only worker frame tap were also removed from the integration crate. Maintained native lifetime regressions and visible-editor acceptance/stress checks replace those investigation-only controls.

`0006-poll-external-image-retirement.patch` adds a default nonblocking atlas retirement hook and `Window::poll_external_images()`. The Windows atlas releases only GPU-complete imports through it; a window-bound viewport polling task drives the hook even without a draw. This breaks the frame-pool/redraw scheduling cycle without an extra pixel copy or UI-thread GPU wait. The native eviction regression verifies release through the public hook without a subsequent render/import.

`0007-presentation-benchmark-events.patch` adds opt-in QPC-timestamped successful Present-return events under `GPUI_NIGHTSHADE_BENCHMARK`. It measures CPU API submission, not scanout or GPU completion. Matching integration hooks track unique published/adopted scene frames. See [presentation benchmark](presentation-benchmark.md).


Nightshade `0011-deferred-effects-startup.patch` defers bloom, depth-of-field,
TAA and FXAA shader compilation and GPU resources until each pass is enabled.
Graph declarations and enable predicates remain available before allocation;
initialized resources are retained across toggles. First activation can incur
compilation latency. The GPU regression resizes before activation, switches AA,
toggles effects and verifies rendered pixels.

Native renderer checkpoints log the preceding stage duration at info level.
The embedded viewer also logs composition, renderer construction, offscreen
initialization and first render durations (including total time to first render).
Use `$env:RUST_LOG='info'` when launching the viewer to inspect the measurements.
These timings end at rendering submission, not first display presentation or
completion of asynchronous model loading. Compare repeated launches of the same
built executable, scene, backend and settings; keep cold and warm runs separate.


Nightshade `0012-browser-material-selection.patch` defaults browsers to full material
rendering, with compact shaders available through `?materials=compact` or
`?safe=1`. Compact mode trades advanced PBR effects for startup speed; native
material selection is unchanged. The root
web profile also optimizes `naga`/`naga_oil`. See the browser measurements in
[startup performance](startup-performance.md).


## Current dependency migration (2026-12-17)

The historical GPUI patches above describe the 0.3.14 snapshot integration.
The active exports now live in `upstream/gpui-official`: official `gpui`,
`gpui_renderer_d3d11` and `gpui_renderer_wgpu` 0.3.0 from Zed GPUI commit
`531fd5df2f7fb9c6f8406f885c5254dfa5755ba9`. GPUI Kit 1.0.0 comes from crates.io.
`patches/gpui/0008-official-gpui-0.3.patch` is the consolidated delta against
those pristine published packages, not an extra patch to apply after 0001–0007.
It carries external-image import, fence synchronization, eviction retirement,
nonblocking retirement polling, opt-in presentation timings and bounded browser
atlas reuse into the new renderer crates. Dedicated browser image textures are
reused only while empty; at most three empty textures per kind are retained.

Nightshade `0013-wgpu31-math.patch` migrates rendering to wgpu/naga 31 and
nalgebra 0.35 / nalgebra-glm 0.21. The naga_oil 0.23 local export is still needed:
the published 0.23 package targets naga 30. The enum2schema export aligns its
optional nalgebra-glm implementation with 0.21. Licenses remain in both exports.
`0014-latest-dependencies.patch` updates the embedded viewer's HTTP/executor
dependencies and handles fallible wgpu 31 mapped-buffer views in proximity,
acoustics and cubemap readback. The consolidated Nightshade patch is regenerated
against the pinned source so initialization and its reverse check are idempotent.
