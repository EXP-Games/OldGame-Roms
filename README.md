# OldGame-Roms

童年老游戏 ROM 目录，按游戏系列浏览版本、文件格式与下载入口。

## 本地预览

在仓库根目录运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/`。

## 更新目录

- 在 `_site_source/sections/` 中编辑对应分类的 HTML。分类标题之后直接放置游戏卡片，封面与下载路径以仓库根目录为基准，使用 `./roms/…`。
- 通用模板在 `_site_source/layout.html`，页面样式和交互在 `docs/css/` 与 `docs/js/`。
- 使用 Python 3.10 或更高版本运行 `python _site_source/build.py`。提交源文件时一并提交生成的 `index.html`、`pages/`、`search-index.json` 和 `sitemap.xml`。

首页默认展示口袋妖怪系列。点击游戏卡片中的「查看详情」可打开 Pokemon-Roms。旧的首页 `#section-XX` 链接仍可访问对应分类。
