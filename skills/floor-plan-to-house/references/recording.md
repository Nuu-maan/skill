# Recording

`scripts/record.cjs` runs the page in headless Chrome with its own clock and saves every frame. The video is smooth however slow the computer is. Run it; there is no need to read it.

Needs Node 22+, ffmpeg on the PATH and a recent Google Chrome. If Chrome isn't found, set `CHROME` to its full path.

## Commands

```bash
# Quick preview first: one frame per second of video
node scripts/record.cjs house.html preview.mp4 --full --every 60

# Everything: presentation, walk, all styles, evening, tour, dollhouse
node scripts/record.cjs house.html house.mp4 --full

# The same, several times quicker
node scripts/record.cjs house.html house.mp4 --full --fast

# In 4K
node scripts/record.cjs house.html house-4k.mp4 --full --4k

# Only the presentation, one file per style, for slow laptops
node scripts/record.cjs house.html show-scandinavian.mp4 --style 0
node scripts/record.cjs house.html show-modern-luxury.mp4 --style 1
node scripts/record.cjs house.html show-family-friendly.mp4 --style 2
```

`--crf` sets the quality (default 18, lower is better and larger).

## What to expect

- A full video is the presentation plus 63.5 seconds. For seven steps and eight views that is 114 seconds, 6,840 frames.
- The script prints the time per frame. Multiply it by the frame count before promising the user a time. Run long recordings in the background.
- The page is drawn at 4K and scaled down for 1080p, so both take about the same time. `--fast` draws at 1080p directly: about four times quicker in our test, with slightly rougher edges. Use it for drafts and for videos that a website will compress anyway.
- The file stays at 0 bytes or won't open until the recording has finished. That is normal.
- There is no sound.

## Check it

1. Turn the preview into a contact sheet and look at every frame: `ffmpeg -i preview.mp4 -vf "scale=320:-1,tile=8x16" -frames:v 1 sheet.png`
2. Fix the page, not the video.
3. After the full recording, compare the frame count with the number the script announced: `ffprobe -v error -show_entries stream=nb_frames,width,height -of csv=p=0 house.mp4`

## Problems

| Message | Do this |
|---|---|
| `This Chrome cannot draw page text into a canvas` | Update Chrome. The script relies on `drawElementImage`. |
| `The page did not finish loading` | Open the page with `?test` and read the console. It also needs internet for three.js. |
| `Page error:` | An error inside the page. The text names the line. |

## Files for a slow laptop

Copy `house.html` and the three `show-….mp4` files into one folder. Light mode plays them in place of the live presentation. The long video is not needed there.
