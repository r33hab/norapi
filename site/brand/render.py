"""Render the brand sources in site/brand/ to the files the site serves (site/assets/).

Run with `make brand` after changing a source. Needs Chrome or Chromium; set CHROME to its
path if it is not in the default macOS location. The outputs are committed, so building the
site never needs a browser.
"""

from __future__ import annotations

import os
import struct
import subprocess
import tempfile
from pathlib import Path

BRAND = Path(__file__).resolve().parent
ASSETS = BRAND.parent / "assets"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# file name -> (source, size): square icons
ICONS = {
    "icon-512.png": ("icon.svg", 512),  # manifest "any" and the Organization logo
    "icon-192.png": ("icon.svg", 192),
    "icon-maskable-512.png": ("icon-full-bleed.svg", 512),  # Android crops it to a shape
    "apple-touch-icon.png": ("icon-full-bleed.svg", 180),  # iOS rounds the corners itself
}
FAVICON_SIZES = (16, 32, 48)  # inside favicon.ico; Google shows a 48 px multiple in results


def screenshot(url: str, width: int, height: int, out: Path) -> None:
    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--allow-file-access-from-files",
            "--default-background-color=00000000",
            "--force-device-scale-factor=1",
            f"--window-size={width},{height}",
            f"--screenshot={out}",
            url,
        ],
        check=True,
        capture_output=True,
    )


def square(source: str, size: int, out: Path, tmp: Path) -> None:
    page = tmp / f"{out.stem}.html"
    page.write_text(
        "<!doctype html><style>html,body{margin:0;background:transparent}</style>"
        f'<img src="{(BRAND / source).as_uri()}" width="{size}" height="{size}"'
        ' style="display:block">',
        encoding="utf-8",
    )
    screenshot(page.as_uri(), size, size, out)


def write_ico(pngs: list[Path], out: Path) -> None:
    """An .ico that holds PNG images, which every current browser reads."""
    blobs = [p.read_bytes() for p in pngs]
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    entries = b""
    for blob in blobs:
        width, height = struct.unpack(">II", blob[16:24])
        entries += struct.pack(
            "<BBBBHHII", width % 256, height % 256, 0, 0, 1, 32, len(blob), offset
        )
        offset += len(blob)
    out.write_bytes(header + entries + b"".join(blobs))


def main() -> None:
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        for out, (source, size) in ICONS.items():
            square(source, size, ASSETS / out, tmp)
        small = []
        for size in FAVICON_SIZES:
            png = tmp / f"favicon-{size}.png"
            square("icon.svg", size, png, tmp)
            small.append(png)
        write_ico(small, ASSETS / "favicon.ico")
    logo = (BRAND / "logo.html").as_uri()
    screenshot(logo, 640, 240, ASSETS / "logo.png")
    screenshot(logo + "?dark", 640, 240, ASSETS / "logo-dark.png")
    screenshot((BRAND / "og.html").as_uri(), 1200, 630, ASSETS / "og.png")
    for name in [*ICONS, "favicon.ico", "logo.png", "logo-dark.png", "og.png"]:
        print(f"brand: {ASSETS / name} ({(ASSETS / name).stat().st_size} bytes)")


if __name__ == "__main__":
    main()
