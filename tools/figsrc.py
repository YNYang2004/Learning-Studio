#!/usr/bin/env python3
"""图源文件渲染成 PNG：svg / html / dot / mmd -> png。

只调本机 Chrome（或 Edge）与 graphviz，不需要装第三方包。
渲染完默认做一次"非空白"校验，白图会被拦下并报错退出。
"""

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(os.path.dirname(HERE), "vendor")
MERMAID_JS = os.path.join(VENDOR, "mermaid.min.js")

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def die(msg):
    print("错误：" + msg, file=sys.stderr)
    sys.exit(1)


def find_chrome(explicit=None):
    for c in [explicit, os.environ.get("QFIG_CHROME")] + CHROME_CANDIDATES:
        if c and os.path.isfile(c):
            return c
    for name in ("chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    die("找不到 Chrome/Edge，用 QFIG_CHROME 环境变量指定路径")


def file_url(path):
    return "file:///" + os.path.abspath(path).replace("\\", "/")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def svg_size(text, tag=None):
    tag = tag or re.search(r"<svg\b[^>]*>", text, re.S).group(0)

    def attr(name):
        m = re.search(r'\b%s="([^"]+)"' % name, tag)
        return m.group(1) if m else None

    def px(v):
        if not v:
            return None
        m = re.match(r"^\s*([\d.]+)\s*(px)?\s*$", v)
        return float(m.group(1)) if m else None

    w, h = px(attr("width")), px(attr("height"))
    if w and h and w > 1 and h > 1:
        return math.ceil(w), math.ceil(h)
    vb = attr("viewBox")
    if vb:
        p = re.split(r"[\s,]+", vb.strip())
        if len(p) == 4 and float(p[2]) > 1 and float(p[3]) > 1:
            return math.ceil(float(p[2])), math.ceil(float(p[3]))
    return None


def svg_fix_root(text, w, h):
    tag = re.search(r"<svg\b[^>]*>", text, re.S).group(0)
    new = re.sub(r'\sstyle="[^"]*"', "", tag)
    new = re.sub(r'\s(width|height)="[^"]*"', "", new)
    if "xmlns" not in new:
        new = new[:-1] + ' xmlns="http://www.w3.org/2000/svg">'
    new = new[:-1] + ' width="%d" height="%d">' % (w, h)
    return text.replace(tag, new, 1)


def chrome_shot(target, out, size, scale, chrome, wait_ms=0):
    out = os.path.abspath(out)
    cmd = [
        chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--disable-extensions", "--hide-scrollbars",
        "--force-device-scale-factor=%s" % scale,
        "--window-size=%d,%d" % size,
        "--screenshot=" + out.replace("\\", "/"),
    ]
    if wait_ms:
        cmd.append("--virtual-time-budget=%d" % wait_ms)
    cmd.append(file_url(target))
    r = run(cmd)
    if not os.path.isfile(out):
        die("Chrome 没写出 PNG。\n%s\n%s" % (r.stdout[-800:], r.stderr[-800:]))
    return out


def chrome_dump_dom(target, chrome, wait_ms=15000):
    r = run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
             "--dump-dom", "--virtual-time-budget=%d" % wait_ms, file_url(target)])
    if "<svg" not in r.stdout:
        die("Chrome 没能渲染出 SVG，DOM 抓取结果里没有 <svg>。\n" + r.stderr[-800:])
    return r.stdout


def mmd_to_svg(src, chrome, theme="neutral"):
    if not os.path.isfile(MERMAID_JS):
        die("缺 mermaid 库：%s（重新下载 mermaid.min.js 放进 vendor/）" % MERMAID_JS)
    body = read_text(src)
    if "</div>" in body:
        die("mermaid 源码里不能出现 </div>")
    html = (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='margin:0;background:#fff'>"
        "<div id='fig' class='mermaid'>" + body + "</div>"
        "<script src='" + file_url(MERMAID_JS) + "'></script>"
        "<script>mermaid.initialize({startOnLoad:true,theme:'" + theme + "',"
        "flowchart:{htmlLabels:false},class:{htmlLabels:false},"
        "fontFamily:'Microsoft YaHei,SimHei,sans-serif'});</script>"
        "</body></html>"
    )
    tmp = os.path.join(tempfile.mkdtemp(prefix="figsrc-"), "wrap.html")
    write_text(tmp, html)
    dom = chrome_dump_dom(tmp, chrome)
    hits = re.findall(r"<svg\b[\s\S]*?</svg>", dom)
    if not hits:
        die("mermaid 没产出 <svg>，检查语法")
    svg = max(hits, key=len)
    svg = re.sub(r"<br\s*/?>", "<br/>", svg)
    if not any(k in svg for k in ('class="node', "<text", "foreignObject", 'class="edge')):
        die("mermaid 出来的 SVG 里没有图形元素（语法可能没被识别）")
    assert_xml(svg)
    return svg


