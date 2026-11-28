"""Improved 14-point Slopstrap forensic analyzer for HTML, JSX/TSX, CSS, Markdown, and copy."""

from __future__ import annotations

import math
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from bs4 import BeautifulSoup

from spec import CATEGORIES, ELEMENTS_BY_ID, SLOP_ELEMENTS, classify_tier

_MAX_MATCHES_PER_RULE = 40
_MAX_EVIDENCE_STORED = 20

_JSX_CLASS_CALL_RE = re.compile(
    r"""className\s*=\s*(?:\{[^}]*\}|"[^"]*"|'[^']*')""",
    re.DOTALL,
)
_LOOKS_LIKE_MARKUP_RE = re.compile(r"<[a-zA-Z][\s\S]*>", re.MULTILINE)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm_snippet(text: str, max_len: int = 110) -> str:
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1] + "…"


def _line_for_offset(text: str, offset: int) -> int:
    if offset <= 0:
        return 1
    return text.count("\n", 0, offset) + 1


def _find_line_for_snippet(lines: List[str], needle: str) -> Optional[int]:
    probe = needle.strip()
    if not probe:
        return None
    short = probe[:40].lower()
    for idx, line in enumerate(lines, start=1):
        if short in line.lower():
            return idx
    return None


class _Bucket:
    __slots__ = ("count", "evidence", "hits", "seen")

    def __init__(self) -> None:
        self.count = 0
        self.evidence: List[str] = []
        self.hits: List[Dict[str, Any]] = []
        self.seen: Set[str] = set()

    def add(self, label: str, *, line: Optional[int] = None, signal: str = "") -> None:
        norm = _norm_snippet(label, 115)
        if not norm:
            return
        self.count += 1
        key = norm.lower()
        if key not in self.seen:
            self.seen.add(key)
            if len(self.evidence) < _MAX_EVIDENCE_STORED:
                self.evidence.append(norm)
                self.hits.append(
                    {
                        "line": line,
                        "signal": signal or "heuristic",
                        "snippet": norm,
                    }
                )


def _run_regex(
    text: str,
    pattern: str,
    bucket: _Bucket,
    prefix: str,
    *,
    flags: int = re.IGNORECASE,
    line_source: Optional[str] = None,
    lines_cache: Optional[List[str]] = None,
) -> None:
    if not text:
        return
    cre = re.compile(pattern, flags)
    for idx, match in enumerate(cre.finditer(text)):
        if idx >= _MAX_MATCHES_PER_RULE:
            break
        raw = match.group(0)
        if not raw.strip():
            continue
        line_no: Optional[int] = None
        if line_source is not None and line_source is text:
            line_no = _line_for_offset(text, match.start())
        elif lines_cache is not None:
            line_no = _find_line_for_snippet(lines_cache, raw)
        bucket.add(f"{prefix}: {raw}" if prefix else raw, line=line_no, signal=prefix)


def _extract_dom_and_plain_text(raw_text: str) -> Tuple[Optional[BeautifulSoup], str]:
    if not _LOOKS_LIKE_MARKUP_RE.search(raw_text):
        return None, raw_text
    try:
        soup = BeautifulSoup(raw_text, "lxml")
    except Exception:
        try:
            soup = BeautifulSoup(raw_text, "html.parser")
        except Exception:
            return None, raw_text

    clone = BeautifulSoup(str(soup), "html.parser")
    for tag in clone.find_all(["script", "style", "noscript", "template"]):
        tag.decompose()
    plain = clone.get_text(" ", strip=False)
    return soup, plain or raw_text


def _attr_class_str(tag: Any) -> str:
    cls_val = tag.get("class")
    parts: List[str] = []
    if isinstance(cls_val, list):
        parts.extend(str(c) for c in cls_val)
    elif isinstance(cls_val, str):
        parts.append(cls_val)
    cn_val = tag.get("classname")
    if isinstance(cn_val, list):
        parts.extend(str(c) for c in cn_val)
    elif isinstance(cn_val, str):
        parts.append(cn_val)
    return " ".join(parts).strip()


