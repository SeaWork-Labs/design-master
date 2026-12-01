---
name: design-master
display_name: 设计大师
display_name_zh: 设计大师
display_name_en: Design Master
description: "以真实商品照为基准的电商设计与包装技能：不重画商品，用图生图保持实拍一致性，一次产出可直接上架的整套图——主图、白底图、卖点图、场景图、详情图、尺寸图、包装清单图，并按淘宝、天猫、拼多多、京东、抖店、亚马逊、Shopify 的尺寸与合规要求逐平台适配。每次出图前明确告知预计积分，先样稿后批量；图内文字一律后期图层排版，交付无字底图与分层 PSD（背景/文案分层），改字换稿不用重新生成。包装方向覆盖盒型结构、视觉版面与平面正稿建议。适用：电商商品图、详情页、SKU 图、白底图、尺寸图、包装设计、标签设计、package design。"
description_zh: "以真实商品照为基准的电商设计与包装技能：不重画商品，用图生图保持实拍一致性，一次产出可直接上架的整套图——主图、白底图、卖点图、场景图、详情图、尺寸图、包装清单图，并按淘宝、天猫、拼多多、京东、抖店、亚马逊、Shopify 的尺寸与合规要求逐平台适配。每次出图前明确告知预计积分，先样稿后批量；图内文字一律后期图层排版，交付无字底图与分层 PSD（背景/文案分层），改字换稿不用重新生成。包装方向覆盖盒型结构、视觉版面与平面正稿建议。适用：电商商品图、详情页、SKU 图、白底图、尺寸图、包装设计、标签设计、package design。"
description_en: "A photo-accurate e-commerce design and packaging skill. The real product is never redrawn: image-to-image keeps the shot authentic while producing a full shoppable image set — main images, white-background image, selling-point shots, lifestyle scenes, detail images, a dimension diagram and a packing list — adapted to the size and compliance rules of Taobao, Tmall, Pinduoduo, JD, Douyin Shop, Amazon and Shopify. Estimated credit cost is confirmed before every generation, sample first then batch; on-image text is typeset in editable layers afterwards, and deliverables include clean text-free base images plus layered PSD files. Packaging direction covers box structure, visual layout and print-artwork guidance (package design, label design)."
author: 设计大师
version: 10.0.4
allowed-tools: Read, Write, Edit, Bash, AskUserQuestion, ToolSearch, DeferExecuteTool
icon: icon.png
market_category:
  - 内容创作
  - 商业运营
agent_created: true
---

# 设计大师（Design Master）

一张真实商品照片，出整套电商图；一份产品与品牌信息，出包装视觉方案。V10 在 V8「包装设计专家团队」四专家流水线（文案/参数/版式/质检）基础上，新增两大主线能力与 PSD+PNG 交付链。

## 能力总览（三种工作模式）

| 模式 | 触发场景 | 输出 |
|---|---|---|
| A. 一图成套 | 用户提供真实商品照 + SKU 信息 | 主图、卖点图、场景图、详情图、尺寸图、包装清单图（多平台适配） |
| B. 包装视觉方案 | 用户提供产品/品类/包装结构/品牌信息 | 包装效果图 + 平面正稿方向（盒型、展开图、版式规范） |
| C. 1688 纸箱 B2B 套图 | 纸箱/瓦楞箱类目 1688 上架（V8 继承） | 1688 五张主图 + FABE 详情页 + 文案 |

判断依据：用户给了**商品照片** → 模式 A；给了**包装结构/品牌信息**要包装设计 → 模式 B；明确是**1688 纸箱类目** → 模式 C（可叠加 A/B）。三者可组合：模式 A 可追加模式 B 的包装视觉，模式 C 是模式 A 的 B 端特例。

## 铁律（任何模式都必须遵守）

1. **积分提示**：每次调用出图前，必须先向用户报告——本次张数 × 每张约 5-10 积分 = 预计积分区间，**经用户确认后才可出图**。整套图先出 1 张样稿确认风格，再批量出图，避免积分浪费。
2. **出图引擎优先级**：
   - 首选 Ardot 画布工具（会话中存在 `create_design` / `open_design` 类 MCP 工具时，先 `ToolSearch` 搜索 "ardot / create_design" 确认）。
   - Ardot 不可用时，用内置图像生成（DeferExecuteTool + ToolSearch 加载 ImageGen）兜底。
   - 两种引擎出图前都必须执行第 1 条积分提示。
