from pathlib import Path
from PIL import Image

assets = Path("assets")
source = assets / "santa snake see.png"

if not source.exists():
    raise SystemExit(f"Missing source image: {source}")

original = Image.open(source).convert("RGBA")

# Resize using premultiplied alpha to prevent dark edge artifacts.
premultiplied = original.convert("RGBa")
sizes = (16, 24, 32, 48, 64, 128, 256)

for size in sizes:
    resized = premultiplied.resize(
        (size, size), Image.Resampling.LANCZOS
    ).convert("RGBA")
    resized.save(assets / f"santa_icon_{size}.png", optimize=True)

# Keep a standard master PNG for reference.
original.save(assets / "santa_snake_icon.png", optimize=True)

# Generate the multi-resolution Windows icon.
original.save(
    assets / "santa_snake_icon.ico",
    format="ICO",
    sizes=[(256,256), (128,128), (64,64),
           (48,48), (32,32), (24,24), (16,16)]
)

# Verify transparency and icon resolutions.
check = Image.open(assets / "santa_snake_icon.png")
ico = Image.open(assets / "santa_snake_icon.ico")

print("Artwork:", original.size)
print("PNG mode:", check.mode)
print("Transparent pixels:", sum(1 for a in check.getchannel("A").getdata() if a < 255))
print("ICO resolutions:", sorted(ico.info["sizes"]))
print("All icon assets generated successfully.")
