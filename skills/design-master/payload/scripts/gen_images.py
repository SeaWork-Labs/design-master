# -*- coding: utf-8 -*-
"""
包装设计专家团队 · 出图引擎（命令行版）
输入 JSON（stdin 或 --json），输出 1688 合规主图组

用法:
  echo '{"name":"五层瓦楞纸箱","layers":"五层","use":"电商打包","length":"50","width":"30","height":"40","tags":["48H发货","免费拿样","支持定制"]}' | python3 gen_images.py --out ./output
  python3 gen_images.py --json input.json --out ./output --photo photo.jpg
"""
import io, json, os, sys, argparse
from PIL import Image, ImageDraw, ImageFont, ImageOps


def _find_fonts():
    """跨平台定位中文字体（粗体/常规），返回 (bold_path, regular_path)。

    候选顺序：Linux Noto → macOS 苹方/冬青黑 → Windows 微软雅黑/等线/黑体。
    任何一个能用即可；粗体缺失时退回常规字体（靠字号与配色拉开层级）。
    """
    candidates = [
        # (bold, regular) 候选对，按优先级排列
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
         "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        ("/usr/share/fonts/opentype/noto/NotoSansSC-Bold.otf",
         "/usr/share/fonts/opentype/noto/NotoSansSC-Regular.otf"),
        ("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
         "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
        ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/PingFang.ttc"),
        ("/System/Library/Fonts/STHeiti Medium.ttc", "/System/Library/Fonts/STHeiti Light.ttc"),
        ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"),
        ("C:/Windows/Fonts/Dengb.ttf", "C:/Windows/Fonts/Deng.ttf"),
        ("C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/simsun.ttc"),
        ("C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf",
         "C:/Windows/Fonts/Noto Sans SC (TrueType).otf"),
    ]
    for bold, regular in candidates:
        if os.path.exists(bold) and os.path.exists(regular):
            return bold, regular

    # 兜底：任一存在即可（粗体退化用常规）
    for bold, regular in candidates:
        for path in (bold, regular):
            if os.path.exists(path):
                return path, path

    raise RuntimeError(
        '未找到可用的中文字体。请安装 Noto Sans CJK（Linux）、'
        '或使用 Windows 自带「微软雅黑」/ macOS「苹方」。'
        'Linux 安装命令：apt-get install fonts-noto-cjk'
    )


FONT_BOLD, FONT_REG = _find_fonts()

S = 800
NAVY, ORANGE, GREY, LIGHT, LINE = "#1E3A5F", "#FF6B35", "#6B7785", "#F7F8FA", "#E3E8EE"


def _f(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def _tc(d, cx, cy, text, fo, fill):
    b = d.textbbox((0, 0), text, font=fo)
    d.text((cx - (b[2] - b[0]) / 2 - b[0], cy - (b[3] - b[1]) / 2 - b[1]), text, font=fo, fill=fill)


def _tl(d, x, y, text, fo, fill):
    b = d.textbbox((0, 0), text, font=fo)
    d.text((x - b[0], y - b[1]), text, font=fo, fill=fill)


def _box_iso(d, cx, cy, w, h, depth=48):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill="#C8A165", outline="#8B6B3D")
    d.polygon([(x0, y0), (x0 + depth, y0 - depth), (x1 + depth, y0 - depth), (x1, y0)], fill="#DDBE8A", outline="#8B6B3D")
    d.polygon([(x1, y0), (x1 + depth, y0 - depth), (x1 + depth, y1 - depth), (x1, y1)], fill="#AE8A55", outline="#8B6B3D")
    y = y0 + 14
    while y < y1:
        d.line([(x0 + 4, y), (x1 - 4, y)], fill="#B08E5E", width=1); y += 14
    d.rectangle([cx - 16, y0, cx + 16, y1], fill="#E6D4B8")
    d.line([(cx, y0), (cx + depth, y0 - depth)], fill="#E6D4B8", width=32)


def _load_photo(path):
    if path and os.path.exists(path):
        return Image.open(path).convert("RGB")
    return None