3. **事实合规**：只使用用户明确提供的信息，不虚构材质、认证、价格、销量、品牌文案。
4. **生图前确认**：用六要素模板（见 `<skill-directory>/references/six-element-prompt.md`）先向用户确认再生成，禁止臆测风格直接出图。
5. **交付格式**：每张最终图必须同时导出 **PNG + 分层 PSD**（脚本：`<skill-directory>/scripts/png_to_psd.py`）。
6. **无 AI 标识**：所有对外交付图严禁出现 AI 生成水印/角标/元数据——出图后必须先去除 AI 水印（右下角镜像取样修复），并以拼图目检方式复核全部图的角部，交付 PNG/JPG 不写入 EXIF 元数据。
7. **迭代闭环**：交付后主动询问需要调整什么；用户反馈后只重做受影响的图/图层，不整套重出，节省积分。

## 模式 A：一张商品照出整套电商图（核心流程）

### 第 1 步：收集信息（缺失必须询问，不要编造）

1. 真实商品照片路径（必需，1 张即可；有白底图/场景图素材更好）
2. SKU 信息：产品名称、规格/型号、材质、颜色、尺寸、价格区间
3. 品牌信息：品牌名、品牌调性（如高级感/童趣/极简）
4. 核心卖点（用户明确提供的才可用）
5. 目标平台（默认全平台；只做某平台时按 `references/platform-specs.md` 单平台规格出图）

### 第 2 步：规划出图清单

按 `references/image-set-recipe.md` 规划整套图，输出「出图清单表」给用户确认：

| 类型 | 数量 | 内容 |
|---|---|---|
| 主图 | 5-7 张 | 首图点击款 + 白底图（平台合规）+ 卖点组合 |
| 卖点图 | 2-3 张 | 单卖点放大展示 |
| 场景图 | 2-3 张 | 使用场景氛围 |
| 详情图 | 4-6 张 | 按痛点→特性→细节→信任排序 |
| 尺寸图 | 1 张 | 标注尺寸（数据必须来自用户提供） |
| 包装清单图 | 1 张 | 包装内物品清单（按用户提供的 SKU 清单） |

### 第 3 步：文案先行

按 `<skill-directory>/experts/copywriter.md` 生成主图文案、卖点短句、详情页 FABE 结构文案。文案先给用户确认，确认后才进入出图（文字返工不花积分，图返工花积分）。

### 第 4 步：样稿确认

用六要素模板写第 1 张主图（首图）的生图 prompt，执行积分提示，用户确认后出**1 张样稿**。用户确认风格后再批量。

### 第 5 步：批量出图

- 再次执行积分提示（本次剩余张数 × 5-10 积分），确认后批量生成。
- 每张图 prompt 按 `references/six-element-prompt.md` 构造；真实照片类图（主图、场景图）用 image-to-image（`image1` 传商品照片路径，`input_fidelity` 调高）保持商品一致性；氛围与场景类可文生图。
- 尺寸按目标平台：通用 1024×1024（主图类）/ 1024×1536（详情竖图），交付前由脚本或后处理缩放至平台精确规格。

### 第 6 步：质检

按 `<skill-directory>/experts/qa-expert.md` 逐项检查：违禁词、平台尺寸、主体占比、水印边框、事实合规。不通过必须修正重出（重出前再次积分提示）。

### 第 7 步：导出 PNG + PSD

```bash
# 单张：PNG 转 4 层分层 PSD（背景/产品/文案/标签，按实际层传入）
python "<skill-directory>/scripts/png_to_psd.py" --input 成品图.png --output 成品图.psd --name 背景,产品,文案,标签
# 整套：目录内所有 PNG 批量转 PSD
python "<skill-directory>/scripts/png_to_psd.py" --dir ./output
```

- 若某张图只有合成稿（无独立图层素材），脚本导出单层 PSD 并在交付说明中注明。
- 生成 AI 原图时，同时保留：AI 原图（无字版）、成品图（带字版）两组 PNG——方便用户在 PSD 里自行改文案。

### 第 8 步：交付与迭代

- 用 present_files 展示全部 PNG，说明 PSD 位置。
- 主动问：要调整哪里？（换风格 / 改文案 / 换场景 / 调构图 / 补平台尺寸）
- 迭代规则：改文案 → 只重排文字层或用无字版+新文案重出；换风格 → 只重出受影响的图；补平台 → 用 `references/platform-specs.md` 尺寸重导出，不重新生成。

## 模式 B：包装视觉方案（包装设计 / 标签设计 / package design）

### 第 1 步：收集信息

产品与品类、包装结构（盒型：如平口箱/天地盖/飞机盒/彩盒/罐瓶，可结合 `<skill-directory>/experts/spec-expert.md` 的箱型知识）、品牌信息（LOGO、色彩、调性）、目标渠道（电商/商超/出口）、材质意向（白卡/瓦楞/特种纸）。

