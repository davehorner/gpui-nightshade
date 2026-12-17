# Dependency upgrade — 2026-12-17

The active workspace uses the latest published direct dependencies checked on
2026-12-17, with the lockfile refreshed to the highest versions permitted by
upstream dependency requirements. Historical Zed/component/snapshot checkouts
remain available as references but are not active dependencies.

| Dependency | Previous lockfile | Current lockfile |
| --- | --- | --- |
| GPUI Kit | local 0.11.0 | registry 1.0.0 |
| GPUI | gpui-pre 0.3.14 | official 0.3.0 |
| wgpu / naga | 29.0.4 / 30.0.1 family | 31.0.1 |
| pollster | 0.4.0 | 1.0.3 |
| ehttp | 0.7.3 | 0.8.0 |
| console_log | 0.2.2 | 1.1.0 |
| gloo-timers | 0.3.0 | 0.4.1 |
| application windows bindings | 0.62.2 | 0.101.0 |
| serde_json | 1.0.154 | 1.0.157 |
| tracing | 0.1.44 | 0.1.45 |
| tracing-subscriber | 0.3.23 | 0.3.24 |

Image 0.25.10, ash 0.38.0+1.3.281, web-time 1.1.0, wasm-bindgen 0.2.130,
wasm-bindgen-futures 0.4.80, js-sys 0.3.107, log 0.4.35 and
console_error_panic_hook 0.1.7 were already current. Nightshade's source pin
`630c74c973f1f1e047123f2fb3090be5a26ba6b9` still matches upstream HEAD.

## Compatibility changes

- GPUI Kit 1.0 selects official GPUI 0.3.0. Core, D3D11 and wgpu renderer
  exports preserve the integration changes and their Apache licenses under
  `upstream/gpui-official`. Their published source revision is
  `531fd5df2f7fb9c6f8406f885c5254dfa5755ba9`.
- Window creation is asynchronous. Editor/demo window tasks are retained with
  `detach_and_log_err`, and their creation closures own captured arguments.
- Kit's `web-threads` default is explicitly disabled so the browser keeps its
  single-threaded backend and does not require cross-origin isolation.
- Native D3D12 texture import supplies wgpu 31's drop callback, binding-view
  dimension, initial usage and content-validity arguments. New textures begin
  uninitialized and uncleared; the normal producer copy initializes them.
- The application's Windows API usage moves to 0.101. GPUI and wgpu-hal still
  expose 0.62 types, so `windows-interop` 0.62 is deliberately retained only at
  that boundary. COM references are cloned before ownership transfers; NT
  handles retain one closing owner. Removing that older binding requires
  upstream GPUI/wgpu-hal changes.
- Fallible mapped-buffer views recover without a panic in proximity, acoustics
  and cubemap readback. The existing readback/timing paths retain their error
  handling.
- Both web renderers now share wgpu 31, eliminating the old wgpu 29 JavaScript
  export workaround. GPUI's new dedicated image textures participate in browser
  atlas reuse, bounded to three empty textures per kind across resize changes.
- The docking visibility fixture now assigns unique IDs to Scene and Inspector,
  as required by the current dock tree's invariant checks.

The local naga_oil 0.23 export is required for naga 31: published naga_oil 0.23
still targets naga 30. The enum2schema export supports nalgebra-glm 0.21.
The lockfile may retain older transitive versions imposed by upstream packages,
including windows 0.62 and unicode-properties 0.1.3 for optional/platform paths.
A final Cargo update dry run proposes no further compatible updates.

## Reproducibility

`patches/gpui/0008-official-gpui-0.3.patch` describes the entire delta against
pristine official GPUI 0.3.0 package exports. It replaces the historical
0001–0007 snapshot patch sequence for the active build.
Nightshade's consolidated patch includes all existing integration/startup work
and the dependency changes in 0013/0014. It applies to pristine files at the pin
and passes a reverse check on the initialized checkout.

`python scripts/prepare.py` initializes only the active Nightshade submodule,
checks the source pin before applying patches and refuses conflicts.
`python scripts/prepare.py --verify-only` and
`pwsh -File scripts/init.ps1 -VerifyOnly` verify without modifying sources.
`just test-core` now uses the root lockfile and patches.

## Validation

| Check | Result |
| --- | --- |
| `cargo check --workspace --all-targets --locked` | Passed |
| `cargo test --workspace --locked` | 27 passed; 10 GPU-dependent tests ignored by default |
| `cargo test -p gpui-nightshade -p gpui-nightshade-components --locked -- --include-ignored --test-threads=1` | All 20 passed, including GPU readback, D3D12/Vulkan sharing and fallback/lifetime tests |
| `cargo test -p viewer --lib core::tests --locked` | All 8 passed |
| `cargo test -p gpui_renderer_d3d11 --lib external_eviction_retains_import_until_consumer_completion --locked -- --ignored --test-threads=1` | Passed on WARP |
| `cargo clippy --workspace --all-targets --locked -- -D warnings` | Passed |
| WASM target check with nightly-2026-10-31 | Passed |
| `python web/build.py` | Full WASM link and wasm-bindgen bundle passed |
| Browser startup and touch Node regressions | Passed |
| Headless Chrome / WebGPU first-frame smoke test | Both runs passed: 13.74 s and 13.84 s; canvas visible, boot screen hidden, no startup errors |
| `git diff --check` and patch application/reverse checks | Passed |

Build logs and browser screenshots are under `target/dependency-upgrade`.
The browser smoke test uses the full material profile on the local desktop GPU;
it does not establish mobile-driver support or compare performance with the old
build. Existing WASM-only dead-code warnings remain. No deployment was performed.


## Clean CI asset correction

The first Pages build after the migration found three font `include_bytes!`
paths still pointing into the historical gpui-component submodule. Local builds
had that reference checkout available, which masked the missing clean-checkout
input. The viewer now owns the same three unmodified font subsets under
`apps/viewer/assets/fonts`, together with their original OFL notices. Web builds
no longer need to initialize gpui-component for source or assets.
