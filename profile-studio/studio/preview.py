"""Shows README.md the way GitHub shows it, before anything is online.

The page has four views: computer or phone, dark or light. To open one directly: preview.html#phone-light
"""
import json
import re
import webbrowser

from .readme import LINK

DARK = dict(back="#0d1117", ink="#f0f6fc", link="#4493f8", line="#3d444d", stripe="#151b23", chip="#656c7633")
LIGHT = dict(back="#ffffff", ink="#1f2328", link="#0969da", line="#d1d9e0", stripe="#f6f8fa", chip="#818b981f")


def inline(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(LINK, r'<a href="\2">\1</a>', text)


def html(text):
    """Only the few kinds of Markdown that readme.py writes; everything else is HTML already."""
    out = []
    for block in re.sub(r"<!--.*?-->", "", text, flags=re.S).strip().split("\n\n"):
        lines = block.strip().split("\n")
        if lines[0].startswith("- "):
            out.append("<ul>" + "".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "</ul>")
        elif lines[0].startswith("| "):
            head, _, *body = ([inline(cell.strip()).replace("\\|", "|") for cell in line.strip("| ").split(" | ")] for line in lines)
            out.append("<table><tr>" + "".join(f"<th>{c}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</table>")
        elif lines[0].startswith("<"):
            out.append(block)
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def page(text, dark, folder):
    """One view. The dark setting of the device is replaced by the chosen one."""
    c = DARK if dark else LIGHT
    body = html(text).replace("(prefers-color-scheme: dark)", "all" if dark else "not all")
    return f"""<!doctype html><meta charset="utf-8"><base href="{folder.resolve().as_uri()}/" target="_blank"><style>
body{{margin:0;padding:24px 0;background:{c['back']};color:{c['ink']};font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}}
main{{width:846px;max-width:calc(100% - 82px);margin:auto;word-wrap:break-word}} img{{max-width:100%;vertical-align:middle}} a{{color:{c['link']};text-underline-offset:.2rem}}
table{{display:block;width:max-content;max-width:100%;overflow:auto;border-collapse:collapse;margin:0 0 16px}} td,th{{padding:6px 13px;border:1px solid {c['line']}}}
tr{{border-top:1px solid {c['line']}}} tbody tr:nth-child(2n){{background:{c['stripe']}}} p,details{{margin:0 0 16px}} ul{{padding-left:2em;margin:0 0 16px}} li+li{{margin-top:.25em}}
code,samp{{font:85% ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}} code{{padding:.2em .4em;white-space:break-spaces;background:{c['chip']};border-radius:6px}}
</style><main>{body}</main>"""


SHELL = """<!doctype html><meta charset="utf-8"><title>Preview of my profile</title><style>
body{margin:0;background:#262b33;font:15px system-ui,sans-serif;text-align:center} nav{position:sticky;top:0;padding:10px;background:#262b33;z-index:1}
button{font:inherit;padding:6px 14px;margin:0 4px;border:0;border-radius:6px;background:#3d444d;color:#fff;cursor:pointer} button.on{background:#ffb454;color:#1d1206}
iframe{border:0;display:block;margin:0 auto 24px}</style>
<nav><button id="computer-dark">Computer, dark</button><button id="computer-light">Computer, light</button><button id="phone-dark">Phone, dark</button><button id="phone-light">Phone, light</button></nav>
<iframe></iframe><script>
const pages = %s, frame = document.querySelector("iframe");
function show() {
  const view = document.getElementById(location.hash.slice(1)) ? location.hash.slice(1) : "computer-dark", [device, mode] = view.split("-");
  document.querySelectorAll("button").forEach(b => b.classList.toggle("on", b.id == view));
  frame.style.width = device == "phone" ? "390px" : "1012px"; frame.style.height = "100px"; frame.srcdoc = pages[mode];
}
frame.onload = () => { const fit = () => frame.style.height = frame.contentDocument.documentElement.scrollHeight + "px"; fit(); setTimeout(fit, 400); };
document.querySelectorAll("button").forEach(b => b.onclick = () => location.hash = b.id);
onhashchange = show; show();
</script>"""


def show(text, folder, file):
    """Write the preview next to build.py and open it. Its pictures are the ones in `folder`."""
    pages = {mode: page(text, mode == "dark", folder) for mode in ("dark", "light")}
    file.write_text(SHELL % json.dumps(pages).replace("</", "<\\/"), encoding="utf-8")
    print(f"Preview: {file}")
    webbrowser.open(file.resolve().as_uri())