def gen_main(p, title, photo=None):
    img = Image.new("RGB", (S, S), "#FFFFFF"); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S, 300], fill=NAVY)

    maxw = S - 140
    def wrap(text, fo, w):
        lines, cur = [], ""
        for ch in text:
            if d.textbbox((0, 0), cur + ch, font=fo)[2] > w:
                lines.append(cur); cur = ch
            else:
                cur += ch
        if cur: lines.append(cur)
        return lines

    # ── 先排版、再画斜纹 ──
    # 斜纹带是装饰底纹，不能压到文字。做法：先算出文字块的底边 y，
    # 斜纹只画在文字块下方，结构上杜绝重叠（而不是靠缩字号碰运气）。
    name_fs = 40
    # 副标题最多 2 行；缩字号直到放得下
    fs = 38
    while fs > 24:
        ls = wrap(title, _f(fs), maxw)
        if len(ls) <= 2:
            break
        fs -= 2
    if len(ls) > 2:
        ls = ls[:2]

    text_top = 100
    text_bottom_limit = 300
    block_h = name_fs + 12 + len(ls) * (fs + 8)
    # 文字块整体在 [text_top, text_bottom_limit] 内垂直居中
    y = text_top + max(0, (text_bottom_limit - text_top - block_h) / 2)
    text_bottom = y + block_h

    # 斜纹带：只画在文字块下方，高度不足则不画（宁可不画也不压字）
    band_top = int(text_bottom + 8)
    if band_top < 300:
        span = 300 - band_top          # 斜纹带的垂直跨度
        dx = max(40, int(120 * span / 130.0))   # 保持与原设计相近的倾角
        for i in range(-200, S + 200, 26):
            d.line([(i, 300), (i + dx, band_top)], fill="#26466E", width=10)

    _tc(d, S / 2, y + name_fs / 2, str(p.get("name", "包装定制"))[:10], _f(name_fs), "#FFFFFF")
    y += name_fs + 12
    for line in ls:
        _tc(d, S / 2, y + fs / 2, line, _f(fs), "#FFD9C7")
        y += fs + 8

    # 角标最后绘制，压在斜纹之上，保证「工厂直供」始终清晰可读
    d.rounded_rectangle([28, 26, 248, 86], radius=10, fill=ORANGE)
    _tc(d, 138, 56, p.get("badge", "工厂直供"), _f(30), "#FFFFFF")

    if photo:
        card = (110, 330, 690, 640)
        d.rounded_rectangle(card, radius=18, fill="#FFFFFF", outline=LINE, width=2)
        inner_w, inner_h = card[2] - card[0] - 36, card[3] - card[1] - 36
        ph = ImageOps.contain(photo, (inner_w, inner_h))
        px = card[0] + (card[2] - card[0] - ph.width) // 2
        py = card[1] + (card[3] - card[1] - ph.height) // 2
        img.paste(ph, (px, py))
        d.rounded_rectangle(card, radius=18, outline=LINE, width=2)
    else:
        _box_iso(d, 400, 470, 300, 250, 52)

    tags = p.get("tags") or ["48H发货", "免费拿样", "支持定制"]
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.replace("，", ",").split(",") if t.strip()]
    tags = tags[:4]
    n, gap = len(tags), 20
    tw = (S - 80 - gap * (n - 1)) / n
    for i, t in enumerate(tags):
        x = 40 + i * (tw + gap)
        d.rounded_rectangle([x, 660, x + tw, 736], radius=12, fill="#FFF4E8", outline=ORANGE, width=3)
        fs2 = 28
        while d.textbbox((0, 0), t, font=_f(fs2))[2] > tw - 20 and fs2 > 16:
            fs2 -= 2
        _tc(d, x + tw / 2, 698, t, _f(fs2), "#D2461A")
    _tc(d, S / 2, 772, "支持来图定制 · 厂家直销", _f(26), "#8A96A3")
    return img


def gen_specs(p):
    H = 900
    img = Image.new("RGB", (S, H), "#FFFFFF"); d = ImageDraw.Draw(img)
    _tc(d, S / 2, 110, "产品参数 一目了然", _f(40), NAVY)
    d.rectangle([S / 2 - 30, 148, S / 2 + 30, 152], fill=ORANGE)
    _box_iso(d, 190, 460, 220, 190, 40)
    _tc(d, 190, 620, p.get("layers", "五层") + "双瓦楞", _f(28), NAVY)
    x0, y0, tw = 380, 260, 300
    specs = [("材质", f'{p.get("layers", "五层")}瓦楞'), ("楞型", p.get("flute", "AB楞")),
             ("内径cm", f'{p.get("length", "–")}×{p.get("width", "–")}×{p.get("height", "–")}'),
             ("起订量", p.get("moq", "100个")), ("交期", p.get("lead", "3-5天")), ("印刷", p.get("print", "支持LOGO"))]
    for i, (k, v) in enumerate(specs):
        yy = y0 + i * 68
        d.rectangle([x0, yy, x0 + tw, yy + 68], fill=LIGHT if i % 2 == 0 else "#FFFFFF", outline=LINE)
        _tl(d, x0 + 16, yy + 21, k, _f(23, False), GREY)
        vw = d.textbbox((0, 0), v, font=_f(23))[2]
        _tl(d, x0 + tw - 16 - vw, yy + 21, v, _f(23), NAVY)
    d.rounded_rectangle([70, 780, S - 70, 850], radius=10, fill="#FFF4E8")
    _tc(d, S / 2, 815, "不确定尺寸？把产品长宽高发我们，免费帮你算", _f(26), "#D2461A")
    return img


