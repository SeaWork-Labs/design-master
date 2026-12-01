# 六要素生图确认模板（six-element-prompt）

每次出图前，用本模板向用户确认（缺项询问或给建议项让用户选，不臆测）。确认完成后再拼装成生图 prompt。

## 六要素

| 要素 | 要确认什么 | 示例 |
|---|---|---|
| ① 主体 | 什么商品、什么状态（未拆封/使用中/特写）、是否保留照片原样 | 「保温杯，照片原样，直立居中」 |
| ② 场景 | 背景与环境（纯色棚拍/居家/户外/桌面） | 「浅灰影棚背景，微渐变」 |
| ③ 构图 | 主体占比、视角（正视/45°/俯拍）、留白位置（文字区） | 「主体占 60%，正视，右侧留白 25% 放文案」 |
| ④ 风格 | 品牌调性 + 色彩（参考 ecom-visual.md 风格表） | 「高级感，莫兰迪灰背景，深蓝点缀」 |
| ⑤ 光影 | 光源方向、质感（柔光/硬光/逆光） | 「柔光箱均匀布光，杯身高光干净」 |
| ⑥ 文案位 | 图内文字内容（用户提供）、位置、无字版还是成品版 | 「主文案『24小时保温』，右下小字规格；先出无字版」 |

## 拼装示例（ImageGen prompt）

```
A stainless steel vacuum thermos photographed upright and centered on a
light-gray studio background with a subtle gradient, product occupies
60% of frame viewed from the front, 25% clean negative space on the
right reserved for text, premium minimalist style with Morandi-gray
palette and a deep-blue accent line, soft studio softbox lighting with
clean highlights on the steel body, photorealistic commercial product
photography, no text, no watermark
```

## 构造规则

1. 有商品照 → image-to-image：prompt 描述**改动部分**（背景/场景/光影），并写明 "keep the product exactly as in the reference photo, same shape, color and proportions"；`input_fidelity: high`
2. 无商品照的纯氛围图 → 文生图：六要素全量写入
3. 图内禁止 AI 生成文字：加 "no text, no letters, no watermark"；文字在 PSD 层完成
4. 中文品牌词/文案词**不要**塞进英文 prompt——AI 会画成乱码，靠后期图层解决
5. 包装效果图额外加：材质质感词（matte laminated white cardboard / textured kraft）、工艺词（gold foil logo, spot UV）、视角词（45-degree hero shot / top-down flat lay / three-box stack）

## 确认话术模板

> 按六要素确认这次出图：
> ① 主体：…（照片原样 / 需要调整处）
> ② 场景：…
> ③ 构图：…
> ④ 风格：…
> ⑤ 光影：…
> ⑥ 文案位：…（出无字版 + 成品版）
> ⚠️ 本次出图 N 张，每张约 5-10 积分，预计消耗 N×5 ~ N×10 积分。确认后开始生成。

确认通过后才调用出图；用户调整任一要素 → 更新后重新确认（不出图不扣积分）。
