"""Build docs/index.html (the dashboard, one self-contained page) from results/.

python dashboard/build.py            # write docs/index.html
python dashboard/build.py --stdout   # print it
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data  # noqa: E402


def payload():
    return dict(version=data.version(), primaries=data.primaries(), validation=data.validation(),
                distribution=data.distribution(), limits=data.limits())


def render():
    html = (HERE / "template.html").read_text()
    for k, v in (("__CSS__", (HERE / "style.css").read_text()), ("__APP__", (HERE / "app.js").read_text().replace("</", "<\\/")),
                 ("__DATA__", json.dumps(payload(), separators=(",", ":"), allow_nan=False).replace("</", "<\\/")),
                 ("__REPO__", data.REPO), ("__PAGES__", data.PAGES), ("__VERSION__", data.version())):
        html = html.replace(k, v)
    return html


if __name__ == "__main__":
    if "--stdout" in sys.argv:
        sys.stdout.write(render())
    else:
        out = data.ROOT / "docs" / "index.html"
        out.write_text(render())
        print("wrote", out)
