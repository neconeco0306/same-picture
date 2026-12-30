# same-picture

**How long does your video show the same picture?** Find the parts where nothing much changes on screen, before your viewers do.

日本語の説明は[下](#日本語)にあります。

```
$ python3 same_picture.py video.mp4
0:44 long, 13 pictures, half of them shorter than 1.2 s
2 stay longer than 8 s, 59% of the video
      0:04 - 0:18   14.0 s  ##############
      0:29 - 0:41   11.8 s  ############
```

`--html report.html` also writes one page with a picture of each long part, so you can go straight to them in your editor.

This is a small made-up video. The red square moves, but the picture stays the same for 14 seconds.

![Report](report.png)

## Use

One file, Python 3.9 or later. It needs `ffmpeg` and `ffprobe`. Your video stays on your computer.

```sh
curl -O https://raw.githubusercontent.com/neconeco0306/same-picture/main/same_picture.py
python3 same_picture.py --html report.html video.mp4
```

| Option | |
|---|---|
| `--limit 8` | Report parts longer than 8 seconds. |
| `--change 20` | A new picture is when 20% of the screen changes. Use 5 for slides where only the words change. |
| `--json` | Every picture with its start and length. |

The exit code is 0 when nothing is over the limit, 1 when something is, and 2 when it could not measure.

## What counts as the same picture

It compares each moment with the moment when the picture started, not with the frame before. So:

- A slow pan or zoom becomes a new picture when enough has changed. A cut detector that compares neighbouring frames misses that.
- Subtitles, a blinking character or a small moving arrow do not count. `ffmpeg`'s own `freezedetect` looks for frames that do not move at all, so these small movements hide a long part from it.
- Film grain does not count.
- A person who talks to the camera without a cut is one picture.

## What it does not know

- A long part is not always bad. A graph that people need to read should stay. It shows you where to look, and you decide.
- 8 seconds and 20% are my choices. I have no data that shows when viewers leave.
- It looks at 4 frames a second at a very small size. Changes shorter than that, or in a small corner, are not seen.
- It decodes the whole video, so a long full HD video takes minutes.

I tried it on one 9-minute explainer video that I made. It found 25 parts over 8 seconds. I checked the longest one, 27 seconds: one diagram in which only a thin line grew. It took 2 minutes on a 4-core Mac that was busy.

`python3 test/test.py` makes small videos with known answers and checks the result.

## 日本語

**動画の同じ画が、何秒続いているか**を測ります。書き出した動画を渡すと、間のびしていそうな所を長い順に出します。`--html report.html` を付けると、その場面の画像つきの一覧ができます。

字幕や、小さく動く矢印だけでは「画が変わった」と数えません。ゆっくり動く画は、十分に変わった所で新しい画と数えます。

長い所が、いつも悪いわけではありません。読ませたい図は、長く見せる方がよい時もあります。見直す場所を探すために使ってください。スライドのように文字だけが替わる動画は、`--change 5` を付けてください。

---

Made with an AI assistant (Claude). MIT license.
