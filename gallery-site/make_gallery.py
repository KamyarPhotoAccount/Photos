#!/usr/bin/env python3
"""
make_gallery.py  -  Build a permanent, phone-friendly image & video gallery.

HOW TO USE
----------
1. Put the images/videos you want to share into a folder. Subfolders are fine -
   the script walks the whole tree and keeps each file's folder structure as-is.
2. Drop this script into the top-level folder (or point it at that folder).
3. Run it:
       python make_gallery.py
   (or:  python make_gallery.py  "C:/path/to/big-folder")
4. It creates an "index.html" in that top folder. Open it to preview. The gallery
   is split into one labeled section per subfolder.
5. Upload the whole folder - with all its subfolders - to GitHub Pages
   (see the deploy guide) to get a permanent, shareable link.

Supports images (.jpg .png .gif .webp .svg ...) and videos (.mp4 .webm .mov ...).
No installation, no internet, no dependencies - just Python 3.
Links preserve the folder path, e.g.  yoursite.com/vacation/beach.jpg
"""

import sys
import os
import html
import datetime

# Image file types that browsers display natively.
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".bmp", ".svg", ".avif", ".apng", ".ico",
}

# Video file types that browsers play natively.
VIDEO_EXTS = {
    ".mp4", ".webm", ".mov", ".m4v", ".ogv",
}

MEDIA_EXTS = IMAGE_EXTS | VIDEO_EXTS

# ------- Settings you can tweak -------
GALLERY_TITLE = "My Photos"      # Shown at the top of the page and as the browser tab title.
OUTPUT_FILE   = "index.html"     # The page that gets generated.
# --------------------------------------


def find_media(folder):
    """Walk `folder` and all its subfolders for images and videos.

    Returns a list of (relpath, kind) where:
      - relpath is the file's path RELATIVE to `folder`, using forward
        slashes (so it works as a URL and preserves the subfolder it lives in),
        e.g. "vacation/beach.jpg".
      - kind is "image" or "video".
    """
    items = []
    for root, dirs, files in os.walk(folder):
        # Skip hidden folders (e.g. .git) so uploads stay clean.
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        dirs.sort(key=str.lower)
        for name in files:
            if name == OUTPUT_FILE or name.startswith("."):
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext in IMAGE_EXTS:
                kind = "image"
            elif ext in VIDEO_EXTS:
                kind = "video"
            else:
                continue
            rel = os.path.relpath(os.path.join(root, name), folder)
            rel = rel.replace(os.sep, "/")  # URL-style, preserves structure
            items.append((rel, kind))
    # Sort by folder then filename, case-insensitive.
    items.sort(key=lambda t: t[0].lower())
    return items


def build_html(title, media):
    """Return the full HTML document as a string.

    `media` is a list of (filename, kind) where kind is "image" or "video".
    """
    def tile_html(rel, kind):
        url = html.escape(rel, quote=True)       # relative path, e.g. vacation/beach.jpg
        label = html.escape(os.path.splitext(os.path.basename(rel))[0])
        if kind == "video":
            return (
                f'''        <a class="tile" href="{url}" data-full="{url}" data-kind="video" data-name="{url}">
          <video src="{url}#t=0.1" muted playsinline preload="metadata"></video>
          <span class="play" aria-hidden="true"></span>
          <span class="caption">{label}</span>
        </a>'''
            )
        return (
            f'''        <a class="tile" href="{url}" data-full="{url}" data-kind="image" data-name="{url}">
          <img src="{url}" alt="{label}" loading="lazy">
          <span class="caption">{label}</span>
        </a>'''
        )

    # Group media by the subfolder it lives in, preserving discovery order.
    groups = {}          # folder path -> list of (rel, kind)
    for rel, kind in media:
        slash = rel.rfind("/")
        folder_key = rel[:slash] if slash != -1 else ""   # "" == top level
        groups.setdefault(folder_key, []).append((rel, kind))

    # Render one section per folder. Root-level files (if any) come first.
    def section_sort_key(k):
        return (k != "", k.lower())   # "" (root) first, then alphabetical

    sections = []
    for folder_key in sorted(groups, key=section_sort_key):
        entries = groups[folder_key]
        heading = html.escape(folder_key) if folder_key else "Main folder"
        n = len(entries)
        n_label = "1 item" if n == 1 else f"{n} items"
        tiles = "\n".join(tile_html(rel, kind) for rel, kind in entries)
        sections.append(
            f'''    <section class="group">
      <h2 class="group-title">{heading} <span class="group-count">{n_label}</span></h2>
      <div class="grid">
{tiles}
      </div>
    </section>'''
        )

    tiles_html = "\n".join(sections) if sections else \
        '    <p class="empty">No images or videos found in this folder (or its subfolders) yet.</p>'

    count = len(media)
    n_folders = len([k for k in groups if k != ""])
    if n_folders:
        count_label = f"{count} items across {n_folders} folder{'s' if n_folders != 1 else ''}"
    else:
        count_label = "1 item" if count == 1 else f"{count} items"
    built = datetime.date.today().isoformat()
    safe_title = html.escape(title)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title}</title>