def _detect_static(raw_text: str) -> Tuple[Dict[int, _Bucket], List[str], int]:
    t0 = time.perf_counter()
    buckets: Dict[int, _Bucket] = {el["id"]: _Bucket() for el in SLOP_ELEMENTS}
    bonus_notes: List[str] = []

    text = str(raw_text or "")
    if not text.strip():
        return buckets, bonus_notes, 0

    lines = text.splitlines()
    soup, plain_text = _extract_dom_and_plain_text(text)

    # Expand JSX className={...} strings into a searchable token view too
    jsx_classes = " ".join(_JSX_CLASS_CALL_RE.findall(text))
    code_surface = text if not jsx_classes else f"{text}\n{jsx_classes}"

    # --- 01. Blinking Status Indicators ---
    _run_regex(code_surface, r"\bslop-(?:status|dot(?:-[\w-]+)?)\b", buckets[1], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\banimate-ping\b", buckets[1], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\b(?:status-dot|pulse-dot|live-dot|ping-dot)\b", buckets[1], "Class", line_source=text, lines_cache=lines)
    _run_regex(
        code_surface,
        r"\banimate-pulse\b(?=(?:[^>\n\"']{0,80}(?:rounded-full|h-[1-3]|w-[1-3]|dot|status|live)))",
        buckets[1],
        "Pulse dot",
        line_source=text,
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\b(?:All Systems Operational|AI Engine Active|Quantum Synced|Thinking Really Hard|0 Real Incidents|RGB Overclocked|Systems Online)\b",
        buckets[1],
        "Copy",
        lines_cache=lines,
    )
    if soup is not None:
        for node in soup.find_all(class_=re.compile(r"animate-(?:pulse|ping)", re.I)):
            cls = _attr_class_str(node)
            if re.search(r"\brounded-full\b", cls) and not re.search(r"\banimate-ping\b", cls):
                buckets[1].add(
                    f"DOM pulsing dot: {cls[:65]}",
                    line=_find_line_for_snippet(lines, cls[:32]),
                    signal="DOM",
                )

    # --- 02. Fat Left Borders ---
    _run_regex(code_surface, r"\bslop-border-l(?:-[\w-]+)?\b", buckets[2], "Class", line_source=text, lines_cache=lines)
    _run_regex(
        code_surface,
        r"\bborder-[ls]-(?:[48]|\[(?:[3-9]|[1-9]\d)px\])\b",
        buckets[2],
        "Tailwind",
        line_source=text,
        lines_cache=lines,
    )
    _run_regex(
        text,
        r"border-left(?:-width)?\s*:\s*(?:[3-9]|[1-9]\d)px[^;\n\"'}]*",
        buckets[2],
        "CSS",
        line_source=text,
    )
    _run_regex(
        text,
        r"border-left\s*:[^;\n\"'}]*(?:linear-gradient|conic-gradient)",
        buckets[2],
        "Gradient border",
        line_source=text,
    )
    _run_regex(
        code_surface,
        r"inset\s+(?:[3-9]|[1-9]\d)px\s+0|shadow-\[inset_(?:[3-9]|[1-9]\d)px_0",
        buckets[2],
        "Inset stripe",
        line_source=text,
        lines_cache=lines,
    )

    # --- 03. Shiny Buttons ---
    _run_regex(code_surface, r"\bslop-btn(?:-[\w-]+)?\b", buckets[3], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\b(?:shimmer|sheen|conic-beam|glow-btn|btn-glow|animate-shimmer)\b", buckets[3], "Effect", line_source=text, lines_cache=lines)
    _run_regex(
        plain_text,
        r"\b(?:Generate with AI|Conic Rainbow Beam|Book a Demo|Start Building Free|Join the Waitlist|Deploy in Seconds)\b",
        buckets[3],
        "CTA Copy",
        lines_cache=lines,
    )
    if soup is not None:
        cta_nodes = soup.find_all(["button", "a"]) + soup.find_all(attrs={"role": "button"})
        seen_cta_ids: Set[int] = set()
        for el in cta_nodes:
            if id(el) in seen_cta_ids:
                continue
            seen_cta_ids.add(id(el))
            cls = _attr_class_str(el)
            style = str(el.get("style") or "")
            label = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
            line_no = getattr(el, "sourceline", None) or _find_line_for_snippet(lines, label[:30] or cls[:30])
            if re.search(r"bg-(?:gradient|linear)-to-|linear-gradient|conic-gradient", f"{cls} {style}", re.I):
                buckets[3].add(f'Gradient CTA: "{_norm_snippet(label or cls, 52)}"', line=line_no, signal="CTA")
            elif re.search(r"shadow-(?:purple|indigo|fuchsia|cyan|pink|violet)", cls, re.I):
                buckets[3].add(f'Glowing CTA shadow: "{_norm_snippet(label or cls, 52)}"', line=line_no, signal="CTA")
            if re.search(r"[✨🚀⚡]", label) and len(label) <= 64:
                buckets[3].add(f'Emoji CTA: "{_norm_snippet(label, 52)}"', line=line_no, signal="CTA")
    else:
        _run_regex(
            text,
            r"(?:✨|🚀|⚡)\s*(?:Generate|Launch|Try|Start|Get Started|Book|Deploy)[^\n.!]{0,36}",
            buckets[3],
            "Emoji CTA",
            line_source=text,
        )

    # --- 04. Eyebrow Pills & Micro-Badges ---
    _run_regex(code_surface, r"\bslop-(?:pill|badge(?:-[\w-]+)?)\b", buckets[4], "Class", line_source=text, lines_cache=lines)
    _run_regex(
        plain_text,
        r"\b(?:Introducing v\d[\d.]*|MOST POPULAR|AI-POWERED|AI-NATIVE|EARLY ACCESS|10X FASTER|SOC2(?:\s+TYPE\s+[I∞\d]+)?|AGENTIC WORKFLOWS|POWERED BY AI)\b",
        buckets[4],
        "Badge copy",
        lines_cache=lines,
    )
    if soup is not None:
        for el in soup.find_all(["span", "div", "a", "p"]):
            if el.name == "button" or el.get("role") == "button":
                continue
            cls = _attr_class_str(el)
            if re.search(r"\b(?:button|btn)\b", cls, re.I):
                continue
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
            if not txt or len(txt) > 75 or len(el.find_all(recursive=False)) > 2:
                continue
            if re.search(r"\brounded-full\b", cls) and re.search(
                r"\b(?:text-xs|text-\[1[01]px\]|uppercase|tracking-wider|px-[234]|badge|pill)\b", cls
            ):
                line_no = getattr(el, "sourceline", None) or _find_line_for_snippet(lines, txt[:32])
                buckets[4].add(f'Rounded pill: "{_norm_snippet(txt, 54)}"', line=line_no, signal="DOM")
    else:
        _run_regex(plain_text, r"\b(?:BETA|NEW|VERIFIED|AI-POWERED)\b", buckets[4], "Micro-badge", flags=0, lines_cache=lines)

    # --- 05. Gradient Typography (plus Tailwind indigo/void detection) ---
    _run_regex(code_surface, r"\bslop-text-gradient(?:-hot|-animated)?\b", buckets[5], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\bbg-clip-text\b", buckets[5], "Tailwind", line_source=text, lines_cache=lines)
    _run_regex(text, r"(?:-webkit-)?background-clip\s*:\s*text", buckets[5], "CSS", line_source=text)
    _run_regex(text, r"-webkit-text-fill-color\s*:\s*transparent", buckets[5], "CSS", line_source=text)
    if buckets[5].count > 0:
        _run_regex(code_surface, r"\btext-(?:slate|zinc|neutral|gray)-400\b", buckets[5], "Washed-out companion copy", line_source=text, lines_cache=lines)

    # Bonus: detect classic #030712 + #6366f1 / #a855f7 Slopstrap dark-void palette
    has_void = bool(re.search(r"#030712\b|\bbg-(?:slate|gray|zinc)-950\b", code_surface, re.I))
    has_indigo_purple = bool(re.search(r"#6366f1\b|#a855f7\b|\bfrom-(?:indigo|purple|fuchsia)-(?:400|500|600)\b", code_surface, re.I))
    if has_void and has_indigo_purple:
        bonus_notes.append("Tailwind default void+indigo/purple palette (#030712 / slate-950 + #6366f1 / #a855f7)")

    # --- 06. One Arbitrary Italic Serif Word ---
    _run_regex(code_surface, r"\bslop-serif-emphasis\b", buckets[6], "Class", line_source=text, lines_cache=lines)
    if soup is not None:
        headings = soup.find_all(["h1", "h2", "h3"]) + soup.find_all(class_=re.compile(r"\b(?:hero-title|display-title)\b", re.I))
        for h in headings:
            full_words = [w for w in re.split(r"\s+", h.get_text(" ", strip=True)) if w]
            if len(full_words) < 2:
                continue
            for child in h.find_all(["em", "i", "span"]):
                cls = _attr_class_str(child)
                st = str(child.get("style") or "")
                c_text = re.sub(r"\s+", " ", child.get_text(" ", strip=True))
                c_words = [w for w in re.split(r"\s+", c_text) if w]
                if 1 <= len(c_words) <= 3 and len(c_words) < len(full_words):
                    has_serif_or_italic = (
                        child.name in {"em", "i"}
                        or bool(re.search(r"\b(?:font-serif|italic|slop-serif)\b", cls, re.I))
                        or bool(re.search(r"font-family\s*:[^;]*(?:serif|Georgia|Playfair|Instrument|Fraunces)", st, re.I))
                        or bool(re.search(r"font-style\s*:\s*italic", st, re.I))
                    )
                    if has_serif_or_italic:
                        line_no = getattr(child, "sourceline", None) or _find_line_for_snippet(lines, c_text)
                        buckets[6].add(f'{h.name.upper()} italic/serif word: "{c_text}"', line=line_no, signal="DOM")
    else:
        _run_regex(
            code_surface,
            r"\bfont-serif\b[^\"'>\n]{0,30}\bitalic\b|\bitalic\b[^\"'>\n]{0,30}\bfont-serif\b",
            buckets[6],
            "Class combo",
            line_source=text,
            lines_cache=lines,
        )

    # --- 07. Handwritten Marker Underlines ---
    _run_regex(code_surface, r"\bslop-underline(?:-[\w-]+)?\b", buckets[7], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\b(?:decoration-wavy|marker-underline|squiggle-underline|hand-underline)\b", buckets[7], "Class", line_source=text, lines_cache=lines)
    _run_regex(text, r"text-decoration-style\s*:\s*wavy", buckets[7], "CSS", line_source=text)
    _run_regex(text, r"mask-image\s*:\s*url\([^)]*(?:squiggle|underline|wave|marker)", buckets[7], "CSS mask underline", line_source=text)
    if soup is not None:
        for svg in soup.select("h1 svg, h2 svg, h3 svg, p svg, span svg"):
            path = svg.find("path")
            if not path:
                continue
            d_attr = str(path.get("d") or "")
            vb_raw = str(svg.get("viewbox") or svg.get("viewBox") or "")
            vb = []
            for tok in re.split(r"[\s,]+", vb_raw.strip()):
                if tok:
                    try:
                        vb.append(float(tok))
                    except ValueError:
                        vb = []
                        break
            is_wide_flat = len(vb) == 4 and vb[2] > 0 and vb[3] > 0 and (vb[2] / vb[3]) >= 3.5
            parent_cls = _attr_class_str(svg.parent) if svg.parent else ""
            if re.search(r"[QCS]", d_attr, re.I) and (
                is_wide_flat or re.search(r"underline|swoop|squiggle|marker", parent_cls, re.I)
            ):
                line_no = getattr(svg, "sourceline", None) or _find_line_for_snippet(lines, d_attr[:24])
                buckets[7].add(f'Inline SVG swoop underline: d="{_norm_snippet(d_attr, 44)}"', line=line_no, signal="SVG")

    # --- 08. Frosted Cards, Nested Glass, Ambient Blur Orbs & Conic Beams ---
    _run_regex(code_surface, r"\bslop-card(?:-(?:beam|nested))?\b", buckets[8], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\bbackdrop-blur(?:-[\w\[\]]+)?\b", buckets[8], "Tailwind", line_source=text, lines_cache=lines)
    _run_regex(text, r"(?:-webkit-)?backdrop-filter\s*:\s*blur\([^)]+\)", buckets[8], "CSS", line_source=text)
    _run_regex(code_surface, r"\b(?:glassmorphism|glass-card|border-beam|spotlight-card|slop-orb(?:-[\w-]+)?)\b", buckets[8], "Class", line_source=text, lines_cache=lines)
    _run_regex(text, r"filter\s*:\s*blur\((?:7\d|8\d|9\d|[12]\d{2})px\)", buckets[8], "Ambient orb blur", line_source=text)
    _run_regex(text, r"@property\s+--[\w-]*angle\b", buckets[8], "Conic beam @property", line_source=text)

    if soup is not None:
        nested_found = 0
        for node in soup.find_all(True):
            cls = _attr_class_str(node)
            is_card = bool(
                re.search(r"\bslop-card\b|\bbackdrop-blur", cls)
                or (re.search(r"\brounded-(?:lg|xl|2xl|3xl)\b", cls) and re.search(r"\bborder\b", cls))
            )
            if not is_card:
                continue
            parent = node.parent
            while parent is not None and getattr(parent, "name", None):
                pcls = _attr_class_str(parent)
                p_is_card = bool(
                    re.search(r"\bslop-card\b|\bbackdrop-blur", pcls)
                    or (re.search(r"\brounded-(?:lg|xl|2xl|3xl)\b", pcls) and re.search(r"\bborder\b", pcls))
                )
                if p_is_card:
                    nested_found += 1
                    if nested_found <= 4:
                        line_no = getattr(node, "sourceline", None) or _find_line_for_snippet(lines, cls[:30])
                        buckets[8].add("Nested card-in-card structure detected", line=line_no, signal="DOM")
                    break
                parent = parent.parent

    # --- 09. Alerts & Callouts ---
    _run_regex(code_surface, r"\bslop-alert\b", buckets[9], "Class", line_source=text, lines_cache=lines)
    _run_regex(
        plain_text,
        r"(?:[✨🚀⚡💡🚨🤖]\s*)?(?:AI Insight|Pro Tip|Deployment Ready|Agentic Note)\s*:",
        buckets[9],
        "Callout copy",
        lines_cache=lines,
    )
    if soup is not None:
        for el in soup.find_all(True):
            cls = _attr_class_str(el)
            if el.get("role") == "alert" or re.search(r"callout|alert", cls, re.I):
                txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
                if re.search(r"[✨🚀⚡💡🚨🤖]", txt) or re.search(r"\b(?:AI Insight|Pro Tip|Deployment Ready|Note:)\b", txt, re.I):
                    line_no = getattr(el, "sourceline", None) or _find_line_for_snippet(lines, txt[:32])
                    buckets[9].add(f'Callout box: "{_norm_snippet(txt, 64)}"', line=line_no, signal="DOM")

    # --- 10. Bento Grid ---
    _run_regex(code_surface, r"\bslop-(?:bento|grid-3)(?:-\d+)?\b", buckets[10], "Class", line_source=text, lines_cache=lines)
    _run_regex(code_surface, r"\bbento(?:-(?:grid|tile|card|box))?\b", buckets[10], "Class", line_source=text, lines_cache=lines)
    has_grid12 = bool(re.search(r"\bgrid-cols-12\b|grid-template-columns\s*:\s*repeat\(\s*12", code_surface, re.I))
    asym_spans = re.findall(r"\b(?:sm:|md:|lg:|xl:)?col-span-(?:[578]|4)\b", code_surface)
    if has_grid12 and len(asym_spans) >= 2:
        buckets[10].add(
            f"12-col asymmetrical Bento grid ({', '.join(asym_spans[:4])})",
            line=_find_line_for_snippet(lines, "grid-cols-12") or _find_line_for_snippet(lines, asym_spans[0]),
            signal="Grid",
        )
    elif re.search(r"\b(?:sm:|md:|lg:)?col-span-7\b", code_surface) and re.search(r"\b(?:sm:|md:|lg:)?col-span-5\b", code_surface):
        buckets[10].add("7/5 Bento column split", line=_find_line_for_snippet(lines, "col-span-7"), signal="Grid")
    elif re.search(r"\b(?:sm:|md:|lg:)?col-span-8\b", code_surface) and re.search(r"\b(?:sm:|md:|lg:)?col-span-4\b", code_surface):
        buckets[10].add("8/4 Bento column split", line=_find_line_for_snippet(lines, "col-span-8"), signal="Grid")

    # --- 11. Arbitrary Stat Counters ---
    _run_regex(code_surface, r"\bslop-stat-card\b|\bdata-slop-count\b|\bdata-count\s*=", buckets[11], "Attr/Class", line_source=text, lines_cache=lines)
    _run_regex(plain_text, r"\b99\.9\d?%\b", buckets[11], "Vanity uptime", flags=0, lines_cache=lines)
    _run_regex(plain_text, r"▲\s*\+?\d+(?:\.\d+)?%\s*(?:YoY|MoM|QoQ)?", buckets[11], "Growth delta", lines_cache=lines)
    _run_regex(plain_text, r"\+\d{2,4}%\s*(?:YoY|MoM|QoQ)", buckets[11], "Growth delta", lines_cache=lines)
    _run_regex(
        plain_text,
        r"\b\d+(?:\.\d+)?[MK]\+\s*(?:users|teams|queries|events|requests|developers|customers)?",
        buckets[11],
        "Scale counter",
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\b(?:10x|100x)\s+(?:faster|throughput|productivity|velocity|roi|synergy)",
        buckets[11],
        "Multiplier KPI",
        lines_cache=lines,
    )
    _run_regex(plain_text, r"\b0ms\s+cold\s+start\b|<\s*10ms\s+latency\b", buckets[11], "Vanity latency", lines_cache=lines)

    # --- 12. Infinite Startup Logo Marquee ---
    _run_regex(
        code_surface,
        r"\bdata-slop-marquee\b|\bslop-marquee\b|\banimate-marquee\b|\blogo-marquee\b|\bmarquee\b",
        buckets[12],
        "Marquee token",
        line_source=text,
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\bTrusted by (?:innovative teams|leading companies|modern teams|world's leading|top engineering teams)\b",
        buckets[12],
        "Logo cloud header",
        lines_cache=lines,
    )
    hype_logos = [
        "OpenAI", "Anthropic", "Vercel", "Stripe", "Y Combinator",
        "Supabase", "Linear", "Figma", "Framer", "GitHub", "Raycast",
        "Cursor", "Replit", "Hugging Face", "Perplexity",
    ]
    found_logos = [logo for logo in hype_logos if re.search(rf"\b{re.escape(logo)}\b", plain_text, re.I)]
    if len(found_logos) >= 3:
        buckets[12].add(
            f"Startup logo cluster ({len(found_logos)}): {', '.join(found_logos)}",
            line=_find_line_for_snippet(lines, found_logos[0]),
            signal="Logos",
        )

    # --- 13. Auto-Generated Fake Testimonials ---
    _run_regex(code_surface, r"\bdata-slop-testimonials\b|\bslop-testimonial\b", buckets[13], "Attr/Class", line_source=text, lines_cache=lines)
    _run_regex(plain_text, r"★★★★★", buckets[13], "5-star block", flags=0, lines_cache=lines)
    _run_regex(plain_text, r"✓\s*Verified(?:\s+Human)?", buckets[13], "Verified badge", lines_cache=lines)
    _run_regex(
        plain_text,
        r"\b(?:Sarah Chen|Marcus Vance|Elena Rostova|Alex Rivera|Liam Thorne|Priya Patel|Maya Patel|Jordan Lee|NexusAI|QuantumScale|ApexFlow)\b",
        buckets[13],
        "LLM Persona",
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\b(?:accelerated our velocity|10x synergy|game-changing|moving the needle|reducing pain points|measurable ROI from day one|do more with less|VP of Product at|Head of Growth at|can't imagine going back)\b",
        buckets[13],
        "Cliche quote",
        lines_cache=lines,
    )

    # --- 14. Extraneous Body Copy That Almost Makes Sense ---
    _run_regex(code_surface, r"\bdata-slop-prose\b|\bslop-prose\b", buckets[14], "Attr/Class", line_source=text, lines_cache=lines)
    _run_regex(
        plain_text,
        r"(?:it['’]s|it is|isn['’]t|aren['’]t|don['’]t|doesn['’]t)\s+not just\s+[^.!?\n]{2,65}[—–-]\s*(?:it['’]s|it is|we|they|our)",
        buckets[14],
        "Contrastive LLM tell",
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\bnot just\s+[^.!?\n]{2,55}[—–]\s*(?:it['’]s|it is|we)\b",
        buckets[14],
        "Not-just-X-it-is-Y",
        lines_cache=lines,
    )
    _run_regex(
        plain_text,
        r"\bmore than just\s+[^.!?\n]{2,55}[—–;]\s*(?:it['’]s|it is|we)\b",
        buckets[14],
        "More-than-just tell",
        lines_cache=lines,
    )

    words = re.findall(r"\b\w+\b", plain_text)
    word_count = max(1, len(words))
    em_dashes = plain_text.count("—")
    em_per_100w = (em_dashes / word_count) * 100.0
    # Density-aware em-dash detector: avoids penalizing long human essays unless truly dense
    if (em_dashes >= 3 and em_per_100w >= 3.2) or (em_dashes >= 2 and word_count <= 70):
        buckets[14].add(
            f'High em-dash density ({em_dashes} "—" in {word_count} words; {em_per_100w:.1f}/100w)',
            line=_find_line_for_snippet(lines, "—"),
            signal="Density",
        )

    buzzwords = [
        "rapidly evolving", "operational landscape", "living tapestry", "tapestry",
        "frictionless", "paradigm shift", "delightful", "holistic", "seamless",
        "seamlessly", "at scale", "effortlessly", "orchestrate", "supercharge",
        "next-generation", "load-bearing accelerant", "quietly converge",
        "unprecedented velocity", "delve", "testament to", "game-changer",
        "democratize", "unleash", "without compromise", "in today's fast-paced",
    ]
    found_buzz = [bw for bw in buzzwords if re.search(rf"\b{re.escape(bw)}\b", plain_text, re.I)]
    if len(found_buzz) >= 2 or (len(found_buzz) == 1 and buckets[14].count > 0):
        for bw in found_buzz:
            buckets[14].add(f'Slop vocabulary: "{bw}"', line=_find_line_for_snippet(lines, bw), signal="Lexicon")

    # Additional Loom-legacy CSS checks surfaced in bonus notes
    if re.search(r"body::after\s*\{[^}]*repeating-linear-gradient|--scanline-opacity\s*:", text, re.I | re.DOTALL):
        bonus_notes.append("Permanent CRT scanline overlay (body::after repeating-linear-gradient)")
    if re.search(r"border-image\s*:\s*(?:var\(--gradient-border\)|linear-gradient)", text, re.I):
        bonus_notes.append("Square-clipping CSS border-image gradient on containers")

    duration_ms = max(1, round((time.perf_counter() - t0) * 1000))
    return buckets, bonus_notes, duration_ms


def build_report(
    buckets: Dict[int, _Bucket],
    *,
    source_mode: str = "static",
    kind: str = "auto",
    target: str = "Direct Input",
    duration_ms: int = 0,
    bonus_notes: Optional[List[str]] = None,
    live_meta: Optional[Dict[str, Any]] = None,
    raw_content: str = "",
) -> Dict[str, Any]:
    detected_count = 0
    total_instances = 0
    elements_out: Dict[str, Any] = {}
    fixes: List[Dict[str, str]] = []

    for el in SLOP_ELEMENTS:
        b = buckets[el["id"]]
        cnt = int(b.count)
        detected = cnt > 0
        if detected:
            detected_count += 1
            fixes.append(
                {
                    "code": el["code"],
                    "name": el["name"],
                    "count": str(cnt),
                    "fix": el["fix"],
                }
            )
        total_instances += cnt
        elements_out[el["code"]] = {
            "id": el["id"],
            "code": el["code"],
            "name": el["name"],
            "tag": el["tag"],
            "category": el["category"],
            "categoryLabel": el["categoryLabel"],
            "detected": detected,
            "count": cnt,
            "manualOverride": False,
            "evidence": b.evidence,
            "hits": b.hits,
            "fix": el["fix"],
        }

    index = 0
    if detected_count > 0:
        coverage_score = (detected_count / 14.0) * 78.0
        intensity_score = min(22, round(math.log2(1 + total_instances) * 4.4))
        index = min(100, round(coverage_score + intensity_score))
        if detected_count == 14 and total_instances >= 16:
            index = 100

    tier = classify_tier(detected_count)
    cat_stats = []
    for cat in CATEGORIES:
        hits = 0
        instances = 0
        for el_id in cat["elements"]:
            code = f"{el_id:02d}"
            c = elements_out[code]["count"]
            if c > 0:
                hits += 1
            instances += c
        cat_stats.append(
            {
                "id": cat["id"],
                "name": cat["name"],
                "short": cat["short"],
                "elements": cat["elements"],
                "detected": hits,
                "max": len(cat["elements"]),
                "percent": round((hits / len(cat["elements"])) * 100),
                "instances": instances,
            }
        )

    return {
        "tool": "EXO Slopbench",
        "spec": "https://slopstrap.mikelacher.com/",
        "generatedAt": _utc_now(),
        "sourceMode": source_mode,
        "kind": kind,
        "target": target,
        "durationMs": duration_ms,
        "inputStats": {
            "chars": len(raw_content),
            "lines": len(raw_content.splitlines()) if raw_content else 0,
        },
        "liveMeta": live_meta,
        "summary": {
            "elementsDetected": detected_count,
            "totalElements": 14,
            "coveragePercent": round((detected_count / 14.0) * 100.0, 1),
            "slopstrapIndex": index,
            "totalInstances": total_instances,
            "avgPerHit": round(total_instances / detected_count, 1) if detected_count else 0.0,
            "tier": tier["label"],
            "tierCls": tier["cls"],
            "verdict": tier["verdict"],
            "clean": detected_count == 0,
        },
        "categories": cat_stats,
        "elements": elements_out,
        "bonusDiagnostics": bonus_notes or [],
        "refactorPlan": fixes,
    }


def analyze_content(
    content: str,
    *,
    kind: str = "auto",
    target: str = "Direct Input",
) -> Dict[str, Any]:
    """Run static + DOM analysis on HTML, JSX/TSX, CSS, Markdown, or copy."""
    buckets, bonus_notes, duration_ms = _detect_static(content)
    return build_report(
        buckets,
        source_mode="static",
        kind=kind,
        target=target,
        duration_ms=duration_ms,
        bonus_notes=bonus_notes,
        raw_content=content,
    )


def merge_browser_and_static(
    browser_elements: Dict[str, Dict[str, Any]],
    *,
    rendered_html: str = "",
    visible_text: str = "",
    url: str = "",
    title: str = "",
    duration_ms: int = 0,
) -> Dict[str, Any]:
    """Merge live Chromium computed-style findings with static HTML/copy inspection."""
    buckets, bonus_notes, _ = _detect_static(rendered_html or visible_text)
    for el in SLOP_ELEMENTS:
        key_str = str(el["id"])
        item = browser_elements.get(key_str) or browser_elements.get(el["code"]) or {}
        ev_list = item.get("evidence") or []
        cnt = int(item.get("count") or 0)
        b = buckets[el["id"]]
        for ev in ev_list:
            b.add(f"[Computed] {ev}", signal="ComputedStyle")
        if cnt > len(ev_list):
            b.count += cnt - len(ev_list)

    return build_report(
        buckets,
        source_mode="live",
        kind="url",
        target=url or title or "Live URL",
        duration_ms=duration_ms,
        bonus_notes=bonus_notes,
        live_meta={
            "url": url,
            "title": title or url,
            "scannedAt": _utc_now(),
            "renderer": "chromium-playwright",
        },
        raw_content=rendered_html or visible_text,
    )


def compare_reports(
    before_report: Dict[str, Any],
    after_report: Dict[str, Any],
    *,
    before_label: str = "Before",
    after_label: str = "After",
) -> Dict[str, Any]:
    """Compare two Slopbench reports to quantify de-slop progress or regressions."""
    b_sum = before_report["summary"]
    a_sum = after_report["summary"]

    resolved: List[Dict[str, Any]] = []
    introduced: List[Dict[str, Any]] = []
    unchanged_detected: List[Dict[str, Any]] = []
    improved_counts: List[Dict[str, Any]] = []

    for el in SLOP_ELEMENTS:
        code = el["code"]
        b_el = before_report["elements"][code]
        a_el = after_report["elements"][code]
        b_cnt = int(b_el["count"])
        a_cnt = int(a_el["count"])
        item = {"code": code, "name": el["name"], "before": b_cnt, "after": a_cnt}
        if b_cnt > 0 and a_cnt == 0:
            resolved.append(item)
        elif b_cnt == 0 and a_cnt > 0:
            introduced.append(item)
        elif b_cnt > 0 and a_cnt > 0:
            unchanged_detected.append(item)
            if a_cnt < b_cnt:
                improved_counts.append(item)

    delta_elements = int(a_sum["elementsDetected"]) - int(b_sum["elementsDetected"])
    delta_index = int(a_sum["slopstrapIndex"]) - int(b_sum["slopstrapIndex"])
    delta_instances = int(a_sum["totalInstances"]) - int(b_sum["totalInstances"])

    return {
        "beforeLabel": before_label,
        "afterLabel": after_label,
        "beforeSummary": b_sum,
        "afterSummary": a_sum,
        "delta": {
            "elementsDetected": delta_elements,
            "slopstrapIndex": delta_index,
            "totalInstances": delta_instances,
            "improved": delta_index < 0 or delta_elements < 0,
        },
        "resolvedElements": resolved,
        "introducedElements": introduced,
        "remainingElements": unchanged_detected,
        "reducedInstanceElements": improved_counts,
        "beforeReport": before_report,
        "afterReport": after_report,
    }


def format_markdown_report(report: Dict[str, Any]) -> str:
    """Format a compact Markdown scorecard suitable for agent replies, PRs, and READMEs."""
    s = report["summary"]
    lines = [
        "## EXO Slopbench Report",
        "",
        f"> **Target:** {report.get('target', 'Direct Input')} (`{report.get('sourceMode', 'static')}`)",
        f"> **Score:** `{s['elementsDetected']}/14` elements | **Slop Index:** `{s['slopstrapIndex']}/100` | **Tier:** **{s['tier']}**",
        "",
        "| Category | Hits | Coverage | Instances |",
        "| --- | :-: | :-: | :-: |",
    ]
    for c in report["categories"]:
        lines.append(f"| {c['name']} | {c['detected']}/{c['max']} | {c['percent']}% | {c['instances']} |")

    triggered = [v for v in report["elements"].values() if v["detected"]]
    if triggered:
        lines.extend(["", "### Triggered Elements & Refactor Plan", ""])
        for item in triggered:
            top_ev = item["evidence"][0] if item["evidence"] else ""
            top_line = ""
            if item.get("hits") and item["hits"][0].get("line"):
                top_line = f" (line {item['hits'][0]['line']})"
            lines.append(
                f"- **`{item['code']}` {item['name']}** (`{item['count']}` hit(s)){top_line}: `{top_ev}` -> *Fix:* {item['fix']}"
            )
    else:
        lines.extend(["", "Zero Slopstrap signatures detected."])

    if report.get("bonusDiagnostics"):
        lines.extend(["", "### Additional Diagnostics", ""])
        for note in report["bonusDiagnostics"]:
            lines.append(f"- {note}")

    return "\n".join(lines)
