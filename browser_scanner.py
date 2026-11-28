"""Headless Chromium live scanner via Playwright for computed-style Slopstrap auditing."""

from __future__ import annotations

import concurrent.futures
import time
from typing import Any, Dict
from urllib.parse import urlparse

from analyzer import merge_browser_and_static

_COMPUTED_SCAN_JS = r"""
() => {
  const d = document;
  const txt = (d.body ? d.body.innerText : '') || '';
  const html = d.documentElement ? d.documentElement.innerHTML : '';
  const res = {};
  for (let i = 1; i <= 14; i++) res[String(i)] = { count: 0, evidence: [] };
  const add = (id, msg) => {
    const k = String(id);
    res[k].count++;
    const s = String(msg).replace(/\s+/g, ' ').trim().slice(0, 110);
    if (s && res[k].evidence.length < 8 && !res[k].evidence.includes(s)) {
      res[k].evidence.push(s);
    }
  };

  const all = Array.from(d.querySelectorAll('body *')).slice(0, 2400);
  for (const el of all) {
    if (!el || el.tagName === 'SCRIPT' || el.tagName === 'STYLE' || el.tagName === 'NOSCRIPT') continue;
    const cs = getComputedStyle(el);
    const cls = typeof el.className === 'string' ? el.className : '';
    const t = (el.textContent || '').trim();

    if (/slop-status|slop-dot|animate-ping/.test(cls) ||
        ((/ping|pulse/i.test(cs.animationName)) && parseFloat(cs.width) <= 22 && parseFloat(cs.borderRadius) >= 6)) {
      add(1, `Animated status dot (${cls.slice(0, 42) || cs.animationName})`);
    }

    const blw = parseFloat(cs.borderLeftWidth);
    const btw = parseFloat(cs.borderTopWidth);
    if (blw >= 3 && cs.borderLeftStyle !== 'none' && cs.borderLeftColor !== 'rgba(0, 0, 0, 0)' && btw < blw) {
      add(2, `Fat left border: ${blw}px ${cs.borderLeftColor}`);
    }

    if ((el.tagName === 'BUTTON' || el.tagName === 'A' || el.getAttribute('role') === 'button') &&
        (/gradient\(/i.test(cs.backgroundImage) || /slop-btn|shimmer/.test(cls) || (/[✨🚀⚡]/.test(t) && t.length < 58))) {
      add(3, `Shiny CTA: "${t.slice(0, 42)}"`);
    }

    if (el.tagName !== 'BUTTON' && el.getAttribute('role') !== 'button' &&
        t.length > 1 && t.length < 62 && el.children.length <= 2 &&
        parseFloat(cs.borderRadius) >= 99 && parseFloat(cs.fontSize) <= 13.5 &&
        (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(cs.borderWidth) > 0)) {
      add(4, `Pill/badge: "${t.slice(0, 46)}"`);
    }

    if (cs.webkitBackgroundClip === 'text' || cs.backgroundClip === 'text') {
      add(5, `Gradient text: "${t.slice(0, 46)}"`);
    }

    if (/^H[1-3]$/.test(el.tagName)) {
      const pFont = cs.fontFamily;
      el.querySelectorAll('em, i, span').forEach((ch) => {
        const ccs = getComputedStyle(ch);
        const ct = (ch.textContent || '').trim();
        const words = ct ? ct.split(/\s+/) : [];
        if (words.length >= 1 && words.length <= 3 &&
            (ccs.fontStyle === 'italic' || (/serif/i.test(ccs.fontFamily) && !/sans-serif/i.test(ccs.fontFamily) && ccs.fontFamily !== pFont))) {
          add(6, `${el.tagName} serif/italic word: "${ct}"`);
        }
      });
      // Gate SVG underlines by flat aspect ratio so inline brand icons don't false-positive
      el.querySelectorAll('svg').forEach((svg) => {
        if (!svg.querySelector('path')) return;
        const rect = svg.getBoundingClientRect();
        if (rect.width >= 36 && rect.height > 0 && rect.height <= 26 && (rect.width / rect.height) >= 3.2) {
          add(7, `Wide SVG marker underline in ${el.tagName} (${Math.round(rect.width)}x${Math.round(rect.height)})`);
        }
      });
      if (cs.textDecorationStyle === 'wavy') {
        add(7, `Wavy text decoration in ${el.tagName}`);
      }
    }

    const bf = cs.backdropFilter || cs.webkitBackdropFilter || '';
    if (/blur\(/i.test(bf) || /slop-card/.test(cls)) {
      add(8, `Frosted glass: ${bf || cls.slice(0, 40)}`);
    }
    const filterVal = cs.filter || '';
    const blurMatch = filterVal.match(/blur\((\d+(?:\.\d+)?)px\)/i);
    if (blurMatch && parseFloat(blurMatch[1]) >= 60) {
      add(8, `Ambient blur orb: ${filterVal}`);
    }

    if ((/alert|callout/i.test(cls) || el.getAttribute('role') === 'alert') &&
        (/[✨🚀⚡💡🚨🤖]/.test(t) || /AI Insight|Pro Tip|Deployment Ready/i.test(t))) {
      add(9, `Emoji callout: "${t.slice(0, 50)}"`);
    }

    if (cs.display === 'grid' && (/bento/i.test(cls) || (cs.gridTemplateColumns.split(' ').length >= 6 && el.children.length >= 3))) {
      add(10, `Bento grid (${cs.gridTemplateColumns.split(' ').length} cols)`);
    }
  }

  return {
    title: d.title || location.hostname,
    url: location.href,
    elements: res,
    visibleText: txt.slice(0, 120000),
    renderedHtml: html.slice(0, 350000),
  };
}
"""


