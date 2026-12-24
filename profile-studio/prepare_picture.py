"""Gets a picture ready for the profile: the right shape, small, and without private data such as the place it was taken.

    python3 profile-studio/prepare_picture.py photo  ~/Downloads/me.jpg              my photo, cut to a square
    python3 profile-studio/prepare_picture.py badge  ~/Downloads/badge.png  aws-ai   an official badge, without the box around it
    python3 profile-studio/prepare_picture.py demo   ~/Downloads/app.png    app      the window on a card under "Live demos"
    python3 profile-studio/prepare_picture.py phone  ~/Downloads/app.png    app      the same window on phones
    python3 profile-studio/prepare_picture.py screen ~/Downloads/app.png    app      a screenshot for the big card or a section

demo and phone take the top of the screenshot. Choose the part that says the most with three more numbers, left,top,width:

    python3 profile-studio/prepare_picture.py demo   ~/Downloads/app.png    app  40,1139,1132

It needs a package:  python3 -m pip install pillow
"""
import io
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageCms, ImageDraw, ImageFilter, ImageOps
except ImportError:
    sys.exit("Please run this first:  python3 -m pip install pillow")

PICTURES = Path(__file__).resolve().parent / "pictures"
LIMIT = 150 * 1024      # the same limit as in check.py
WINDOW = {"demo": (742, 294), "phone": (360, 308)}      # the browser windows under "Live demos", with at least two pixels for each one on the page


def opened(file):
    """The picture, the right way up and in the normal colours of the web. Phones and Macs store a note how their colours are meant."""
    im = ImageOps.exif_transpose(Image.open(file))
    note = im.info.get("icc_profile")
    im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    if note:
        try:
            im = ImageCms.profileToProfile(im, io.BytesIO(note), ImageCms.createProfile("sRGB"))
        except (ImageCms.PyCMSError, ImportError):         # a damaged note, one for another kind of picture, or a Pillow without this part
            pass
    return im


def solid(im):
    """Without a see-through part, which JPG would paint black. A Mac photographs a window with such an edge around it:
    the edge goes, and the window fills the picture."""
    if im.mode != "RGBA":
        return im
    clear = im.getchannel("A")
    window = clear.point(lambda a: 255 * (a > 250)).getbbox()
    out = Image.new("RGB", im.size, "white")
    out.paste(im, mask=clear)
    return out.crop(window) if window else out


def small_jpg(im, file):
    """Save as JPG with the best quality that stays under the limit. A picture that is still too big gets fewer pixels."""
    while True:
        for quality in (90, 85, 80, 72, 64, 55):
            data = io.BytesIO()
            im.save(data, "JPEG", quality=quality, subsampling=0 if quality > 80 else 2)
            if data.tell() < LIMIT:
                return file.write_bytes(data.getvalue())
        im = im.resize((round(im.width * 0.8), round(im.height * 0.8)), Image.LANCZOS)


def photo(im, name):
    file = PICTURES / "photo.jpg"
    small_jpg(ImageOps.fit(solid(im), (384, 384), Image.LANCZOS, centering=(0.5, 0.35)), file)      # keep the face, not the chest
    return file, 'photo = "pictures/photo.jpg"'


def badge(im, name):
    im = im.convert("RGBA")
    if im.getchannel("A").getextrema()[0] == 255:       # no transparent part: remove the flat box, starting at the edges
        box, w, h = im.convert("RGB"), im.width, im.height
        for spot in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)):
            if box.getpixel(spot) == im.convert("RGB").getpixel(spot):
                ImageDraw.floodfill(box, spot, (255, 0, 255), thresh=40)
        red, green, blue = ImageChops.difference(box, Image.new("RGB", im.size, (255, 0, 255))).split()
        mask = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda v: 255 * (v > 0))
        im.putalpha(mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8)))
    seen = im.getchannel("A").point(lambda a: 255 * (a > 40)).getbbox()
    if not seen:
        sys.exit("This badge is empty: the whole picture has the same colour.")
    im = im.crop(seen)
    im = ImageOps.contain(im, (200, 200), Image.LANCZOS)
    file = PICTURES / f"{name}.png"
    im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(file, optimize=True)
    return file, f'badge = "pictures/{file.name}"'


def screen(im, name):
    file = PICTURES / f"{name}.jpg"
    small_jpg(ImageOps.contain(solid(im), (960, 960), Image.LANCZOS), file)
    return file, f'picture = "pictures/{file.name}"\npicture_words = "Write here what the screenshot shows."'


def demo(im, name):
    file = PICTURES / f"live-{name}.jpg"
    small_jpg(ImageOps.fit(solid(im), WINDOW["demo"], Image.LANCZOS, centering=(0.5, 0)), file)         # the top of the page
    return file, (f'screen = "pictures/{file.name}"\nscreen_words = "Write here what the screenshot shows."\nshort = "One line under the name."\n'
                  'big = "Number"\nbig_words = "what it means, in a few words"')


def phone(im, name):
    file = PICTURES / f"live-{name}-phone.jpg"
    small_jpg(ImageOps.fit(solid(im), WINDOW["phone"], Image.LANCZOS, centering=(0.5, 0)), file)
    return file, f'screen_phone = "pictures/{file.name}"'


def part(im, words, shape):
    """The part of a screenshot that says the most. Its height follows from the shape of the window."""
    numbers = re.fullmatch(r"\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*", words)
    if numbers:
        left, top, wide = map(int, numbers.groups())
        tall = round(wide * shape[1] / shape[0])
        if wide and left + wide <= im.width and top + tall <= im.height:
            return im.crop((left, top, left + wide, top + tall))
    sys.exit(f"Write the part as left,top,width in pixels, for example 0,0,{im.width}. It must lie inside the picture, which has {im.width} x {im.height}.")


def main(words):
    kinds = {"photo": photo, "badge": badge, "demo": demo, "phone": phone, "screen": screen}
    if len(words) < 2 or words[0] not in kinds or (words[0] != "photo" and len(words) < 3):
        sys.exit(__doc__)
    file = Path(words[1]).expanduser()
    try:
        picture = opened(file)
    except FileNotFoundError:
        sys.exit(f"There is no file {file}.")
    except OSError:
        sys.exit(f"{file.name} is not a picture that this tool can read. A HEIC photo from an iPhone must be saved as JPG first.")
    if words[0] in WINDOW and len(words) > 3:
        picture = part(picture, words[3], WINDOW[words[0]])
    name = re.sub("[^a-z0-9]+", "-", "".join(words[2:3]).lower()).strip("-") or "picture"
    saved, line = kinds[words[0]](picture, name)
    print(f"Saved {saved} ({saved.stat().st_size / 1024:.0f} KB). The line for profile.toml:\n\n{line}")


if __name__ == "__main__":
    main(sys.argv[1:])
