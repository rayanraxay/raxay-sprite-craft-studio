"""
Download all Google Fonts used by Raxay Studio for offline use.
Saves .woff2 files into static/fonts/ and generates a fonts.css file.
"""
import os
import re
import urllib.request
import urllib.parse
import json

FONTS_DIR = os.path.join(os.path.dirname(__file__), 'static', 'fonts')
CSS_OUT   = os.path.join(FONTS_DIR, 'fonts.css')
os.makedirs(FONTS_DIR, exist_ok=True)

# All Google Fonts used by Raxay Studio
GOOGLE_FONTS = [
    'Bangers', 'Bungee', 'Fredoka One', 'Luckiest Guy', 'Pacifico', 'Press Start 2P',
    'Roboto', 'Open Sans', 'Lato', 'Montserrat', 'Oswald', 'Source Sans Pro', 'Slabo 27px',
    'Raleway', 'PT Sans', 'Merriweather', 'Noto Sans', 'Nunito', 'Concert One', 'Prompt',
    'Work Sans', 'Fira Sans', 'Rubik', 'Mukta', 'Quicksand', 'Karla', 'Inconsolata', 'Bitter',
    'Oxygen', 'Lobster', 'Anton', 'Dancing Script', 'Josefin Sans', 'Libre Baskerville',
    'Shadows Into Light', 'Righteous', 'Cinzel', 'Courgette', 'Permanent Marker', 'Amatic SC',
    'Gloria Hallelujah', 'Creepster', 'Nosifer', 'Rye', 'Black Ops One', 'Alfa Slab One',
    'Russo One', 'VT323', 'Silkscreen', 'Chakra Petch', 'Audiowide', 'Monoton', 'Fascinate',
    'Shojumaru', 'Eater', 'Macondo', 'Inter'
]

# Use a modern browser UA so Google returns woff2
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

css_blocks = []
failed = []

def fetch(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read()

for font_name in GOOGLE_FONTS:
    slug = font_name.replace(' ', '+')
    api_url = f"https://fonts.googleapis.com/css2?family={slug}&display=swap"
    print(f"Fetching CSS for: {font_name} ...", end=' ')

    try:
        css_bytes = fetch(api_url, HEADERS)
        css_text  = css_bytes.decode('utf-8')

        # Extract all src: url(...) woff2 entries with their unicode-range
        face_blocks = re.findall(r'@font-face\s*\{([^}]+)\}', css_text, re.DOTALL)

        if not face_blocks:
            print("NO @font-face FOUND – skipping")
            failed.append(font_name)
            continue

        font_css_parts = []
        for block in face_blocks:
            # Get woff2 url
            url_match = re.search(r"url\(([^)]+\.woff2[^)]*)\)", block)
            if not url_match:
                continue
            woff2_url = url_match.group(1).strip("'\"")

            # Build local filename
            url_path = urllib.parse.urlparse(woff2_url).path
            fname    = os.path.basename(url_path)
            local_path = os.path.join(FONTS_DIR, fname)

            # Download woff2 if not already present
            if not os.path.exists(local_path):
                try:
                    data = fetch(woff2_url, HEADERS)
                    with open(local_path, 'wb') as f:
                        f.write(data)
                except Exception as dl_err:
                    print(f"\n  !! Could not download {woff2_url}: {dl_err}")
                    continue

            # Replace remote url with local path in block
            local_ref = f"url('/static/fonts/{fname}') format('woff2')"
            new_block = block

            # Replace src line to only keep our local woff2
            new_block = re.sub(
                r"src:[^;]+;",
                f"src: {local_ref};",
                new_block
            )
            font_css_parts.append(f"@font-face {{{new_block}}}")

        if font_css_parts:
            css_blocks.append(f"\n/* {font_name} */\n" + "\n".join(font_css_parts))
            print(f"OK ({len(font_css_parts)} variant(s))")
        else:
            print("no woff2 variants found")
            failed.append(font_name)

    except Exception as e:
        print(f"FAILED: {e}")
        failed.append(font_name)

# Write combined CSS
with open(CSS_OUT, 'w', encoding='utf-8') as f:
    f.write("/* Raxay Studio - Offline Google Fonts */\n")
    f.write("\n".join(css_blocks))

print(f"\n✅  Done! CSS written to: {CSS_OUT}")
if failed:
    print(f"⚠️  Failed fonts (will fall back to system): {failed}")
else:
    print("🎉  All fonts downloaded successfully!")
