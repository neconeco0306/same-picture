#!/usr/bin/env python3
"""How long does your video show the same picture? Finds the stretches where nothing much changes on screen.

  python3 same_picture.py video.mp4                 list the longest stretches
  python3 same_picture.py --html report.html video.mp4    also write a page with a picture of each one

  --limit 8       report stretches longer than this many seconds
  --change 20     how much of the screen must change to count as a new picture, in percent
                  (try 5 for slides, where only the words change)
  --json          print everything as JSON

Needs ffmpeg and ffprobe. Exit code 0: nothing over the limit, 1: something, 2: it could not measure.
"""
import base64, html, json, math, os, statistics, subprocess, sys
W, H, FPS, STEP = 48, 27, 4, 28      # small pictures are enough, and hide noise and grain. STEP: how different a point must be, of 255

def run(cmd):
    try: p = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError: raise ValueError(f'{cmd[0]} is not installed')
    return p.stdout, p.stderr.decode('utf-8', 'replace').strip()

def name(path): return 'file:' + os.path.abspath(path)      # so that a:b.mp4 and -x.mp4 are files

def frames(path):
    raw, err = run(['ffmpeg', '-v', 'error', '-skip_frame', 'noref', '-i', name(path), '-map', '0:v:0', '-an', '-sn', '-vf', f'fps={FPS},scale={W}:{H}:flags=area,format=rgb24', '-f', 'rawvideo', '-'])
    n = W * H * 3; f = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]
    if not f: raise ValueError(err[-300:] or 'there is no video in this file')
    said, _ = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration:format=duration', '-of', 'csv=p=0', name(path)])
    long = next((float(x) for x in said.decode('utf-8', 'replace').replace(',', '\n').split() if x.replace('.', '', 1).isdigit()), None)
    if long and len(f) / FPS < long * .95 - 1: raise ValueError(f'only {clock(len(f) / FPS)} of {clock(long)} could be read. The file may be damaged. {err[-200:]}')
    return f

def changed(a, b):
    """Share of the points that differ, 0 to 1"""
    if a == b: return 0.0
    light = max(sum(a), sum(b)) / len(a); step = max(8, STEP * min(1, light / 80))      # in a dark picture a small difference counts
    d = [abs(x - y) > step for x, y in zip(a, b)]
    return sum(map(any, zip(d[::3], d[1::3], d[2::3]))) / (W * H)

def stretches(f, part):
    """[(first frame, last frame + 1)]. Each frame is compared with the first settled frame of the stretch, so a slow change counts too."""
    cuts = [0]; base = f[0]; i = 1
    while i < len(f):
        if changed(base, f[i]) >= part:
            j = i
            while j + 1 < len(f) and j - i < FPS and changed(f[j], f[j + 1]) >= part / 4: j += 1     # let a fade or a wipe finish
            cuts.append(i); base = f[j]; i = j
        i += 1
    return list(zip(cuts, cuts[1:] + [len(f)]))

def clock(s): return f'{int(s) // 60}:{int(s) % 60:02d}'

def page(path, out, S, limit, total):
    rows = []; top = max(b - a for a, b in S)
    for a, b in S:
        jpg, _ = run(['ffmpeg', '-v', 'error', '-ss', f'{(a + b) / 2:.2f}', '-i', name(path), '-map', '0:v:0', '-frames:v', '1', '-vf', "scale='min(240,iw)':-2", '-c:v', 'mjpeg', '-f', 'image2pipe', '-']) if b - a > limit else (b'', '')
        img = f'<img alt="" src="data:image/jpeg;base64,{base64.b64encode(jpg).decode()}">' if jpg else ''
        rows.append(f'<li class="{"long" if b - a > limit else ""}"><span>{clock(a)} - {clock(b)}</span><b style="width:{(b - a) / top * 50:.1f}%"></b><i>{b - a:.1f} s</i>{img}</li>')
    long = [b - a for a, b in S if b - a > limit]
    with open(out, 'w', encoding='utf-8') as g: g.write(f'''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Same picture: {html.escape(os.path.basename(path))}</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;max-width:56rem;margin:2rem auto;padding:0 1rem}}ol{{list-style:none;padding:0}}li{{display:flex;align-items:center;gap:.6rem;min-height:1rem;font-variant-numeric:tabular-nums}}
span{{width:7rem;white-space:nowrap;text-align:right}}b{{height:.5rem;background:#8a8f98;border-radius:2px;min-width:2px}}i{{font-style:normal;font-size:.85rem;white-space:nowrap}}.long b{{background:#d9480f;height:1rem}}.long i{{font-weight:700;font-size:1rem}}img{{width:160px;border-radius:4px;margin:.3rem 0}}</style>
<h1>{html.escape(os.path.basename(path))}</h1><p>{clock(total)} long, {len(S)} pictures. {len(long)} stay longer than {limit:g} seconds, {sum(long) / total * 100:.0f}% of the video.</p><ol>{"".join(rows)}</ol>''')

def main(a):
    limit, part, out, js, path = 8.0, 20.0, '', False, ''
    try:
        while a:
            x = a.pop(0)
            if x == '--limit': limit = float(a.pop(0))
            elif x == '--change': part = float(a.pop(0))
            elif x == '--html': out = a.pop(0)
            elif x == '--json': js = True
            elif x.startswith('--') or path: raise ValueError
            else: path = x
        if not path or not 0 < part <= 100 or limit < 0 or not math.isfinite(limit): raise ValueError
    except (ValueError, IndexError): print(__doc__.strip()); return 2
    if out and os.path.exists(out) and os.path.exists(path) and os.path.samefile(out, path): print('the report would overwrite the video', file=sys.stderr); return 2
    if not os.path.isfile(path): print(f'no such file: {path}', file=sys.stderr); return 2
    try: f = frames(path)
    except ValueError as e: print(f'could not read {path}: {e}', file=sys.stderr); return 2
    S = [(x / FPS, y / FPS) for x, y in stretches(f, part / 100)]; total = len(f) / FPS; long = sorted(((b - x, x) for x, b in S if b - x > limit), key=lambda t: (-t[0], t[1]))
    if js: print(json.dumps(dict(file=path, seconds=total, limit=limit, change=part, pictures=[dict(start=x, seconds=y - x) for x, y in S])))
    else:
        print(f"{clock(total)} long, {len(S)} pictures, half of them shorter than {statistics.median(y - x for x, y in S):.1f} s\n{len(long)} stay longer than {limit:g} s, {sum(d for d, _ in long) / total * 100:.0f}% of the video")
        for d, x in long[:15]: print(f"  {clock(x) + ' - ' + clock(x + d):>15}  {d:5.1f} s  " + '#' * min(60, round(d)))
        if len(long) > 15: print(f'  ... and {len(long) - 15} more')
    if out:
        try: page(path, out, S, limit, total)
        except (OSError, ValueError) as e: print(f'could not write {out}: {e}', file=sys.stderr); return 2
    return 1 if long else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
