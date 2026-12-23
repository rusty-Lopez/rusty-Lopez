# Setup

The profile is drawn from the files in `data/`. Edit those, not `README.md` or `assets/`, which are generated.

| File | What it holds |
| --- | --- |
| `data/profile.json` | Name, line, role, stack |
| `data/links.json` | Selected work and contact links |
| `data/stats.json` | GitHub numbers, refreshed daily by the workflow |
| `data/portrait.json` | The ASCII portrait, made from a photo |

## Change the text

Edit the JSON, then run:

```sh
python3 tools/build.py
python3 tools/test_profile.py
```

Both need only Python 3.9 or later. If a row is too long for the card, the build stops and says by how many characters.

## Change the photo

Use a photo with a plain, light background.

```sh
pip install pillow numpy opencv-python-headless
python3 tools/portrait.py photo.png --crop 185,45,715,668
python3 tools/build.py
```

`--crop` is left, top, right, bottom in pixels. For sunglasses, add `--lens "335,280,438,358;465,278,560,356"` with a box for each lens to color them blue and give them the glint.

## Daily update

`.github/workflows/profile.yml` fetches the numbers, redraws the images, runs the checks and commits only if something changed. It uses the token GitHub gives every workflow, so there is no secret to add. To run it by hand, open Actions, choose "Update profile card", then "Run workflow".