def gen_white(p, photo=None):
    img = Image.new("RGB", (S, S), "#FFFFFF"); d = ImageDraw.Draw(img)
    if photo:
        ph = ImageOps.contain(photo, (560, 500))
        img.paste(ph, ((S - ph.width) // 2, 150))
    else:
        _box_iso(d, 400, 400, 340, 290, 60)
    _tc(d, S / 2, 690, str(p.get("name", "包装定制"))[:16], _f(36), NAVY)
    _tc(d, S / 2, 740, f'内径 {p.get("length", "–")}×{p.get("width", "–")}×{p.get("height", "–")}cm', _f(26, False), "#8A96A3")
    return img


def _poster_base(p, title, photo, W, H):
    """海报通用骨架：深蓝头部 + 产品 + 卖点列表 + CTA"""
    img = Image.new("RGB", (W, H), "#FFFFFF"); d = ImageDraw.Draw(img)
    head_h = int(H * 0.27)
    d.rectangle([0, 0, W, head_h], fill=NAVY)

    # ── 先排版、再画斜纹（斜纹只落在标题区上方，不压字）──
    # 标题自适应，副标题截断并限宽，保证都在深蓝区内
    product_name = str(p.get("name", "包装定制"))
    fs = 88
    while d.textbbox((0, 0), product_name[:12], font=_f(fs))[2] > W - 120 and fs > 48:
        fs -= 6
    sub = title[:18]
    sfs = int(fs * 0.40)
    while d.textbbox((0, 0), sub, font=_f(sfs, False))[2] > W - 100 and sfs > 24:
        sfs -= 2

    # 斜纹带置于标题区之上（y 0 ~ head_h*0.42），标题在下方净区
    band_bottom = int(head_h * 0.42)
    for i in range(-300, W + 300, 34):
        d.line([(i, band_bottom), (i + 200, 0)], fill="#26466E", width=20)

    title_y = head_h - 130
    _tc(d, W / 2, title_y, product_name[:12], _f(fs), "#FFFFFF")
    _tc(d, W / 2, head_h - 56, sub, _f(sfs, False), "#FFD9C7")

    # 角标最后绘制，压在斜纹之上，保证「工厂直供」始终清晰可读
    d.rounded_rectangle([48, 44, 400, 128], radius=14, fill=ORANGE)
    _tc(d, 224, 86, p.get("badge", "工厂直供"), _f(48), "#FFFFFF")

    # 产品区（居中）
    pro_h = int(H * 0.34)
    cy = head_h + pro_h / 2 + 20
    if photo:
        card = (int(W * 0.12), head_h + 24, int(W * 0.88), head_h + 24 + pro_h - 40)
        d.rounded_rectangle(card, radius=24, fill="#FFFFFF", outline=LINE, width=3)
        ph = ImageOps.contain(photo, (card[2] - card[0] - 48, card[3] - card[1] - 48))
        img.paste(ph, (card[0] + (card[2] - card[0] - ph.width) // 2,
                       card[1] + (card[3] - card[1] - ph.height) // 2))
        d.rounded_rectangle(card, radius=24, outline=LINE, width=3)
    else:
        _box_iso(d, W / 2, cy, int(W * 0.42), int(pro_h * 0.72), int(W * 0.05))

    # 卖点列表
    tags = p.get("tags") or ["48H发货", "免费拿样", "支持定制", "量大价优"]
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.replace("，", ",").split(",") if t.strip()]
    ly = head_h + pro_h + 50
    for i, t in enumerate(tags[:5]):
        yy = ly + i * int(H * 0.055)
        d.ellipse([int(W * 0.12), yy + 6, int(W * 0.12) + 34, yy + 40], fill=ORANGE)
        _tc(d, int(W * 0.12) + 17, yy + 23, str(i + 1), _f(26), "#FFFFFF")
        _tl(d, int(W * 0.12) + 56, yy + 8, t, _f(int(W * 0.037)), "#1E3A5F")
        d.line([(int(W * 0.12), yy + 62), (int(W * 0.88), yy + 62)], fill="#EDF0F4", width=2)

    # 底部 CTA
    cta_h = int(H * 0.085)
    d.rectangle([0, H - cta_h, W, H], fill=ORANGE)
    _tc(d, W / 2, H - cta_h / 2, "免费拿样 · 支持定制 · 48小时发货", _f(int(W * 0.042)), "#FFFFFF")
    return img


def gen_poster(p, title, photo=None):
    """电商海报 1242×1660"""
    return _poster_base(p, title, photo, 1242, 1660)


def gen_poster_mobile(p, title, photo=None):
    """手机海报 1080×1920"""
    return _poster_base(p, title, photo, 1080, 1920)


def gen_notice(p=None):
    """使用说明页：交付边界 + 印刷增值服务入口"""
    W, H = 750, 1000
    img = Image.new("RGB", (W, H), "#FFFFFF"); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 120], fill=NAVY)
    _tc(d, W / 2, 60, "图片使用说明", _f(44), "#FFFFFF")

    def section(y, icon, color, title, lines):
        _tl(d, 50, y, icon, _f(30), color)
        _tl(d, 96, y + 2, title, _f(30), NAVY)
        yy = y + 52
        for ln in lines:
            _tl(d, 96, yy, ln, _f(22, False), "#4A5568")
            yy += 40
        return yy + 16

    y = 170
    y = section(y, "√", "#3D7A4A", "可以直接使用", [
        "店铺主图（800×800，符合1688规范）",
        "产品参数图、白底图",
        "详情页文案与标题（30字内已质检）",
        "线上宣传海报（微信/朋友圈/站内推广）",
    ])
    y = section(y, "⚠", "#D2461A", "印刷注意", [
        "以上图片为 72dpi RGB 屏幕规格，",
        "如需图文店印刷海报，需转 300dpi CMYK + 出血位，",
        "直接印刷会模糊、偏色。",
    ])
    y = section(y, "◆", "#2B5C8F", "印刷级文件（增值服务）", [
        "刀版图、刀线文件（CDR/AI）、印刷打样对接，",
        "请联系作者获取，包装印刷一站式交付。",
    ])
    d.rounded_rectangle([50, H - 150, W - 50, H - 60], radius=12, fill="#FFF4E8", outline=ORANGE, width=2)
    _tc(d, W / 2, H - 105, "包装印刷问题，找行业专家 · 品质有保障", _f(26), "#D2461A")
    return img


def expert_copywriter(p):
    mw = ["厂家直销", "现货速发", "支持定制", "免费拿样"]
    parts = [mw[0], p.get("layers", "五层"), "瓦楞", p.get("use", "电商打包"), "纸箱", "特硬加厚"]
    if p.get("custom", "").strip():
        parts.insert(2, p["custom"].strip())
    t = " ".join(parts)
    return t[:30]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="JSON 文件路径（缺省读 stdin）")
    ap.add_argument("--out", default="./output", help="输出目录")
    ap.add_argument("--photo", help="产品实拍图路径（可选）")
    ap.add_argument("--sizes", help="输出尺寸组合: main,specs,white,poster,mobile,notice")
    args = ap.parse_args()

    if args.json:
        p = json.load(open(args.json, encoding="utf-8"))
    else:
        p = json.loads(sys.stdin.read())

    os.makedirs(args.out, exist_ok=True)
    title = expert_copywriter(p)
    photo = _load_photo(args.photo)

    # 尺寸选择：main,specs,white,poster,mobile,notice（默认前三 + notice）
    sizes = [s.strip() for s in (args.sizes or "main,specs,white,notice").split(",")]
    makers = {
        "main": ("01_主图", lambda: gen_main(p, title, photo)),
        "specs": ("02_参数图", lambda: gen_specs(p)),
        "white": ("05_白底图", lambda: gen_white(p, photo)),
        "poster": ("06_电商海报_1242x1660", lambda: gen_poster(p, title, photo)),
        "mobile": ("07_手机海报_1080x1920", lambda: gen_poster_mobile(p, title, photo)),
        "notice": ("08_使用说明", lambda: gen_notice(p)),
    }
    outs = [(makers[s][0], makers[s][1]()) for s in sizes if s in makers]
    paths = []
    for name, im in outs:
        path = os.path.join(args.out, name + ".png")
        im.save(path)  # PNG 为无损格式，不接受 quality 参数
        paths.append(path)
        print("✓", path)
    print(f"标题（{len(title)}字）: {title}")


if __name__ == "__main__":
    main()
