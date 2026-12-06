"""Build the static catalog, search index and sitemap with the Python standard library."""

from dataclasses import dataclass, field
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from itertools import accumulate
import json
from pathlib import Path, PurePosixPath
import re
from string import Template
from urllib.parse import quote, urljoin


SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
SITE = "https://exp-games.github.io/OldGame-Roms/"
SITE_NAME = "OldGame ROMs"
HOME_SECTION = "01"


def page_path(section):
    return "" if section == HOME_SECTION else f"pages/section-{section}.html"


@dataclass
class Card:
    offset: int
    title: str = ""
    platform: str = ""
    cover: str = ""
    alt: str = ""
    versions: list[str] = field(default_factory=list)


class CardParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.cards = []
        self.label = None
        self.div_depth = 0
        self.line_offsets = list(accumulate(map(len, html.splitlines(keepends=True)), initial=0))
        self.feed(html)
        self.close()
        if self.div_depth != 0:
            raise ValueError("Unbalanced div tags in section")

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        classes = attrs.get("class", "").split()
        if self.div_depth == 0:
            if tag != "div" or "card" not in classes:
                raise ValueError("Only game cards may appear at the top level of a section")
            line, column = self.getpos()
            self.cards.append(Card(self.line_offsets[line - 1] + column))
        if tag == "div":
            self.div_depth += 1

        if tag == "img" and "card-img" in classes:
            self.cards[-1].cover = attrs["src"]
            self.cards[-1].alt = attrs.get("alt", "")
        elif "card-title" in classes:
            self.label = (tag, "title", [])
        elif "list-group-item-success" in classes:
            self.label = (tag, "platform", [])
        elif "data-bs-download" in attrs:
            self.label = (tag, "version", [])

    def handle_data(self, data):
        if self.div_depth == 0 and data.strip():
            raise ValueError("Unexpected text outside a game card")
        if self.label:
            self.label[2].append(data)

    def handle_endtag(self, tag):
        if tag == "div":
            self.div_depth -= 1
        if not self.label or tag != self.label[0]:
            return
        _, kind, parts = self.label
        label = " ".join("".join(parts).split())
        card = self.cards[-1]
        if kind == "title":
            card.title = label
        elif kind == "platform":
            card.platform = label.removeprefix("ROM：").strip()
        else:
            card.versions.append(label)
        self.label = None


@dataclass
class Page:
    section: str
    title: str
    cards: str
    entries: list[dict]
    covers: list[str]

    @property
    def path(self):
        return page_path(self.section)


def read_page(path):
    section = path.stem
    heading, _, html = path.read_text(encoding="utf-8").partition("\n")
    match = re.fullmatch(rf'<h2 id="section-{section}">([^<]+)</h2>', heading)
    if not match:
        raise ValueError(f"Invalid section heading in {path.name}")
    section_title = unescape(match[1])
    catalog_path = page_path(section)
    entries = []
    covers = []
    fragments = []
    anchors = set()
    cursor = 0
    for card in CardParser(html).cards:
        if not card.title or not card.cover:
            raise ValueError(f"Missing card title or cover in {path.name}")
        anchor = "game-" + sha256(f"{card.title}\n{card.cover}".encode()).hexdigest()[:12]
        if anchor in anchors:
            raise ValueError(f"Duplicate card in {path.name}: {card.title}")
        anchors.add(anchor)
        insert = card.offset + len("<div")
        fragments.extend((html[cursor:insert], f' id="{anchor}"'))
        cursor = insert
        cover = card.cover.removeprefix("./")
        covers.append(cover)
        file = PurePosixPath(cover)
        entries.append({
            "title": card.title,
            "section": section_title,
            "platform": card.platform,
            "versions": card.versions,
            "alias": f"{card.alt} {file.parent.name} {file.stem}",
            "url": f"./{catalog_path}#{anchor}",
        })
    if not entries:
        raise ValueError(f"Empty section: {path.name}")
    fragments.append(html[cursor:])
    return Page(section, section_title, "".join(fragments).strip("\n"), entries, covers)


def step_link(page, prefix, direction, label):
    if page is None:
        return f'<span class="section-page-link is-disabled" aria-disabled="true">{label}</span>'
    return f'<a class="section-page-link" href="{prefix}{page.path}" rel="{direction}">{label}</a>'


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def collection_jsonld(title, description, canonical, entries, section):
    site_id = SITE + "#website"
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": site_id, "name": SITE_NAME, "url": SITE,
             "inLanguage": "zh-CN", "publisher": {"@type": "Organization", "name": "EXP-Games"}},
            {"@type": "CollectionPage", "@id": canonical, "url": canonical, "name": title,
             "description": description, "inLanguage": "zh-CN", "isPartOf": {"@id": site_id},
             "mainEntity": {
                 "@type": "ItemList", "numberOfItems": len(entries),
                 "itemListElement": [
                     {"@type": "ListItem", "position": position, "name": entry["title"],
                      "url": urljoin(SITE, entry["url"])}
                     for position, entry in enumerate(entries, 1)
                 ],
             }},
        ],
    }
    if canonical != SITE:
        breadcrumb_id = canonical + "#breadcrumb"
        data["@graph"][1]["breadcrumb"] = {"@id": breadcrumb_id}
        data["@graph"].append({
            "@type": "BreadcrumbList",
            "@id": breadcrumb_id,
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": SITE},
                {"@type": "ListItem", "position": 2, "name": section, "item": canonical},
            ],
        })
    return compact_json(data).replace("<", "\\u003c")