def _validate_http_url(url: str) -> str:
    raw = str(url or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must be a valid http:// or https:// address.")
    return raw


def _run_playwright_url_sync(url: str, wait_ms: int, viewport_width: int, viewport_height: int) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    t0 = time.perf_counter()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": viewport_width, "height": viewport_height})
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if wait_ms > 0:
                page.wait_for_timeout(min(5000, wait_ms))
            payload = page.evaluate(_COMPUTED_SCAN_JS)
        finally:
            browser.close()

    duration_ms = max(1, round((time.perf_counter() - t0) * 1000))
    return merge_browser_and_static(
        payload["elements"],
        rendered_html=payload.get("renderedHtml", ""),
        visible_text=payload.get("visibleText", ""),
        url=payload.get("url", url),
        title=payload.get("title", url),
        duration_ms=duration_ms,
    )


def _run_playwright_html_sync(html: str, wait_ms: int, viewport_width: int, viewport_height: int) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    t0 = time.perf_counter()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": viewport_width, "height": viewport_height})
            page.set_content(html, wait_until="domcontentloaded", timeout=15000)
            if wait_ms > 0:
                page.wait_for_timeout(min(3000, wait_ms))
            payload = page.evaluate(_COMPUTED_SCAN_JS)
        finally:
            browser.close()

    duration_ms = max(1, round((time.perf_counter() - t0) * 1000))
    return merge_browser_and_static(
        payload["elements"],
        rendered_html=html,
        visible_text=payload.get("visibleText", ""),
        url="inline://rendered-html",
        title=payload.get("title", "Rendered HTML"),
        duration_ms=duration_ms,
    )


def scan_url_live(
    url: str,
    *,
    wait_ms: int = 900,
    viewport_width: int = 1440,
    viewport_height: int = 900,
) -> Dict[str, Any]:
    """Render a live http(s) URL in headless Chromium and run computed-style + static analysis."""
    clean_url = _validate_http_url(url)
    # Run sync_playwright in a dedicated worker thread so callers inside an active asyncio loop never fail.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_run_playwright_url_sync, clean_url, wait_ms, viewport_width, viewport_height).result(timeout=35)


def scan_html_in_browser(
    html: str,
    *,
    wait_ms: int = 350,
    viewport_width: int = 1440,
    viewport_height: int = 900,
) -> Dict[str, Any]:
    """Render raw HTML in headless Chromium and run computed-style + static analysis."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_run_playwright_html_sync, html, wait_ms, viewport_width, viewport_height).result(timeout=30)
