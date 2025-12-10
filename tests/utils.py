from PIL import Image
from pathlib import Path

def take_screenshot_half_size(page, path: str, full_page=True):
    full_path = Path(path).with_suffix(".full.png")
    page.screenshot(path=str(full_path), full_page=full_page)

    with Image.open(full_path) as img:
        new_size = (int(img.width * 0.6), int(img.height * 0.6))
        resized_img = img.resize(new_size, Image.Resampling.LANCZOS)
        resized_img.save(path)

    full_path.unlink()
