# Official GPUI exports

These are the published `gpui`, `gpui_renderer_d3d11` and `gpui_renderer_wgpu`
0.3.0 packages, from Zed GPUI revision
`531fd5df2f7fb9c6f8406f885c5254dfa5755ba9`.
Their licenses and `.cargo_vcs_info.json` source metadata are retained.
Root Cargo patches select these exports alongside registry GPUI Kit 1.0.0.

`patches/gpui/0008-official-gpui-0.3.patch` is the consolidated integration
change against the pristine published packages. It retains native shared-image
synchronization/retirement and bounds browser image-atlas reuse. The older
`upstream/gpui-snapshot` exports are historical and are not selected by Cargo.

See `docs/dependency-upgrade.md` for migration details and validation.
