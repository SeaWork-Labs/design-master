#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
png_to_psd.py — 设计大师 V10 分层 PSD 导出引擎

将 PNG（成品图 / 无字版 / 图层素材）导出为 Photoshop 可直接编辑的分层 PSD。
纯 Python 实现（仅依赖 Pillow），PackBits RLE 压缩，无需 psd-tools / pytoshop。

用法：
  1) 单层导出（成品图 PNG -> 单层 PSD）：
     python png_to_psd.py --input 成品图.png --output 成品图.psd

  2) 分层导出（按 图层文件 + 图层名 导出，顺序 = 从底层到顶层）：
     python png_to_psd.py --input 成品图.png \
         --layers 背景.png,产品.png,文案.png,标签.png \
         --names 背景,产品,文案,标签 \
         --output 成品图.psd
     （--input 为合成预览底图，用作 PSD 的合并预览；无独立图层素材时省略 --layers 即单层导出）

  3) 目录批量（目录内所有 PNG 各转一份同名单层 PSD）：
     python png_to_psd.py --dir ./output

图层命名支持中文（写入 luni Unicode 名称块）。
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image


# ---------------- PackBits (PSD RLE compression = 1) ----------------

def packbits(data: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        # find run
        j = i
        while j < n - 1 and data[j] == data[j + 1] and j - i < 127:
            j += 1
        if j > i:
            out.append(257 - (j - i + 1))  # -(run_len-1) as signed byte
            out.append(data[i])
            i = j + 1
            continue
        # literal run until next repeat of length >= 3 (or 2 at end)
        j = i
        while j < n - 1 and j - i < 127 and not (data[j] == data[j + 1]):
            j += 1
        if j < n - 1 and j - i < 127 and j + 1 < n and data[j] == data[j + 1]:
            pass  # j points at last literal before a run
        out.append(j - i)  # (count-1) literal header
        out.extend(data[i:j + 1])
        i = j + 1
    return bytes(out)


def encode_channel_rows(rows: list) -> bytes:
    """rows: list of packed row bytes. Returns the RLE payload (row-count table
    + packed rows), without the 2-byte compression marker."""
    table = b"".join(struct.pack(">H", len(r)) for r in rows)
    return table + b"".join(rows)


def channel_payload(plane: bytes, width: int) -> bytes:
    rows = [packbits(plane[y * width:(y + 1) * width]) for y in range(len(plane) // width)]
    return encode_channel_rows(rows)


# ---------------- PSD building blocks ----------------

def pascal_name(name: str, encoding: str = "utf-8") -> bytes:
    raw = name.encode(encoding, errors="replace")[:255]
    pad = (4 - (len(raw) + 1) % 4) % 4
    return bytes([len(raw)]) + raw + b"\x00" * pad


def luni_block(name: str) -> bytes:
    u = name.encode("utf-16-be")
    pad = (4 - len(u) % 4) % 4
    data = struct.pack(">I", len(name)) + u + b"\x00" * pad
    return b"8BIM" + b"luni" + struct.pack(">I", len(data)) + data


def layer_record(name: str, bbox, channels, blend=b"norm", opacity=255, visible=True):
    """channels: list of (channel_id, payload_bytes) in record order."""
    top, left, bottom, right = bbox
    chan_infos = b"".join(
        struct.pack(">hI", cid, 2 + len(payload)) for cid, payload in channels
    )
    flags = 8 if visible else 2  # bit3=1 marks 'useful info' while bit1 clear = visible
    extra = (
        struct.pack(">I", 0)          # layer mask data length = 0
        + struct.pack(">I", 0)        # blending ranges length = 0
        + pascal_name(name, "ascii")
        + luni_block(name)
    )
    return (
        struct.pack(">iiii", top, left, bottom, right)
        + struct.pack(">H", len(channels))
        + chan_infos
        + b"8BIM" + blend
        + bytes([opacity, 0, flags, 0])
        + struct.pack(">I", len(extra))
        + extra
    )


def build_psd(width: int, height: int, layers, composite_rgb: Image.Image) -> bytes:
    """layers: list of dicts (bottom -> top order):
    {"name": str, "image": PIL RGBA Image, "bbox": (top,left,bottom,right)}"""
    header = (
        b"8BPS" + struct.pack(">H", 1) + b"\x00" * 6
        + struct.pack(">H", 3)               # composite channels: RGB
        + struct.pack(">II", height, width)
        + struct.pack(">HH", 8, 3)           # depth 8, RGB mode
    )
    out = bytearray(header)
    out += struct.pack(">I", 0)              # color mode data
    out += struct.pack(">I", 0)              # image resources

    # ---- layer info ----
    records = bytearray()
    channel_data = bytearray()
    for lyr in layers:
        img = lyr["image"]
        r, g, b, a = img.split()
        ch_order = [(0, r), (1, g), (2, b), (-1, a)]
        chans = []
        for cid, plane in ch_order:
            chans.append((cid, channel_payload(plane.tobytes(), width)))
        records += layer_record(lyr["name"], lyr["bbox"], chans)
        for _, payload in chans:
            channel_data += struct.pack(">H", 1) + payload  # compression=1 (RLE)

    layer_info = struct.pack(">h", len(layers)) + bytes(records) + bytes(channel_data)
    # 段内容 = [Layer info 长度字段 4B][Layer info][全局蒙版长度字段 4B，=0]
    layer_mask_section = (
        struct.pack(">I", len(layer_info) + 8)
        + struct.pack(">I", len(layer_info))
        + layer_info
        + struct.pack(">I", 0)
    )
    out += layer_mask_section

    # ---- composite (merged preview) ----
    # RLE 合成数据结构：压缩标记 + 所有通道的行长度表(height*channels 项) + 各通道打包数据
    comp = composite_rgb.convert("RGB")
    packed_planes = []
    for plane in comp.split():  # R, G, B
        packed_planes.append([packbits(plane.tobytes()[y * width:(y + 1) * width])
                              for y in range(height)])
    table = b"".join(struct.pack(">H", len(row)) for rows in packed_planes for row in rows)
    packed_all = b"".join(b"".join(rows) for rows in packed_planes)
    out += struct.pack(">H", 1) + table + packed_all   # compression=1 (RLE)
    return bytes(out)


# ---------------- high level helpers ----------------

def fit_to_canvas(img: Image.Image, width: int, height: int) -> Image.Image:
    if img.size == (width, height):
        return img
    print(f"  [警告] 图层尺寸 {img.size} != 画布 {(width, height)}，已自动缩放", file=sys.stderr)
    return img.resize((width, height), Image.LANCZOS)


def export_single(png_path: Path, psd_path: Path):
    img = Image.open(png_path)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    w, h = img.size
    psd = build_psd(
        w, h,
        [{"name": Path(psd_path).stem, "image": img, "bbox": (0, 0, h, w)}],
        img,
    )
    psd_path.write_bytes(psd)
    print(f"  [OK] {png_path.name} -> {psd_path.name}（单层，{len(psd)//1024} KB）")


def export_layered(composite_path: Path, layer_files: list, names: list, psd_path: Path):
    """layer_files / names 顺序：从底层到顶层。"""
    base = Image.open(composite_path)
    if base.mode != "RGBA":
        base = base.convert("RGBA")
    w, h = base.size
    layers = []
    for f, name in zip(layer_files, names):
        img = fit_to_canvas(Image.open(f).convert("RGBA"), w, h)
        layers.append({"name": name, "image": img, "bbox": (0, 0, h, w)})
    psd = build_psd(w, h, layers, base)
    psd_path.write_bytes(psd)
    print(f"  [OK] {psd_path.name}（{len(layers)} 层：{' / '.join(names)}，{len(psd)//1024} KB）")


def main():
    ap = argparse.ArgumentParser(description="PNG -> 分层 PSD 导出（设计大师 V10）")
    ap.add_argument("--input", help="成品图 PNG（合成预览底图）")
    ap.add_argument("--output", help="输出 PSD 路径")
    ap.add_argument("--layers", help="图层 PNG 列表，逗号分隔，顺序=从底层到顶层")
    ap.add_argument("--names", help="图层名列表，逗号分隔，与 --layers 一一对应")
    ap.add_argument("--dir", help="批量模式：目录内所有 PNG 转同名 PSD")
    args = ap.parse_args()

    if args.dir:
        d = Path(args.dir)
        pngs = sorted(d.glob("*.png"))
        if not pngs:
            print(f"目录 {d} 下没有 PNG", file=sys.stderr)
            sys.exit(1)
        print(f"批量转换 {len(pngs)} 张：")
        for p in pngs:
            export_single(p, p.with_suffix(".psd"))
        return

    if not args.input or not args.output:
        ap.error("需要 --input 与 --output（或使用 --dir 批量模式）")

    inp = Path(args.input)
    outp = Path(args.output)
    if args.layers:
        layer_files = [s.strip() for s in args.layers.split(",") if s.strip()]
        names = [s.strip() for s in (args.names or "").split(",") if s.strip()]
        if len(names) != len(layer_files):
            ap.error("--names 数量必须与 --layers 一致")
        export_layered(inp, layer_files, names, outp)
    else:
        export_single(inp, outp)


if __name__ == "__main__":
    main()
