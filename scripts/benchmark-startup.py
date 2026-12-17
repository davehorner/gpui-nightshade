"""Compare eager/deferred startup in separate processes; restore sources after baseline build."""
from pathlib import Path
import argparse, json, subprocess, shutil, time, statistics
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--before", type=Path)
parser.add_argument("--after", type=Path)
parser.add_argument("--pairs", type=int, default=12)
parser.add_argument("--output", type=Path, default=Path("target/startup-benchmark"))
args = parser.parse_args()
if bool(args.before) != bool(args.after):
    parser.error("--before and --after must be supplied together")
ROOT = Path(__file__).resolve().parents[1]
OUT = (ROOT / args.output).resolve()
OUT.mkdir(parents=True, exist_ok=True)
PREFIX = 'crates/plugins/compose/nightshade-wgpu/src/renderer/wgpu/passes/postprocess/'
PATHS = [PREFIX + name + '.rs' for name in ['bloom', 'depth_of_field', 'taa', 'fxaa']]
def build(label):
    with (OUT / (label + '-build.jsonl')).open('w') as log:
        subprocess.run(['cargo', 'build', '-p', 'nightshade-viewer-core', '--example', 'startup_benchmark', '--locked', '--message-format=json'], cwd=ROOT, stdout=log, check=True)
    messages = [json.loads(line) for line in (OUT / (label + '-build.jsonl')).read_text().splitlines() if line.startswith('{')]
    executable = next(m['executable'] for m in messages if m.get('reason') == 'compiler-artifact' and m.get('target', {}).get('name') == 'startup_benchmark' and m.get('executable'))
    target = OUT / (label + '.exe')
    shutil.copy2(executable, target)
    return target
if args.before:
    binaries = {"before": args.before.resolve(), "after": args.after.resolve()}
else:
    new = build('deferred')
    originals = {path: (ROOT / 'upstream/nightshade' / path).read_bytes() for path in PATHS}
    try:
        for path in PATHS:
            content = subprocess.check_output(['git', '-C', str(ROOT / 'upstream/nightshade'), 'show', 'HEAD:' + path])
            (ROOT / 'upstream/nightshade' / path).write_bytes(content)
        old = build('eager')
    finally:
        for path, content in originals.items():
            (ROOT / 'upstream/nightshade' / path).write_bytes(content)
    binaries = {"eager": old, "deferred": new}
rows = []
for index in range(args.pairs + 1):
    labels = list(binaries) if index % 2 == 0 else list(reversed(binaries))
    for label in labels:
        started = time.perf_counter()
        result = subprocess.run([str(binaries[label])], cwd=ROOT, capture_output=True, text=True, check=True, timeout=90)
        wall = (time.perf_counter() - started) * 1000
        (OUT / f'{index:02}-{label}.log').write_text(result.stdout + result.stderr)
        data = json.loads(next(line.split('STARTUP_RESULT ', 1)[1] for line in result.stdout.splitlines() if 'STARTUP_RESULT ' in line))
        data.update(label=label, iteration=index, process_ms=wall, warmup=index == 0)
        rows.append(data)
        (OUT / 'results.json').write_text(json.dumps(rows, indent=2))
        print(json.dumps(data), flush=True)
summary = {}
for label in binaries:
    selected = [row for row in rows if row['label'] == label and not row['warmup']]
    summary[label] = {metric: {'median': statistics.median(row[metric] for row in selected), 'min': min(row[metric] for row in selected), 'max': max(row[metric] for row in selected)} for metric in ['submitted_ms', 'completed_ms', 'readback_ms', 'process_ms']}
(OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
assert len({row['pixel_hash'] for row in rows}) == 1, 'first-frame pixels differ'
