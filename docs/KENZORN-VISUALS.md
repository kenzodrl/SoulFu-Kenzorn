# Kenzorn visual assets

The Windows workflow creates the four title, credits, loading and menu textures in
`source-tree/datadir`. The four-screen sheet remains the source for `KTITLE.JPG`,
`KCREDITS.JPG` and `KLOAD.JPG`.

For the main menu, the build now renders `assets/kenzorn-menu.svg` separately and
uses that detailed scene as `KMENU.JPG`. This avoids using the simpler menu quadrant
from the four-screen sheet.

The scene textures are square 512x512 images. The actual 16:9 artwork occupies the
central band from pixel row 112 through row 399. The scripts and loading renderer sample
that band with V coordinates 0.21875 through 0.78125. Do not crop away the dark top and
bottom margins unless the UV coordinates in `WKENZBG.SRC`, `WSPLASH.SRC` and
`display_loadin()` are changed at the same time.

The background remains a separate layer. Menu buttons, language selector, logo,
credits and the other controls remain native game UI and must not be flattened into
a screenshot.