def assert_xml(svg):
    import xml.etree.ElementTree as ET
    try:
        ET.fromstring(svg)
    except ET.ParseError as e:
        die("SVG 不是合法 XML（%s）。单独打开会被浏览器当成错误页，必须先修好" % e)


def png_stats(path):
    try:
        from PIL import Image
        import numpy as np
    except Exception:
        return None
    im = Image.open(path)
    alpha_min, trans_ratio = None, None
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        alpha = np.asarray(im.convert("RGBA"))[:, :, 3]
        alpha_min = int(alpha.min())
        trans_ratio = float((alpha < 250).mean())
    a = np.asarray(im.convert("RGB"))
    h, w, _ = a.shape
    flat = a.reshape(-1, 3)
    step = max(1, flat.shape[0] // 200000)
    s = flat[::step]
    colors, counts = np.unique(s, axis=0, return_counts=True)
    bg = colors[counts.argmax()]
    non_bg = int((np.abs(s.astype(int) - bg.astype(int)).sum(axis=1) > 12).sum())
    return {"w": w, "h": h, "colors": int(len(colors)), "bg": tuple(int(x) for x in bg),
            "non_bg_ratio": non_bg / max(1, s.shape[0]),
            "alpha_min": alpha_min, "trans_ratio": trans_ratio}


def verify(path, expect=None, min_colors=3, min_ink=0.0008):
    st = png_stats(path)
    size = os.path.getsize(path)
    if st is None:
        print("  校验（降级）：没装 PIL/numpy，只查了文件大小 %d 字节" % size)
        if size < 2000:
            die("PNG 只有 %d 字节，基本可以断定是白图" % size)
        return
    print("  尺寸 %dx%d，%d 字节，采样到 %d 种颜色，非底色像素占比 %.4f%%"
          % (st["w"], st["h"], size, st["colors"], st["non_bg_ratio"] * 100))
    if st.get("alpha_min") is not None:
        print("  alpha 最低 %d，半透明/透明像素占比 %.2f%%"
              % (st["alpha_min"], st["trans_ratio"] * 100))
    if expect and (st["w"], st["h"]) != tuple(expect):
        die("尺寸不对：期望 %s，实际 %dx%d" % (expect, st["w"], st["h"]))
    if st.get("alpha_min") is not None and st["trans_ratio"] > 0.01:
        die("这张图是透明底（透明像素占比 %.2f%%）——在 Obsidian 深色主题下会整张隐形。"
            "必须不透明白底重出：schemdraw 显式 save(..., transparent=False)（默认是 True，是坑）；"
            "matplotlib 别传 transparent=True" % (st["trans_ratio"] * 100))
    if st["colors"] < min_colors or st["non_bg_ratio"] < min_ink:
        die("这张图基本是空白的（颜色数 %d，非底色占比 %.5f%%）——渲染没真正出图"
            % (st["colors"], st["non_bg_ratio"] * 100))


def default_out(src, suffix=".png"):
    return os.path.splitext(src)[0] + suffix


def render(src, out=None, scale=2, size=None, theme="neutral", keep_svg=True,
           check=True, chrome=None):
    if not os.path.isfile(src):
        die("源文件不存在：" + src)
    ext = os.path.splitext(src)[1].lower()
    out = out or default_out(src)
    if ext in (".svg", ".html", ".htm", ".mmd", ".mermaid"):
        chrome = chrome or find_chrome()
    print("渲染 %s -> %s" % (src, out))

    if ext in (".dot", ".gv"):
        r = run(["dot", "-Tpng", "-Gdpi=%d" % (96 * scale), "-o", os.path.abspath(out), os.path.abspath(src)])
        if r.returncode != 0:
            die("dot 渲染失败：\n" + r.stderr[-800:])
        expect = None
    elif ext in (".mmd", ".mermaid"):
        svg = mmd_to_svg(src, chrome, theme)
        s = svg_size(svg)
        if not s:
            die("mermaid 出来的 SVG 尺寸读不出来")
        svg = svg_fix_root(svg, *s)
        if keep_svg:
            svg_path = os.path.splitext(src)[0] + ".mermaid.svg"
            write_text(svg_path, svg)
            print("  同时留下 SVG 源：%s" % svg_path)
        tmp = os.path.join(tempfile.mkdtemp(prefix="figsrc-"), "fig.svg")
        write_text(tmp, svg)
        chrome_shot(tmp, out, s, scale, chrome)
        expect = (s[0] * scale, s[1] * scale)
    elif ext == ".svg":
        text = read_text(src)
        assert_xml(text)
        s = size or svg_size(text)
        if not s:
            die("SVG 里没有可用的 width/height 或 viewBox，请用 --size 指定画布尺寸")
        tmp = os.path.join(tempfile.mkdtemp(prefix="figsrc-"), "fig.svg")
        write_text(tmp, svg_fix_root(text, *s))
        chrome_shot(tmp, out, s, scale, chrome)
        expect = (s[0] * scale, s[1] * scale)
    elif ext in (".html", ".htm"):
        if not size:
            die("HTML 源必须用 --size 宽x高 指定画布尺寸")
        chrome_shot(src, out, size, scale, chrome, wait_ms=6000)
        expect = (size[0] * scale, size[1] * scale)
    else:
        die("不支持的源类型：" + ext)

    if check:
        verify(out, expect)
    return out


def parse_size(v):
    if not v:
        return None
    m = re.match(r"^(\d+)\s*[xX]\s*(\d+)$", v.strip())
    if not m:
        die("--size 要写成 宽x高，例如 1600x900")
    return int(m.group(1)), int(m.group(2))


def cmd_render(a):
    render(a.source, a.out, a.scale, parse_size(a.size), a.theme,
           not a.no_svg, not a.no_check, a.chrome)


def cmd_check(a):
    verify(a.png, min_colors=a.min_colors)
    print("OK")


def cmd_export(a):
    srcs = []
    for root, _, files in os.walk(a.dir):
        for f in files:
            if f.endswith(".mermaid.svg"):
                continue
            if os.path.splitext(f)[1].lower() in (".svg", ".dot", ".gv", ".mmd", ".mermaid"):
                srcs.append(os.path.join(root, f))
    if not srcs:
        die("目录里没有 .svg/.dot/.mmd 源文件：" + a.dir)
    taken = {}
    for s in srcs:
        t = os.path.abspath(default_out(s))
        if t in taken:
            die("两个源文件会导出到同一个 PNG：\n  %s\n  %s\n改掉其中一个的文件名（同一张图不要在不同格式里共用基名）"
                % (taken[t], s))
        taken[t] = s
    ok, bad = 0, []
    for s in srcs:
        try:
            render(s, None, a.scale, None, a.theme, True, not a.no_check, a.chrome)
            ok += 1
        except SystemExit:
            bad.append(s)
        except Exception as e:
            print("  失败：%s" % e)
            bad.append(s)
    print("\n共 %d 个源文件，成功 %d，失败 %d" % (len(srcs), ok, len(bad)))
    for b in bad:
        print("  失败：" + b)
    if bad:
        sys.exit(1)


def cmd_doctor(a):
    print("Chrome :", find_chrome(a.chrome))
    print("graphviz dot :", shutil.which("dot") or "缺失")
    print("mermaid 库   :", MERMAID_JS if os.path.isfile(MERMAID_JS) else "缺失")
    try:
        import PIL, numpy
        print("PIL/numpy    : 有（%s / %s）——能做非空白校验" % (PIL.__version__, numpy.__version__))
    except Exception:
        print("PIL/numpy    : 缺——校验会降级成只看文件大小")
    try:
        import matplotlib
        print("matplotlib   :", matplotlib.__version__)
    except Exception:
        print("matplotlib   : 缺（数据曲线类图没法画，需要 pip install matplotlib）")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    p = argparse.ArgumentParser(description="svg/dot/mmd/html -> png，带非空白校验")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="渲染单个源文件")
    r.add_argument("source")
    r.add_argument("--out")
    r.add_argument("--scale", type=int, default=2)
    r.add_argument("--size")
    r.add_argument("--theme", default="neutral")
    r.add_argument("--no-svg", action="store_true", help="mermaid 不要留中间 SVG")
    r.add_argument("--no-check", action="store_true")
    r.add_argument("--chrome")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="校验一张 PNG 是不是白图")
    c.add_argument("png")
    c.add_argument("--min-colors", type=int, default=3)
    c.set_defaults(func=cmd_check)

    e = sub.add_parser("export", help="把一个目录下所有源文件批量导出 PNG")
    e.add_argument("dir")
    e.add_argument("--scale", type=int, default=2)
    e.add_argument("--theme", default="neutral")
    e.add_argument("--no-check", action="store_true")
    e.add_argument("--chrome")
    e.set_defaults(func=cmd_export)

    d = sub.add_parser("doctor", help="检查本机依赖")
    d.add_argument("--chrome")
    d.set_defaults(func=cmd_doctor)

    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
