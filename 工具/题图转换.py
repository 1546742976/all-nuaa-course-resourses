"""把含箭头、文字定位的静态 SVG 送入浏览器排版，保留矢量与可检索文字。"""
import atexit
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import pymupdf

# 只缓存与渲染规则和图像字节共同匹配的结果，不修改源图。
CACHE = Path(__file__).resolve().parents[1] / 'tmp' / '课程SVG缓存'
_engine = None
_browser = None


def _close():
    if _browser is not None:
        _browser.close()
    if _engine is not None:
        _engine.stop()


def _page():
    global _engine, _browser
    if _browser is None:
        from playwright.sync_api import sync_playwright, Error
        _engine = sync_playwright().start()
        atexit.register(_close)
        args = dict(headless=True, timeout=15000, args=['--disable-background-networking'])
        try:
            _browser = _engine.chromium.launch(channel='msedge', **args)
        except Error:
            _browser = _engine.chromium.launch(**args)
    page = _browser.new_page(java_script_enabled=False, offline=True)
    page.route('**/*', lambda route: route.abort())
    return page


def svg_pdf(data):
    """SVG 在 img 内载入。禁用脚本和网络，文本锚点、CSS 和 marker 交由浏览器解析。"""
    cache = CACHE / (sha256(b'svg-1\n' + data).hexdigest() + '.pdf')
    with pymupdf.open(stream=data, filetype='svg') as source:
        w, h = source[0].rect.width, source[0].rect.height
        if not any(tag in data for tag in (b'<text', b'marker-', b'<style')):
            return source.convert_to_pdf(), w, h
    if not cache.exists():
        page = _page()
        try:
            uri = 'data:image/svg+xml;base64,' + b64encode(data).decode('ascii')
            page.set_content(
                f'<style>@page{{size:{w}px {h}px;margin:0}}'
                f'body,img{{margin:0;display:block;width:{w}px;height:{h}px}}</style>'
                f'<img src="{uri}">', wait_until='load')
            pdf = page.pdf(print_background=True, prefer_css_page_size=True,
                           tagged=False, display_header_footer=False)
        finally:
            page.close()
        with pymupdf.open(stream=pdf, filetype='pdf') as result:
            if len(result) != 1 or not result[0].get_contents():
                raise ValueError('SVG 转换产生空页或多页')
        cache.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache.parent, delete=False) as out:
            out.write(pdf)
        Path(out.name).replace(cache)
    return cache.read_bytes(), w, h