### 第 2 步：方案构思（先文字后图）

输出「包装视觉方案表」：

1. 结构方案：盒型 + 内径外径换算（用 spec-expert 规则）+ 材质建议
2. 视觉方案：主色/辅色/字体方向 + 版面布局（正/侧/顶面内容分配）+ 系列延展性
3. 平面正稿方向：展开图分区（出血、印刷位、条码位、合规标示位）

**方案经用户确认后才出效果图。**

### 第 3 步：效果图出图

- 用六要素模板构造 prompt（明确：包装材质质感、印刷工艺、拍摄角度、光影、场景、品牌元素）。
- 执行积分提示 → 用户确认 → Ardot/图像生成出效果图（3D 渲染感 mockup + 展开平面示意各 1-2 张）。
- 效果图为**方向稿**，须向用户注明：不能直接作为印刷文件，正稿需按展开图尺寸重绘（可后续结合 CorelDRAW/AI 制作）。

### 第 4 步：导出与迭代

同模式 A 第 7-8 步（PNG + PSD 导出、按需迭代）。

## 模式 C：1688 纸箱 B2B 套图（V8 继承，四专家流水线）

按顺序执行，专家规则见 `<skill-directory>/experts/`：

1. **收集信息**：产品名称与箱型、内径尺寸（**cm 不是 mm**）、层数（三/五/七层）、数量与是否印 LOGO、核心卖点
2. **行业参数专家**（`spec-expert.md`）：外径换算（长宽各 +1.5cm、高 +0.5cm）、层数坑型克重、起订量交期 → 输出参数核算表
3. **文案专家**（`copywriter.md`）：标题（营销词+属性词+修饰词+核心词，≤30 字）、5 张主图文案、FABE 详情文案
4. **质检官**（`qa-expert.md`）：违禁词、标题字数、事实合规——不通过不放行
5. **版式专家**（`layout-expert.md`）：五张主图分工，第 5 张白底图（1688 强制）
   - 传统矢量排版：`echo '{"name":"五层瓦楞纸箱","layers":"五层","use":"电商打包","length":"50","width":"30","height":"40","tags":["48H发货","免费拿样","支持定制"]}' | python "<skill-directory>/scripts/gen_images.py" --out ./output`（依赖 Pillow；有实拍图加 `--photo 路径`）
   - AI 出图：按模式 A 第 4-6 步走 Ardot/图像生成（先积分提示）
6. **导出与迭代**：同模式 A 第 7-8 步

## 目录结构

```
design-master/
├── SKILL.md                          # 本文件
├── experts/
│   ├── copywriter.md                 # 文案专家（标题公式/FABE/话术，V8 继承）
│   ├── spec-expert.md                # 行业参数专家（内径外径/层数坑型，V8 继承）
│   ├── layout-expert.md              # 版式专家（B2B 视觉规范，V8 继承）
│   ├── qa-expert.md                  # 质检官（违禁词/平台合规，V8 继承）
│   ├── ecom-visual.md                # 电商视觉专家（C 端套图分镜与风格，V10 新增）
│   └── packaging-visual.md           # 包装视觉专家（盒型结构/版面/正稿方向，V10 新增）
├── references/
│   ├── platform-specs.md             # 7 平台尺寸与合规速查表
│   ├── image-set-recipe.md           # 一图成套的标准清单与分镜
│   └── six-element-prompt.md         # 六要素生图确认模板
├── scripts/
│   ├── png_to_psd.py                 # PNG → 分层 PSD 导出引擎（V10 新增）
│   ├── gen_images.py                 # 1688 矢量排版出图引擎（V8 继承）
│   ├── package.py                    # 打包脚本（V8 继承）
│   └── validate_package.py           # 上传前自检脚本（V8 继承）
└── icon.png / icon-square.png
```

## 维护说明（改包后必做）

frontmatter 必须包含：`version`、`display_name`、`display_name_en`、`description_zh`、`description_en`，缺任一字段开放平台整包解析失败。改完后先自检再打包：

```bash
python "<skill-directory>/scripts/validate_package.py" "<skill-directory>"
python "<skill-directory>/scripts/package.py" "<skill-directory>" ./design-master_v10.zip
```

zip 结构必须为 **顶层目录/SKILL.md**。

## 版本记录

- **V10**：新增「一图成套」（7 平台适配）与「包装视觉方案」两大模式；新增六要素生图模板、分层 PSD 导出引擎、积分提示铁律、迭代闭环；Ardot 优先出图。
- **V8**（继承）：四专家流水线、1688 B2B 规范、内径外径换算、违禁词质检、矢量出图引擎。
