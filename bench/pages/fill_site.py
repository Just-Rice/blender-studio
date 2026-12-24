"""Put the benchmark numbers in site_values.json into site_template.html and write the project page.

    uv run python bench/pages/fill_site.py docs

build.py writes site_values.json from raw runs and then calls this. Run it by hand after editing the template;
it needs no raw runs.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent


def tally(wins):
    order = [("studio", "Blender Studio"), ("plain", "plain Blender"), ("tie", "tie")]
    words = f"{wins['studio']} for Blender Studio, {wins['plain']} for plain Blender, {wins['tie']} ties"
    marks = "".join(f"<i class='{key}'></i>" * wins[key] for key, _ in order)
    return f"<div class='tally' role='img' aria-label='{words}'>{marks}</div>"


def verdict(studio, plain):
    gain = studio - plain
    if gain < -0.3:
        return "Better without the tools."
    if gain < 0.3:
        return "About level. It is already good at this."
    return "The biggest jump." if gain > 2 else "A clear lift."


def model_bars(models):
    out = ""
    for m in models:
        out += (f"<li><b>{m['name'].replace('Claude ', '')}</b><div class='bars'>"
                f"<span class='bar studio' style='width:{m['studio'] * 10:.0f}%'></span><span>{m['studio']:.1f} with the tools</span>"
                f"<span class='bar plain' style='width:{m['plain'] * 10:.0f}%'></span><span>{m['plain']:.1f} plain Blender</span>"
                f"</div><p>{verdict(m['studio'], m['plain'])}</p></li>")
    return out


def fill(site_docs):
    values = json.loads((HERE / "site_values.json").read_text(encoding="utf-8"))
    wins = values.pop("wins")
    values |= {"wins": str(wins["studio"]), "pairs": str(sum(wins.values())), "plain_wins": str(wins["plain"]),
               "ties": str(wins["tie"]), "tally": tally(wins), "model_bars": model_bars(values.pop("models"))}
    site = (HERE / "site_template.html").read_text(encoding="utf-8")
    for key, value in values.items():
        mark = "{{" + key.upper() + "}}"
        assert mark in site, mark
        site = site.replace(mark, value)
    assert "{{" not in site
    (Path(site_docs) / "index.html").write_text(site, encoding="utf-8")
    return site


if __name__ == "__main__":
    fill(sys.argv[1])