<meta name="description" content="A photo gallery.">
<meta property="og:title" content="{safe_title}">
<meta property="og:type" content="website">
<style>
  :root {{ color-scheme: light dark; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: #0e0f12;
    color: #e8e8ea;
    -webkit-font-smoothing: antialiased;
  }}
  header {{
    padding: 28px 20px 18px;
    text-align: center;
    border-bottom: 1px solid #23252b;
    position: sticky; top: 0;
    background: rgba(14,15,18,0.85);
    backdrop-filter: blur(10px);
    z-index: 5;
  }}
  header h1 {{ margin: 0; font-size: 1.5rem; font-weight: 650; letter-spacing: -0.01em; }}
  header .meta {{ margin-top: 6px; font-size: 0.85rem; color: #8a8d96; }}
  main {{ max-width: 1400px; margin: 0 auto; padding: 8px 4px 0; }}
  .group {{ padding: 8px 0 4px; }}
  .group-title {{
    margin: 18px 16px 4px;
    font-size: 1.02rem; font-weight: 620;
    color: #cfd2d8; letter-spacing: -0.01em;
    display: flex; align-items: baseline; gap: 10px;
    border-bottom: 1px solid #23252b; padding-bottom: 10px;
  }}
  .group-count {{ font-size: 0.78rem; font-weight: 400; color: #8a8d96; }}
  .grid {{
    display: grid;
    gap: 10px;
    padding: 14px 16px;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  }}
  .tile {{
    position: relative;
    display: block;
    border-radius: 12px;
    overflow: hidden;
    background: #1a1c22;
    aspect-ratio: 1 / 1;
    text-decoration: none;
    color: inherit;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
  }}
  .tile:hover {{ transform: translateY(-2px); box-shadow: 0 8px 24px rgba(0,0,0,0.45); }}
  .tile img, .tile video {{
    width: 100%; height: 100%;
    object-fit: cover;
    display: block;
  }}
  /* Play badge over video tiles */
  .tile .play {{
    position: absolute; top: 50%; left: 50%;
    transform: translate(-50%, -50%);
    width: 52px; height: 52px;
    border-radius: 50%;
    background: rgba(0,0,0,0.55);
    pointer-events: none;
  }}
  .tile .play::after {{
    content: "";
    position: absolute; top: 50%; left: 54%;
    transform: translate(-50%, -50%);
    border-style: solid;
    border-width: 11px 0 11px 18px;
    border-color: transparent transparent transparent #fff;
  }}
  .caption {{
    position: absolute; left: 0; right: 0; bottom: 0;
    padding: 18px 10px 8px;
    font-size: 0.78rem;
    background: linear-gradient(transparent, rgba(0,0,0,0.72));
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .empty {{ text-align: center; color: #8a8d96; padding: 60px 20px; }}
  footer {{ text-align: center; padding: 26px 16px 40px; color: #666a73; font-size: 0.8rem; }}

  /* Lightbox */
  .lb {{
    position: fixed; inset: 0;
    background: rgba(0,0,0,0.92);
    display: none;
    align-items: center; justify-content: center;
    z-index: 50;
    touch-action: none;
  }}
  .lb.open {{ display: flex; }}
  .lb img {{ max-width: 94vw; max-height: 84vh; border-radius: 6px; }}
  .lb .bar {{
    position: fixed; top: 0; left: 0; right: 0;
    display: flex; justify-content: space-between; align-items: center;
    padding: 14px 18px;
    font-size: 0.9rem; color: #ddd;
    background: linear-gradient(rgba(0,0,0,0.5), transparent);
  }}
  .lb .bar a {{ color: #7fb0ff; text-decoration: none; }}
  .lb button {{
    background: none; border: none; color: #fff;
    font-size: 2rem; line-height: 1; cursor: pointer; padding: 6px 12px;
  }}
  .lb .nav {{
    position: fixed; top: 50%; transform: translateY(-50%);
    font-size: 2.6rem; color: #fff; cursor: pointer;
    padding: 10px 16px; user-select: none; opacity: 0.7;
  }}
  .lb .nav:hover {{ opacity: 1; }}
  .lb .prev {{ left: 4px; }}
  .lb .next {{ right: 4px; }}
  @media (max-width: 520px) {{
    .grid {{ grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 7px; padding: 10px; }}
    .lb .nav {{ font-size: 2rem; }}
  }}
</style>
</head>
<body>
  <header>
    <h1>{safe_title}</h1>
    <div class="meta">{count_label}</div>
  </header>

  <main id="grid">
{tiles_html}
  </main>

  <footer>Built {built}</footer>

  <div class="lb" id="lb" aria-hidden="true">
    <div class="bar">
      <a id="lb-open" href="#" target="_blank" rel="noopener">Open original &#8599;</a>
      <button id="lb-close" aria-label="Close">&times;</button>
    </div>
    <span class="nav prev" id="lb-prev" aria-label="Previous">&#8249;</span>
    <img id="lb-img" src="" alt="">
    <video id="lb-video" src="" controls playsinline style="display:none; max-width:94vw; max-height:84vh; border-radius:6px;"></video>
    <span class="nav next" id="lb-next" aria-label="Next">&#8250;</span>
  </div>

<script>
  var tiles = Array.prototype.slice.call(document.querySelectorAll('.tile'));
  var lb = document.getElementById('lb');
  var lbImg = document.getElementById('lb-img');
  var lbVideo = document.getElementById('lb-video');
  var lbOpen = document.getElementById('lb-open');
  var idx = -1;

  function show(i) {{
    if (i < 0) i = tiles.length - 1;
    if (i >= tiles.length) i = 0;
    idx = i;
    var t = tiles[idx];
    var full = t.getAttribute('data-full');
    var kind = t.getAttribute('data-kind');
    lbVideo.pause();
    if (kind === 'video') {{
      lbImg.style.display = 'none';
      lbImg.src = '';
      lbVideo.style.display = 'block';
      lbVideo.src = full;
      lbVideo.play().catch(function(){{}});
    }} else {{
      lbVideo.style.display = 'none';
      lbVideo.src = '';
      lbImg.style.display = 'block';
      lbImg.src = full;
      lbImg.alt = t.getAttribute('data-name') || '';
    }}
    lbOpen.href = full;
    lb.classList.add('open');
    lb.setAttribute('aria-hidden', 'false');
  }}
  function close() {{
    lb.classList.remove('open');
    lb.setAttribute('aria-hidden','true');
    lbImg.src='';
    lbVideo.pause();
    lbVideo.src='';
  }}

  tiles.forEach(function(t, i) {{
    t.addEventListener('click', function(e) {{ e.preventDefault(); show(i); }});
  }});
  document.getElementById('lb-close').addEventListener('click', close);
  document.getElementById('lb-prev').addEventListener('click', function(e){{ e.stopPropagation(); show(idx-1); }});
  document.getElementById('lb-next').addEventListener('click', function(e){{ e.stopPropagation(); show(idx+1); }});
  lb.addEventListener('click', function(e) {{ if (e.target === lb) close(); }});
  document.addEventListener('keydown', function(e) {{
    if (!lb.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowLeft') show(idx-1);
    else if (e.key === 'ArrowRight') show(idx+1);
  }});

  // Swipe support on touch devices.
  var sx = 0;
  lb.addEventListener('touchstart', function(e){{ sx = e.changedTouches[0].clientX; }}, {{passive:true}});
  lb.addEventListener('touchend', function(e){{
    var dx = e.changedTouches[0].clientX - sx;
    if (Math.abs(dx) > 50) show(idx + (dx < 0 ? 1 : -1));
  }}, {{passive:true}});
</script>
</body>
</html>
"""


def main():
    # Figure out which folder to scan.
    if len(sys.argv) > 1:
        folder = sys.argv[1]
    else:
        folder = os.path.dirname(os.path.abspath(__file__))

    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        print(f"ERROR: not a folder: {folder}")
        sys.exit(1)

    media = find_media(folder)
    doc = build_html(GALLERY_TITLE, media)

    out_path = os.path.join(folder, OUTPUT_FILE)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)

    n_img = sum(1 for _, k in media if k == "image")
    n_vid = sum(1 for _, k in media if k == "video")
    print(f"Gallery built: {out_path}")
    print(f"Included: {n_img} image(s), {n_vid} video(s)")
    if media:
        print("Open that index.html in a browser to preview.")
    else:
        print("No images or videos found - add some media files and run again.")


if __name__ == "__main__":
    main()
