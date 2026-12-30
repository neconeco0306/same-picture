"""Makes small videos where the answer is known, and checks what the tool finds."""
import json, os, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = 0
def check(name, ok, more=''):
    global bad; bad += not ok; print('ok ' if ok else 'NG ', name, '' if ok else more)
def tool(*a):
    p = subprocess.run([sys.executable, os.path.join(R, 'same_picture.py'), *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8'); return p.returncode, p.stdout, p.stderr
S = 's=320x180:r=15'
def color(c, d): return f'color=c={c}:{S}:d={d}'
def make(name, inputs, graph):
    p = os.path.join(D, name); c = ['ffmpeg', '-v', 'error', '-y']
    for i in inputs: c += ['-f', 'lavfi', '-i', i]
    subprocess.run(c + ['-filter_complex', graph, '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', p], check=True); return p
def pics(p, *a): return [round(x['seconds'], 1) for x in json.loads(tool('--json', *a, p)[1])['pictures']]
def near(a, b): return len(a) == len(b) and all(abs(x - y) <= 0.5 for x, y in zip(a, b))
with tempfile.TemporaryDirectory() as D:
    for name, inputs, graph, want in (
        ('cuts', [color('red', 3), color('blue', 10), color('green', 2)], 'concat=n=3', [3, 10, 2]),
        ('fade over 1 s', [color('red', 6), color('blue', 6)], 'xfade=duration=1:offset=5', None),
        ('subtitle changes only', [color('gray', 12)], "drawbox=x=40:y=150:w=240:h=20:color=white:t=fill:enable='lt(mod(t,2),1)'", [12]),
        ('grain only', [color('gray', 10)], 'noise=alls=20:allf=t', [10]),
        ('half the screen changes', [color('gray', 10)], "drawbox=x=0:y=0:w=160:h=180:color=white:t=fill:enable='gte(t,4)'", [4, 6]),
        ('one picture', [color('black', 5)], 'null', [5])):
        got = pics(make(name.replace(' ', '_') + '.mp4', inputs, graph))
        check(name, near(got, want) if want else len(got) == 2 and abs(got[0] - 5.4) < .8, got)
    slow = pics(make('slow.mp4', ['testsrc2=s=640x180:r=15:d=12'], "crop=320:180:x='t*25':y=0")); check('a slow move is not one 12-second picture', len(slow) >= 2, slow)
    p = os.path.join(D, 'cuts.mp4'); c, o, _ = tool(p); check('text, exit 1', c == 1 and '0:03 - 0:13   10.0 s' in o, o); check('limit, exit 0', tool('--limit', '11', p)[0] == 0)
    q = os.path.join(D, 'r.html'); tool('--html', q, p); h = open(q, encoding='utf-8').read(); check('page has one picture', h.count('<img') == 1 and h.count('<li') == 3)
    got = pics(make('dark.mp4', [color('0x101010', 4), color('0x202a10', 4)], 'concat=n=2')); check('two dark scenes', near(got, [4, 4]), got)
    box = lambda x, a, b: f"drawbox=x={x}:y=60:w=60:h=60:color=black:t=fill:enable='between(t,{a},{b})'"
    v = make('slides.mp4', [color('white', 12)], ','.join((box(20, 0, 3.9), box(120, 4, 7.9), box(220, 8, 12)))); check('slides with --change 5', near(pics(v, '--change', '5'), [4, 4, 4]), pics(v, '--change', '5'))
    os.link(p, os.path.join(D, 'a:b.mp4')) if os.name != 'nt' else None; check('colon in the name', os.name == 'nt' or tool(os.path.join(D, 'a:b.mp4'))[0] == 1)
    long = make('long.mkv', [color('gray', 14)], 'noise=alls=60:allf=t'); b = open(long, 'rb').read(); cut = os.path.join(D, 'cut.mkv'); open(cut, 'wb').write(b[:len(b) // 4]); c, o, e = tool(cut); check('damaged file is not called fine', c == 2 and 'could be read' in e, (c, o, e))
    check('bad places', tool('--html', os.path.join(D, 'no', 'r.html'), p)[0] == 2 and tool('--limit', 'nan', p)[0] == 2)
    t = os.path.join(D, 'x.mp4'); open(t, 'w').write('hello'); check('not a video', tool(t)[0] == 2 and tool(os.path.join(D, 'no.mp4'))[0] == 2 and tool()[0] == 2 and tool('--html', p, p)[0] == 2 and os.path.getsize(p) > 100)
sys.exit(bool(bad))
