"""Part 2a — Chunking.

Two strategies so you can *measure* the difference in the benchmark:

  fixed    - sliding window of N characters (the naive baseline, provided)
  heading  - one chunk per markdown section, prefixed with a breadcrumb
             "Page title > H2 > H3" so a chunk still makes sense out of context (you write it)

Every chunk is a dict:
    {"id": "graph-nexus-features-pdf-export#3", "slug": ..., "title": ..., "section": ...,
     "breadcrumb": "PDF Export > Dependencies", "text": "PDF Export > Dependencies\n\nNone. ..."}
"""
from __future__ import annotations

import re

from .crawl import load_pages

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE = re.compile(r"^```")


def fixed_chunks(page: dict, size: int = 1200, overlap: int = 200) -> list[dict]:
    """Naive baseline: cut the page body every `size` characters with `overlap`."""
    body = page["markdown"]
    out, start, i = [], 0, 0
    while start < len(body):
        text = body[start:start + size]
        out.append(_chunk(page, i, page["title"], text))
        i += 1
        start += size - overlap
    return out


def heading_chunks(page: dict, max_chars: int = 2000) -> list[dict]:
    """One chunk per section, text prefixed with its breadcrumb.

    Rules:
      * A heading line (`## Foo`) starts a new section. Lines inside ``` code fences are
        never headings (code comments often start with '#').
      * The breadcrumb is the page title followed by the *current* H2/H3/... path, e.g.
        "Combos > Arrangements > Lens". The H1 is the page title, do not repeat it.
      * Skip sections whose body (without the breadcrumb) is empty.
      * If a section is longer than `max_chars`, split it on blank lines into pieces of at
        most ~max_chars, each piece keeping the same breadcrumb.
      * Chunk text = breadcrumb + "\\n\\n" + body. Use _chunk() to build the dict.
    """
    title = page["title"]
    out: list[dict] = []                  # các chunk đã sinh ra (kết quả)
    path: list[tuple[int, str]] = []      # NGĂN XẾP heading: [(2,"Setup"), (3,"Tiles")]
    body: list[str] = []                  # BỘ ĐỆM các dòng của section đang gom
    in_fence = False                      # đang ở trong ``` code fence hay không

    def breadcrumb() -> str:  #ghép title với mọi heading đang trong stack:
        return " > ".join([title] + [text for _, text in path]) # path = [(2,"Setup"), (3,"Tiles")]  →  "Map mode > Setup > Tiles"

    def split_long(text: str) -> list[str]:
        """Group blank-line-separated blocks into pieces of at most ~max_chars."""
        pieces, cur = [], ""
        for block in re.split(r"\n\s*\n", text):    # tách theo dòng trống
            if cur and len(cur) + 2 + len(block) > max_chars:
                pieces.append(cur)                    # chốt mảnh cũ, mở mảnh mới
                cur = block
            else:
                cur = f"{cur}\n\n{block}" if cur else block   # còn chỗ → gộp tiếp
        if cur:
            pieces.append(cur)
        return pieces

    def flush() -> None:   # trái tim của hàm, "chốt sổ" section đang gom
        text = "\n".join(body).strip()
        body.clear()                       # dọn bộ đệm cho section sau
        if not text:                       # rule 3: skip empty sections
            return
        crumb = breadcrumb()               # rule 3: section rỗng → KHÔNG sinh chunk
        for piece in (split_long(text) if len(text) > max_chars else [text]):
            out.append(_chunk(page, len(out), crumb, f"{crumb}\n\n{piece}"))

    for line in page["markdown"].splitlines():
        if _FENCE.match(line.strip()):     # (A) gặp ``` → ĐẢO trạng thái, dòng vẫn vào body
            in_fence = not in_fence
            body.append(line)
            continue
        m = None if in_fence else _HEADING.match(line)    # (B) trong fence → KHÔNG BAO GIỜ là heading
        if not m:
            body.append(line)
            continue                       #     dòng thường → vào body
        flush()                            # (C) gặp heading thật → chốt section cũ TRƯỚC
        level, text = len(m.group(1)), m.group(2).strip()
        while path and path[-1][0] >= level:   # bỏ heading cùng cấp và sâu hơn
            path.pop()
        if level > 1:                      # H1 = title → không push
            path.append((level, text))
    flush()
    return out


def _chunk(page: dict, i: int, breadcrumb: str, text: str) -> dict:
    return {"id": f"{page['slug']}#{i}", "slug": page["slug"], "title": page["title"],
            "section": page.get("section", ""), "breadcrumb": breadcrumb, "text": text}


def build_chunks(strategy: str = "heading", pages: list[dict] | None = None) -> list[dict]:
    pages = pages if pages is not None else load_pages()
    fn = heading_chunks if strategy == "heading" else fixed_chunks
    return [c for p in pages for c in fn(p)]


if __name__ == "__main__":
    for strategy in ("fixed", "heading"):
        chunks = build_chunks(strategy)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{strategy:8s} {len(chunks):5d} chunks, median {sizes[len(sizes) // 2]} chars, max {sizes[-1]}")
    sample = [c for c in build_chunks("heading") if c["slug"].endswith("pdf-export")][:3]
    for c in sample:
        print("\n---", c["id"], "|", c["breadcrumb"], "\n", c["text"][:300])