def render_page(template, pages, index):
    page = pages[index]
    home = page.section == HOME_SECTION
    prefix = "./" if home else "../"
    canonical = SITE + page.path
    entries = page.entries
    platforms = " / ".join(dict.fromkeys(entry["platform"] for entry in entries if entry["platform"]))
    hero_meta = " · ".join(label for label in (platforms, f"{len(entries)} 项资源") if label)
    if home:
        title = f"FC 红白机、GBA、NDS 经典游戏 ROM 目录 | {SITE_NAME}"
        description = (
            "按系列查找 FC 红白机、GBA、NDS 等平台的经典游戏 ROM，"
            "查看热血、洛克人、魂斗罗、超级马里奥和口袋妖怪等系列的版本、格式与下载入口。"
        )
        hero_description = "查看口袋妖怪各世代的游戏、图鉴与非官方改版。"
    else:
        category = "其他经典游戏" if page.title == "其他" else page.title
        title = f"{category} ROM 版本与下载 | {SITE_NAME}"
        platform_examples = {}
        for entry in entries:
            for platform in filter(None, entry["platform"].split(" & ")):
                platform_examples.setdefault(platform, entry["title"])
        example_titles = dict.fromkeys([*platform_examples.values(), *(entry["title"] for entry in entries)])
        examples = "、".join(list(example_titles)[:3])
        platform_names = "、".join("FC 红白机" if name == "NES" else name for name in platform_examples)
        platform_summary = f"支持平台包括{platform_names}。" if platform_names else ""
        description = (
            f"{category}目录收录 {len(entries)} 项资源，包括{examples}。"
            f"{platform_summary}可查看各游戏的版本、文件格式与下载入口。"
        )
        hero_description = "日版、美版等标签可用于区分发行版本，也可能指汉化所基于的版本。"
    covers = page.covers[:3]

    category_links = []
    for item in pages:
        current = ' aria-current="page"' if item == page else ""
        category_links.append(
            f'<a class="nav-link-item" href="{prefix}{item.path}" data-section="{item.section}"{current}>'
            f'{escape(item.title.removesuffix("系列"))}</a>'
        )

    previous = pages[index - 1] if index else None
    next_page = pages[index + 1] if index + 1 < len(pages) else None
    artwork = "\n                ".join(
        f'<img class="hero-cover" src="{escape(prefix + cover, quote=True)}" alt="" decoding="async">'
        for cover in covers
    )
    return template.substitute(
        root=prefix,
        title=escape(title),
        description=escape(description),
        canonical=canonical,
        social_image=SITE + quote(page.covers[0]),
        image_alt=escape(f'{entries[0]["title"]}封面'),
        collection_jsonld=collection_jsonld(title, description, canonical, entries, page.title),
        hero_title=escape(page.title),
        hero_meta=escape(hero_meta),
        hero_description=escape(hero_description),
        hero_artwork=artwork,
        artwork_count=len(covers),
        category_links="\n            ".join(category_links),
        section_id=f"section-{page.section}",
        previous=step_link(previous, prefix, "prev", "← 上一分类"),
        next=step_link(next_page, prefix, "next", "下一分类 →"),
        cards=re.sub(r'((?:src|href|data-bs-download)=")\./', rf"\g<1>{prefix}", page.cards),
    )


def main():
    pages = [read_page(path) for path in sorted((SOURCE / "sections").glob("[0-9][0-9].html"))]
    # Keep the catch-all category last without renumbering its existing URL.
    pages.sort(key=lambda page: page.title == "其他")
    if sum(page.section == HOME_SECTION for page in pages) != 1:
        raise ValueError(f"Missing homepage section {HOME_SECTION}.html")
    template = Template((SOURCE / "layout.html").read_text(encoding="utf-8"))
    rendered = [render_page(template, pages, index) for index in range(len(pages))]
    for page, html in zip(pages, rendered):
        target = ROOT / (page.path or "index.html")
        target.parent.mkdir(exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")

    urls = "\n".join(f"  <url><loc>{SITE}{page.path}</loc></url>" for page in pages)
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")
    entries = [entry for page in pages for entry in page.entries]
    (ROOT / "search-index.json").write_text(compact_json(entries) + "\n", encoding="utf-8", newline="\n")
    print(f"Generated {len(pages)} static pages and {len(entries)} search entries.")


if __name__ == "__main__":
    main()
