use gpui_nightshade::{
    host::ViewportHost,
    presentation::{AlphaMode, readback::ReadbackRing},
    wgpu,
};
use nightshade_viewer_core::{ViewerArguments, ViewerConnection, ViewerCorePlugin, ViewerRuntime};
use std::time::Instant;
fn main() -> Result<(), Box<dyn std::error::Error>> {
    if std::env::var_os("NIGHTSHADE_STARTUP_TRACE").is_some() {
        tracing_subscriber::fmt()
            .with_env_filter("nightshade_viewer_core=info,nightshade_wgpu=info")
            .with_ansi(false)
            .init();
    }
    let started = Instant::now();
    let runtime = pollster::block_on(ViewerRuntime::with_options(
        ViewerArguments {
            no_agent: true,
            preview: true,
            ..Default::default()
        },
        wgpu::Backends::VULKAN,
        640,
        480,
        ViewerConnection::default(),
        ViewerCorePlugin {
            persist_settings: false,
            remote_catalogs: false,
        },
    ))?;
    let submitted_ms = started.elapsed().as_secs_f64() * 1000.;
    println!(
        "BENCHMARK_ADAPTER {} {:?}",
        runtime.renderer().gpu_profile.name,
        runtime.renderer().gpu_profile.backend
    );
    let device = &runtime.renderer().device;
    device.poll(wgpu::PollType::wait_indefinitely())?;
    let completed_ms = started.elapsed().as_secs_f64() * 1000.;
    let texture = runtime
        .renderer()
        .external_output
        .as_ref()
        .ok_or("no output")?;
    let mut ring = ReadbackRing::new(device, 640, 480, 0, texture.format(), AlphaMode::Opaque, 2)?;
    ring.enqueue(device, &runtime.renderer().queue, texture, 0)?;
    device.poll(wgpu::PollType::wait_indefinitely())?;
    let frame = ring.take_latest().ok_or("no frame")?;
    let hash = frame.rgba.iter().fold(0xcbf29ce484222325u64, |hash, byte| {
        (hash ^ u64::from(*byte)).wrapping_mul(0x100000001b3)
    });
    println!(
        "STARTUP_RESULT {{\"submitted_ms\":{submitted_ms:.3},\"completed_ms\":{completed_ms:.3},\"readback_ms\":{:.3},\"pixel_hash\":\"{hash:016x}\"}}",
        started.elapsed().as_secs_f64() * 1000.
    );
    Ok(())
}
