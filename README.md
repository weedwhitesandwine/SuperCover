# SuperCover

Make notebook covers on your Supernote, right on the tablet.

Type a title and two small lines, pick a background, choose white or black lettering, a full-width band or a box behind the words (black or white, framed or not), and save the cover as a picture in any folder. Covers come out at your device's own page size (Manta 1920 × 2560, Nomad 1404 × 1872).

![Every built-in style](docs/styles.png)

## Features

- **Live preview** that redraws a moment after you stop typing.
- **45 built-in backgrounds**: 13 plain (black, white and greys, each on one of the screen's 16 grey levels) and 32 patterns, including marble, composition book, paisley, polka dots, shamrocks, hearts, card suits, houndstooth, plaid, gingham, herringbone, chevron, waves, contour map, honeycomb, fish scales, art deco fans, stars, mosaic, daisies, snowflakes, moons, leaves and more.
- **Your own backgrounds**: put pictures (PNG, JPG or WEBP) in `MyStyle/SuperCover/Backgrounds` and they appear as styles.
- **Edit list**: tick which backgrounds show on the cover screen, with Show all / Hide all for each group.
- **Your choices stay**: picking another background changes only the background, never your lettering, band or box.
- **Lettering**: Jost Bold titles with wide spacing, CAPITALS or as typed; long titles shrink to fit.
- **Save button always at the top**, next to the file name and folder.
- **Save anywhere** the tablet lets plugins write (MyStyle, Note, Document, EXPORT, INBOX, SCREENSHOT), make new folders, and get asked before a cover is replaced (Replace writes over it). The last folder is remembered (default `MyStyle/Covers`).

## Install

1. Download `SuperCover.snplg` from the [latest release](../../releases/latest).
2. Copy it into the `MyStyle` folder on your Supernote (USB, Browse & Access, or your sync service's web page).
3. On the tablet: **Settings → Apps → Plugins → Add Plugin**, choose SuperCover.
4. In a note or document, tap the plugin button in the toolbar and choose **SuperCover**.

Allow file access when asked: SuperCover needs it to save covers and read your own backgrounds. It never uses the internet.

Needs Chauvet firmware with plugin support (3.29 or newer).

## Tip

E-ink screens can show the background previews darker than they are, so dark greys and fine patterns may look plain black at first. Refresh the screen and they show clearly.

## Settings file

`MyStyle/Plugins/SuperCover/config.json` holds the backgrounds you hid and the last save folder.

## Building

React Native 0.79.2 plugin with a small Java module that draws the cover.

```sh
npm install
./buildPlugin.sh          # → build/outputs/SuperCover.snplg
```

Needs JDK 21, the Android SDK (platform 35, build-tools 35.0.0, NDK, CMake) and Node 22.

The built-in backgrounds are drawn from code:

```sh
uv run --with pillow==11.3.0 --with numpy==2.3.4 python tools/make_styles.py        # assets/bg, assets/thumbs, src/styles.ts
uv run --with pillow==11.3.0 --with numpy==2.3.4 python tools/styles_preview.py out.html   # every style as a sample cover
```

## Licence

MIT, see [LICENSE](LICENSE). The bundled Jost typeface is © indestructible type*, SIL Open Font License 1.1 ([assets/fonts/Jost-OFL.txt](assets/fonts/Jost-OFL.txt)).
