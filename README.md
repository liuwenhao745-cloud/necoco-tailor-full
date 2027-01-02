# Necoco Tailor Full 0.6.3

**CBBE / CBBE 3BA（含 UniBoob 束胸参考）/ UBE 2.0（含 UniBoob 束胸）服装 → 完整 Necoco 的一步批量转换工具。**

**中文** | [English](README_EN.md)

发布包下载 / Downloads: [GitHub Releases](https://github.com/liuwenhao745-cloud/necoco-tailor-full/releases)

**0.3.0 新增**：已安装的普通 **UBE 2.0** 服装现在也能在同一个 GUI / CLI 里转换为完整 269 滑块 Necoco 项目（使用上一版 Necoco Tailor 0.1.0 的 kNN 滑块传递路径）。

**0.4.0 新增**：**UniBoob（束胸）参考模式** —— 对原本全包裹胸部的 CBBE/3BA 上衣/衬衫/紧身衣/连衣裙，可按 UBE 的 UniBoob 参考把两乳之间的布料拉平，生成跨胸桥接的束胸版；仍输出 Necoco 项目并保留 Necoco 滑块、权重与抗穿模。

**0.5.0 新增**：**UBE 2.0 输入也支持 UniBoob 束胸** —— 对已经安装在 UBE 2.0 上的胸口覆盖上衣/连衣裙，第四来源 `UBE 2.0 → Necoco（UniBoob 束胸）` 会按 `UBE 2.0 Uni_everything` 参考重塑胸部布料，同时原样保留原有 UBE 滑块数据，并继续补全缺失的 Necoco 滑块。

**0.6.3 修复**：

- **高跟鞋子脚型匹配修复**：旧的高跟检测只尝试平脚和 `HiHeelz_CBBE` 100%。Dark Mage 的 `Thraja_heels` 实际需要约 **60%** 高跟：平脚时脚与源 3BA 脚的平均偏差为 **3.752**，100% 时为 **2.371**，旧条件（`<1.5` 且小于平脚的一半）全部拒绝，导致输出里的 UBE 脚保持平脚而鞋子仍是高跟造型——进游戏后脚没有穿进鞋里，鞋子看起来像散开的部件。现在会先测试 100% 高跟，不符合时再以 5% 步长拟合 **20%–95%** 的半高跟高度；`Thraja_heels` 自动选择 **60%**，平均偏差降到 **0.148**，脚底高度与源 3BA 脚基本一致。Fairy Queen `shoes1`/`shoes2` 选择 **100%**，偏差约 **0.353**。
- **旧结果仍要重转、重建并收集**：本次修复改变的是项目生成逻辑；已存在的 0.6.2 高跟工程不会自动改变。请用 0.6.3 重转相关服装（新版转换默认强制重转），再在 BodySlide 重建并用“收集构建结果”。高跟高度会烘焙进 UBE `Feet` 形状，生成的工程不再保留可把脚改回平脚的 `HiHeelz_CBBE` 滑块。
- `ubecore/make_projects.py` 的转换方法版本从 5 升到 6；日志现在写出实际采用的高跟高度，例如 `HEELS (feet fit 0.148, heel 60%)`。
- 新增 `tests/test_heel_fit.py`：验证平脚不会被误判为高跟、Dark Mage `Thraja_heels` 选择 60%、Fairy Queen `shoes1`/`shoes2` 选择 100%，并在隔离输出中确认 `Feet` 形状与源 3BA 脚对齐且不再生成 `HiHeelz_CBBE` 滑块。

**0.6.2 修复**：

- **身体完整保证**：CBBE/3BA UniBoob 工程不再对身体（`BaseShape` 等 UBE 身体部件）做任何静态隐藏（当前 Cinder 测试中普通转换隐藏 25309 个 `BaseShape` 顶点，UniBoob 为 0）。身体几何、身体滑条和裸体保持原样，身体部位不会因服装压平而缺失。身体超出束胸时表现为穿出，可用 `Necoco UniBoob Scale` 放大服装覆盖。脚和手的隐藏保持普通转换行为。
- **修复普通转换后下体/身体消失**：普通转换判断“哪些 UBE 身体顶点可以不显示”时，原来只对照了 3BA 主身体，漏掉了 `3BA_Vagina`、`3BA_Anus` 两个补洞部件，导致 UBE 身体的阴部/肛门区域被静态隐藏（1337 个顶点）。Fairy Queen 上衣、Dark Mage 紧身衣等不遮盖该区域的服装进游戏后下体消失。现在对照完整身体（含这两个部件），阈值由 1.2 放宽到 1.5，这两套服装不再隐藏任何身体顶点。此前转换过的普通模式服装需要重新转换、重建 BodySlide 并收集才会生效。
- **束胸中线不再鼓出**：`Necoco UniBoob` 拉到 100 时，前中线不再高于外侧胸部。此前平胸或 Big 预设下中线比两侧高约 0.8（前突约 1.1），修正后中线与两侧齐平（前突约 0.3）；大胸预设（`UBE_YOIL`）下中线比两侧低约 0.6，没有凹陷。
- **三个滑块默认都是 0（普通贴身）**：`Necoco UniBoob`、`Necoco UniBoob Smooth`、`Necoco UniBoob Scale` 的默认值都为 0。要得到束胸效果，在 BodySlide 中把 `Necoco UniBoob` 调到 100；`Smooth`、`Scale` 按需调节，不再预设 100/60/10。
- `Necoco UniBoob Scale`：0–100，绕胸部中心 (0, 0, 92) 放大（前后、左右、上下都有分量），用于手动增加胸部衣物覆盖。`Necoco UniBoob Smooth` 与 `Scale` 都会增加前中线体积，束胸需要平整时保持为 0 或调小。三个滑块都只作用于服装形状，不改身体。
- **多进程转换**：命令行 `convert --workers N`，或设置项 `convert_workers`（默认 1）。多进程的输出与单进程逐字节一致（已测试普通与 UniBoob 两种模式）。每个进程都会加载参考数据，内存占用随进程数增加，建议从 2 开始。
- **所有转换默认强制重转**：GUI 的“全部转换”和 CLI 的 `convert`（全部来源）现在默认重新转换已转换项并覆盖同名项目，等同于默认带 `--redo`；`--redo` 仍兼容。需要跳过已转换项时，CLI 用 `--no-redo`，GUI 勾“只看待转换”或使用“只选待处理”。UBE 普通来源中已有完整滑块（ready）的项仍会跳过。
- 版本 0.6.2，`UNIBOOB_VERSION = 8`。旧 UniBoob 记录（`uniboob_version < 8`）自动待重转；用 0.6.2 之前生成、版本号同为 8 的项目不会被自动标记，但现在转换默认会强制重转它们（无需再加 `--redo`；要跳过时用 `--no-redo` 或 GUI 的待处理筛选）。

**0.6.1 修复**：

- **保证身体胸部完整**：不再额外隐藏、收回或移动内置 `BaseShape` 的胸部顶点。0.6.0 为防穿出而隐藏胸前身体顶点的逻辑已完全移除；身体几何与原有身体滑条保持原样。原身体从束胸衣中穿出不再自动处理（用户已确认可接受）。
- **新增胸部衣物缩放滑块 `Necoco UniBoob Scale`**：0–100，默认 **0**。只作用于服装前胸，以胸部中心约为原点缩放：0 = 保持当前 5.2 胸部衣物大小，100 = 最大放大（约 +150% 缩放量），用于手动放大衣服、改善身体穿出/覆盖问题。可在 BodySlide 输入高于 100 的数值继续放大。
- 保留两个已有滑块：`Necoco UniBoob`（0–100，默认 100；0 = 普通贴身基础，100 = 5.2 完整束胸）与 `Necoco UniBoob Smooth`（0–100，默认 60；向前 Y 中线平滑，不做内收）。
- 三个滑块都只作用于服装形状，不改身体。旧 UniBoob 记录（`uniboob_version < 7`）自动待重转。

**0.6.0 新增（历史；其中额外隐藏胸前身体顶点的做法已在 0.6.1 移除）**：

- **身体按 0.5.3：保持 UBE Necoco 原身体**：内置 `BaseShape` 的 32,512 个顶点几何与普通转换一致，仍引用普通 `UBE SE 2.0 - Necoco Body.osd`，不写自定义 UniBoob 身体 OSD，不改身体滑条和裸体。只有被束胸衣覆盖、本来就不可见的 `BaseShape` 胸部顶点在 BodySlide 构建时额外隐藏。
- **服装按 0.5.2：完整束胸衣型**：CBBE/3BA UniBoob 服装使用 0.5.2 的完整 `UBE 2.0 Uni_everything` 参考场和束胸滑条映射。
- **两个可在 BodySlide 调节的服装滑块**（`CBBE / 3BA → Necoco（UniBoob 束胸参考）` 项目）：
  - **`Necoco UniBoob`**：0–100，默认 **100**。基础几何 0 = 普通 CBBE/3BA → Necoco 贴身，100 = 5.2 完整束胸；大胸预设下服装仍使用 5.2 束胸滑条响应。只作用于服装，不改 `BaseShape`。
  - **`Necoco UniBoob Smooth`**：0–100，默认 **60**。0 = 5.2 原始中缝，100 = 最强的向前（Y）中线平滑（约 1 cm）；不做向内（X）收，也不改身体。
  - 两个滑块只写入服装形状的局部 OSD。BodySlide 预设没有列出它们时，会自动使用默认值（100 / 60）；可在 BodySlide 滑块列表中搜索 `Necoco UniBoob` 调整。
- 这两个滑块加在 CBBE/3BA UniBoob 生成的项目中；`UBE 2.0 → Necoco（UniBoob）` 输入模式保持原有行为。
- 旧 UniBoob 记录（`uniboob_version < 6`）会自动待重转。

**0.5.5 修复（历史）**：

- **身体保持原样**：内置 `BaseShape` 的 32,512 个顶点几何与普通转换完全一致，继续引用普通 `UBE SE 2.0 - Necoco Body.osd`；不写自定义 UniBoob 身体 OSD，不改身体滑条。
- **服装恢复 0.5.2 的束胸衣型**：CBBE UniBoob 服装重新使用 0.5.2 的完整 `UBE 2.0 Uni_everything` 参考场和束胸滑条映射，不再是 0.5.3/0.5.4 的“原身体衣服 + 局部 Y 桥接”。
- **胸口更平滑**：服装局部滑条在保留 5.2 映射的基础上，只在胸前中线增加向前（Y）的平滑桥接；不做向内（X）收。大胸预设下左右布片不再互相穿插，中线更平顺。
- **大预设不穿出**：因为身体保持原样、衣服是更贴身的 5.2 束胸，BodySlide 构建时会额外隐藏被衣服完全覆盖的 `BaseShape` 胸部顶点（只删除不可见的覆盖区，不修改身体几何、不修改身体 OSD；露出的上胸、颈部、手臂和裸体不变）。这样既不会皮肤穿出，也不会再出现两种材质在中线交叉。
- 重新用真实 `UBE Burger_Necoco` 预设和实际贴图检查；旧 UniBoob 记录（`uniboob_version < 5`）会自动待重转。

**0.5.4 修复（历史）**：

- **修复衣服中线交叉折叠**：0.5.3 在大胸预设下给服装中线额外加了 X 向内收，左右布片会在中间互相压过。0.5.4 完全移除了内收，只保留平滑的前移（Y）中心桥接；布片在中线相接但不再交叉。身体仍然完全保持原样。
- 复现并使用了你实际构建的 `UBE Burger_Necoco` 预设检查；新版本在该预设下也不再有内收造成的交叉折叠。
- 旧 UniBoob 记录（`uniboob_version < 4`）会自动待重转。

**0.5.3 修复（历史；其中中线内收桥接已在 0.5.4 移除）**：

- **衣服里的身体完全保持原样**：撤回了 0.5.2 对内置 `BaseShape` 的几何与滑条修改。`BaseShape` 现在与普通 Necoco 转换完全相同，仍引用普通的 `UBE SE 2.0 - Necoco Body.osd`；不再写入自定义 UniBoob 身体 OSD。角色裸体和衣服里的身体都不被束胸处理。
- **只有衣服变化**：CBBE UniBoob 只对服装几何使用较温和的中线桥接（不压扁两侧外轮廓，也不前推成整块），并在服装自己的局部 OSD 中：保留原身体的左右胸部生长以保证覆盖，只为胸口中线增加适度的前移和内收过渡。大胸预设下衣服不再像一整块突出，也不会修改身体的胸型。
- **旧记录自动待重转**：0.5.2 及更早的 UniBoob 记录（`uniboob_version < 3`）会自动视为旧的普通转换，请用 0.5.3 重转并重建。
- 构建模拟器已修正 zap 顶点处理，并与用户 0.5.2 的真实 BodySlide 构建输出逐形状校验一致（顶点数、顶点位置一致）。

**0.5.2 修复（历史；其中对身体 BaseShape 的修改已在 0.5.3 撤回）**：

- **修正胸部方向：0.5.1 的“前胸”判断把 Y 轴用反了**。角色正面是 **+Y**，0.5.1 却把 Y<1 当作前胸，实际改的是背面，所以正面束胸没有生效，大胸身形下自然看不出区别。0.5.2 改为按 **+Y 正面** 计算，并且背部、腹部、头部、四肢保持普通 Necoco 目标。
- **大胸预设不再把束胸撑开**：CBBE UniBoob 现在同时重写服装和内置 `BaseShape` 的胸部滑条数据。共同滑条使用 `UBE 2.0 Uni_everything` 的束胸 OSD 变形；Necoco 独有的胸部滑条在前胸冻结；非胸口继续使用普通 Necoco 数据。实测 `UBE_YOIL` 与 `Big` 预设下，服装和 `BaseShape` 都与束胸参考的胸型接近，不再恢复普通大胸的深乳沟。
- 0.5.2 曾把内置 `BaseShape` 也改成束胸；该行为已在 0.5.3 撤回。
- **旧 UniBoob 项目自动视为待重转**：0.5.2 的 UniBoob 转换记录写入 `uniboob_version = 2`。0.5.1 及更早的 UniBoob 记录会被当作尚未按新版转换，请在 0.5.2 中重新转换并重建。

**0.5.1 修复（历史；其中“前胸”方向问题已在 0.5.2 修正）**：

- **避免重复转换已构建的衣服**：CBBE UniBoob 转换固定优先使用原 CBBE/3BA BodySlide 项目的干净 `ShapeData` 源 NIF；普通 CBBE 模式对清单中已经转换过的项目重转时也使用干净源；另外如果当前游戏网格已经是 UBE/Necoco 转换结果（带 UBE 皮肤的 `BaseShape`），也会自动回退到干净源，而不是把旧转换结果再转换第二次。这修复了“重建/再转换后身体完全不对、背部凹陷”的问题。
- 0.5.1 的“仅前胸”混合使用了错误的 Y 轴方向（实际作用于背面），因此当时的正面束胸指标无效；该问题已在 0.5.2 修正。

和 UBE Tailor 相比省掉了这些步骤：

- 不用先跑 UBE Tailor，再另开 Necoco Tailor；
- 不用生成/勾选 `UBE Tailor.esp` 或其它插件；
- 不用在 ESP 里重定向 armor addon；
- 不用手动新建/启用输出模组（MO2 关闭时工具自动置顶启用）；
- 转换结果沿用原服装的 mesh 路径，直接在置顶输出模组里覆盖；内置 BodySlide 构建/收集/自动构建。
- **自动把裸体统一到 UBE Necoco**：自动生成两个裸体 BodySlide 项目（标准 `FemaleBody` + `!UBE\Body\femalebody_tangent`），随服装一起构建、校验并写入输出模组；自动处理输出模组置顶与 3BA 身体包冲突。
- **普通 UBE 2.0 服装 → 完整 Necoco（0.3.0）**：在 GUI 顶部“转换来源”选择 `UBE 2.0 → Necoco`（或 CLI `--source ube`），为已有 UBE BodySlide 项目补全缺失的 Necoco 滑块；与 CBBE/3BA 转换共用输出模组、`Necoco Full Conversions` 组和统一裸体工作流。
- **UniBoob 束胸参考（0.4.0）**：在 GUI 顶部“转换来源”选择 `CBBE / 3BA → Necoco（UniBoob 束胸参考）`（或 CLI `--source uniboob`）。对原本全包裹胸部的上衣/连衣裙，使用 UBE 2.0 的 UniBoob 参考（默认 `UBE 2.0 Uni_everything`）把胸前衣物重塑为跨胸桥接的束胸版；仍输出 Necoco 项目，继续使用 Necoco 269 滑块、权重和抗穿模。详见下方“UniBoob 束胸参考转换（0.4.0 新增）”。
- **UBE 2.0 服装的 UniBoob 束胸（0.5.0）**：在 GUI 顶部“转换来源”选择第四项 `UBE 2.0 → Necoco（UniBoob 束胸）`（或 CLI `--source ube-uniboob`）。只重塑胸口附近的布料，不重建整件衣服；原有 UBE 滑块数据保留并补全缺失的 Necoco 滑块。详见下方“UBE 2.0 → Necoco（UniBoob 束胸，0.5.0 新增）”。

> CBBE/3BA 输入使用 **Desertravel / UBE Tailor** 的 GPLv3 转换引擎（适配版）完成几何 conform、Necoco 身体/脚/手添加、权重、抗穿模和滑块传递；目标身体是 **Necoco 269 滑块身体**，输出路径是原服装路径，并去掉了插件/重定向步骤。UBE 2.0 输入的普通模式使用上一版 Necoco Tailor 0.1.0 的 kNN 滑块传递，只补全滑块、不重做几何或权重；新增的 UBE UniBoob 模式只重塑胸部布料并原地改写顶点，权重、UV、材质、SMP/HDT 等保持不动。详见 `CREDITS.md` / `LICENSE`。

---

## 支持范围

| 来源 | 说明 |
|---|---|
| **CBBE / CBBE 3BA / 3BBB 女性服装** ✅ | 优先支持已有 CBBE/3BA BodySlide 项目（OSP + ShapeData）的服装；当前环境扫描到 676 个 |
| 没有 CBBE/3BA BodySlide 项目的 vanilla/SOS/SAM 等服装 | 可取消勾选“只看已有 CBBE/3BA BodySlide 项目”后显示；会调用 UBE Tailor 的 stage 1（先生成 CBBE 3BA 项目）；该路径未在本轮实测 |
| 目标身体 | 只支持 **Necoco Body for UBE 2.0 (Regular Repack 1.1.1)**，269 有效滑块（含 4 个 Auto、TIANTIANQUAN、14 个 Necoco 专属、28 社区滑块） |
| **UniBoob 束胸版（0.4.0 新增）** ✅ | GUI 顶部“转换来源”选 `CBBE / 3BA → Necoco（UniBoob 束胸参考）`，或 CLI `--source uniboob`。适用于原本全包裹胸部、希望变成束胸/UniBoob 版型的 CBBE/3BA 上衣/衬衫/紧身衣/连衣裙；几何拟合到 UBE 2.0 的 UniBoob 参考（默认 `UBE 2.0 Uni_everything`），仍输出 Necoco 项目与 269 滑块 |
| 男性 / Skyrim LE / FO4 | ❌ 不支持 |
| **已在 UBE 2.0 上的普通服装** ✅（0.3.0 新增） | GUI 顶部“转换来源”选 `UBE 2.0 → Necoco`，或 CLI `--source ube`。使用上一版 Necoco Tailor 0.1.0 的 kNN 滑块传递，只补全缺失的 Necoco 滑块，不重做几何/权重。需要已有已安装的 UBE BodySlide SliderSet；UBE 自带的 Preview / SoS / TNG / 碰撞 / 男性附件会自动排除 |
| **已在 UBE 2.0 上的服装 + UniBoob 束胸（0.5.0 新增）** ✅ | GUI 顶部“转换来源”选第四项 `UBE 2.0 → Necoco（UniBoob 束胸）`，或 CLI `--source ube-uniboob`。适用于覆盖胸口、希望变成束胸版型的 UBE 2.0 上衣/衬衫/紧身衣/连衣裙；按 `UBE 2.0 Uni_everything` 重塑胸部布料，保留原 UBE 滑块并补全缺失的 Necoco 滑块 |

需要已安装/启用：

- UBE 2.0 + 它的 **Conversion references**（3BA to UBE 2.0）→ 用于 CBBE/3BA → UBE 基准面；
- CBBE 与 UBE 的 UniBoob 模式均需 Conversion references 中的 `UBE 2.0 Uni_everything` 参考（默认；其它已安装的 UBE UniBoob 参考可通过 `uniboob_ref` / `--uniboob-ref` 指定，未在本轮测试）；
- UBE UniBoob 模式还读取 UBE 2.0 自带的 `UBE SE 2.0 Release Body / Release Feet / Release Hands` 与 `3BA to UBE 2.0` 参考作为普通 UBE 侧参数化；
- CBBE 3BA (3BBB) 的 `CBBE 3BA Ref.nif`；
- Necoco Repack 1.1.1 身体/脚/手；
- BodySlide and Outfit Studio 6.2+；MO2 profile。

只转换 UBE 2.0 服装时（包括 UBE UniBoob 模式），不需要 CBBE 3BA 参考文件：普通模式只读取目标 Necoco 身体和源 UBE SliderSet/ShapeData；UniBoob 模式使用 UBE 2.0 的 Release 身体与 `3BA to UBE 2.0` / UniBoob 转换参考建立胸部位移场。若同时使用 CBBE/3BA 路径，则仍需上面的全部参考。

---

## 快速开始

1. 解压到游戏目录外（如 `D:\Modding\Necoco Tailor Full`）。压缩包已含 Python 运行时、PyNifly 和全部依赖。
2. 双击 **`Necoco Tailor Full.bat`**。右上角 **Language / 语言** 下拉框可切换 **中文 / English**；切换后界面立即更新，并保存到 `settings.json` 的 `language` 字段。
3. 点 **① 扫描 CBBE/3BA 服装**（约 8–10 秒）。
   - 默认只显示已有 CBBE/3BA BodySlide 项目的服装（当前环境 676 项）；
   - 可按名称/插件名筛选（如 `Phoenix`、`Lune Fluer`、`DawnWitch`）；
   - 列表显示服装 Base、来源插件、类型、槽位、CBBE 项目状态、是否已转换。
4. 选择一套衣服的各个部件（或点 **⚡ 全部转换（默认重转已有项目）**；当前筛选下全部可转换项，已经转换过的项目也会重转并覆盖同名项目）。
5. 点 **转换选中** 也会重转选中的已转换项。工具会直接生成完整的 Necoco BodySlide 项目（每套约 5–15 秒；顺序单线程），并自动生成统一裸体项目（`Necoco Unified Body - UBE` / `Necoco Unified Body - Standard`）。
6. 若 MO2 没有运行，转换后会自动把 `Necoco Tailor Full Output` 放到 modlist 顶部并启用，同时禁用冲突的 3BA 身体包 `CoS-Body-Package-Necoco-001`（先备份 modlist，可回滚）。
   - 如果 MO2 正在运行，工具无法安全改 modlist；请关闭 MO2，回到工具点 **启用输出并统一裸体**，再重启 MO2。
7. **重启 MO2**，让新输出模组和裸体工程可见；打开 BodySlide：
   - 选组 **`Necoco Full Conversions`**；
   - 预设 `-Zeroed Sliders-`（给 OBody 用）或任意你的 Necoco 预设；
   - 勾 **Build Morphs**；
   - **Batch Build**。
8. 回到工具点 **收集 BodySlide 构建结果**。工具会把 BodySlide 写入 `缓存文件-bodyslide` / `overwrite` 的结果复制到置顶的 `Necoco Tailor Full Output` 中的原 mesh 路径，并把统一裸体写入：
   - `Meshes\!UBE\Body\femalebody_tangent_0.nif` / `_1.nif` / `.tri`（UBE 种族实际路径）；
   - `Meshes\Actors\Character\Character Assets\FemaleBody_0.nif` / `_1.nif` / `.tri`（标准路径）。
   - 构建结果会校验 `BaseShape`、UBE 皮肤贴图和 TRI；不合格的旧 3BA/CBBE 候选会被拒绝。
9. 启动游戏；OBody 重新应用 Necoco 预设。因为项目已含完整的 269 个 Necoco 滑块，你的 `ILNGary`、`UBE_YOIL`、`Hot Babe`、V1/V2/Burger/Lys 等预设都能作用到这套衣服和统一裸体上。

> **0.3.0：UBE 2.0 服装也走同一套流程。** 在 GUI 顶部“转换来源”切到 `UBE 2.0 → Necoco（仅传递滑块）` 后扫描、筛选并转换，后续的 BodySlide 构建、`collect`、统一裸体和启用输出步骤完全相同。细节和限制见下方“UBE 2.0 服装转换（0.3.0 新增）”。

> **0.4.0：UniBoob 束胸参考模式。** 在“转换来源”选择第三项 `CBBE / 3BA → Necoco（UniBoob 束胸参考）`，扫描后只转换你需要束胸化的全包裹上衣（建议先试 1–2 件）。普通模式转换过的项目会显示为“已转换 (普通)”，可以再次选中重新转换为 UniBoob；转换后仍需照常 BodySlide 构建并收集。详见下方“UniBoob 束胸参考转换（0.4.0 新增）”。

> **0.5.0：UBE 2.0 输入也能做 UniBoob 束胸。** 在“转换来源”选择第四项 `UBE 2.0 → Necoco（UniBoob 束胸）`，扫描并只选择覆盖胸口的上衣/连衣裙（鞋、手套、敞开胸口或没有胸部布料的项目会失败）。普通 UBE 模式已转换过的项目会自动纳入并覆盖同名项目；已 UBE UniBoob 转换过的项目再次选中重转会覆盖。详见下方“UBE 2.0 → Necoco（UniBoob 束胸，0.5.0 新增）”。

> 如果 BodySlide 还没有构建裸体项目，**收集**会先回退写入原生 UBE 裸体（`UBE 2.0 1`，202 滑块 TRI，几何/UV 与 Necoco 相同）；之后重新构建/收集会自动升级到完整 269 滑块版。

## UBE 2.0 服装转换（0.3.0 新增）

适用于**已经安装、已有 BodySlide SliderSet** 的普通 UBE 2.0 服装。工具不重新做 CBBE/3BA 的几何转换，而是把当前目标 Necoco 身体的缺失滑块按身体表面 kNN 传递到服装的每个形状，写入新的 OSP / OSD，输出仍沿用原服装的 mesh 路径。每个转换项目名为 `Necoco Auto - <原名>`，加入 `Necoco Full Conversions`、`UBE`、`UBE Female` 组，与 CBBE/3BA 转换结果和统一裸体一起构建、收集。

> **0.5.0：UBE 2.0 服装想要束胸版**，请改用第四来源 `UBE 2.0 → Necoco（UniBoob 束胸）`（CLI `--source ube-uniboob`），见下方专节；本节的普通 UBE 路径保持“仅传递滑块、不重塑几何”的原有行为。

### GUI

1. 顶部“转换来源”选择 **UBE 2.0 → Necoco（仅传递滑块）**，点 **① 扫描 UBE 2.0 服装**（或用筛选框缩小范围）。
2. 列表显示：UBE 服装 SliderSet、来源模组、原滑块数、缺少多少 Necoco 滑块、类别和转换状态。现在默认不勾选“只看待转换（隐藏已完整 / 已转换）”，已转换项也可见；勾选后只看待处理。
3. 用筛选框按 SliderSet 名称、模组名或 output 文件名筛选（如 `Doomsday`、`M Charm`、`Mysterious Mage`）。选择整套服装的部件后点“转换选中”，或点“全部转换（默认重转已有项目）”转换当前筛选下的全部可转换项（就绪的完整滑块项除外）。
4. 转换项目出现在同一输出模组；后续与 CBBE/3BA 相同：重启 MO2 → BodySlide 选组 `Necoco Full Conversions` → 勾 Build Morphs → Batch Build → 回工具点“收集 BodySlide 构建结果”（或从 MO2 启动后自动构建）。统一裸体与 UBE 转换服装在同一个组里。

每项约 1–3 秒（顺序单线程）。若服装已经构建、只想重建统一裸体，仍可勾“仅统一裸体”或 `build --body-only`。

如果调整了 `match_cutoff` 想重新转换，默认就能看到并重转已完整/已转换项目；“全部转换”和“转换选中”都会重新转换已转换项（等价于 CLI `--redo`）。要跳过已转换项，可勾选“只看待转换”或使用“只选待处理”；“就绪/ready”的 UBE 项仍会跳过。

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py --lang en scan --source ube --filter "Doomsday"
.\python\python.exe -s -E necoco_full_tailor.py --lang zh scan --source ube --status partial
.\python\python.exe -s -E necoco_full_tailor.py --lang zh convert --source ube --filter "Doomsday" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py --lang zh --out-dir "D:\Temp\NT-UBE-test" convert --source ube --filter "M Charm" --limit 2
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --redo
```

- `--filter` 同时匹配 SliderSet 名称、模组名和输出文件名；不区分大小写。
- `--status` 可筛选 `ube-only` / `partial` / `ready` / `converted`。
- 所有 `convert` 现在默认强制重转已由本工具转换过的项（等同默认带 `--redo`，会覆盖同名项目）；需要跳过已转换项时用 `--no-redo`。`--redo` 仍兼容。
- `--all-cbbe`、`--kind` 仅适用于 CBBE/3BA 输入；UBE 输入忽略它们。
- 不指定 `--filter` 时会选中全部可转换 UBE 项（包括已转换项；ready 项除外；当前环境近 2000 项，建议先筛选或配合 `--limit`）。

### 实现与注意

- 读取原 OSP 的全部已有滑块并保留；对缺失的目标滑块，在源 NIF 形状顶点上按 Necoco 身体顶点做 k=8 最近邻与反距离权重插值，超过 `match_cutoff`（默认 6）的顶点不施加新滑块；原 OSP 中的已有滑块数据完全保留。
- 新数据写入独立 OSD（`NT_<hash>.osd`），复制源 NIF 到输出模组的相同 `DataFolder`/`SourceFile` 路径，并把新项目以 `Necoco Auto - <原名>` 写入独立的 OSP；原服装模组只读。
- 由本次扫描/转换生成的 `Necoco Auto - ...`、`Necoco Unified Body ...` 项目，以及 UBE 2.0 自带的 Preview、SoS/TNG 附件、碰撞对象、男性/生殖器附件、统一裸体目标路径、头发/碰撞项会被自动过滤。
- 只补全缺失的**身体参考**滑块；不重做几何、骨骼权重、抗穿模、SMP/高跟修复，不转移 Feet/Hand 专用参考，不生成 ESP/不修改原 ESP。鞋、手、饰品等只是部分贴合身体的部件效果有限；极端预设下仍可能有少量穿插，建议先测试几套服装，必要时调低 `match_cutoff` 后 `--redo`。
- 零位移的滑块不会写入；顶点数超过 65535 的形状会被跳过并给出警告；形状离身体超过 cutoff 时可能只增加部分滑块。
- 若之前使用过独立版 `Necoco Tailor 0.1.0`，建议停用旧的 `Necoco Tailor Output`，只保留本工具的 `Necoco Tailor Full Output`，避免两个输出模组同时提供同名 UBE 转换项目。它们的输出模组名不同；本工具置顶后优先。
- 提示：对同一套服装，建议在 BodySlide 只构建 `Necoco Full Conversions` 组，不要同时构建原始 `UBE` 项目和其他转换输出，否则相同输出路径可能互相覆盖。

## UniBoob 束胸参考转换（0.4.0 新增）

适用于**原本全包裹胸部、希望变成束胸/UniBoob 版型**的 CBBE/3BA 上衣、衬衫、紧身衣、连衣裙等。普通 CBBE/3BA 转换会把衣服继续贴合 Necoco 双乳；UniBoob 模式在几何阶段只在 **前胸区域（角色正面 +Y）** 把布料向中线温和桥接，避免推成整块。**自 0.5.3 起，内置 `BaseShape` 和角色裸体保持普通 Necoco 原样，只有衣服变化**：背部、腹部、头部、四肢以及 `BaseShape` 的几何/滑条都不改，仍然引用普通的 `UBE SE 2.0 - Necoco Body.osd`。输出仍是 Necoco 项目（同一输出模组、同一 `Necoco Auto - <原名>` 项目名、原 mesh 路径），继续使用 Necoco 269 滑块、骨骼权重与抗穿模；角色裸体、其它服装和 UBE 2.0 → Necoco 滑块传递路径都不受影响。

> **大胸预设（0.6.2）**：内置身体保持完整，不再隐藏或移动身体胸部；身体仍按 `UBE SE 2.0 - Necoco Body.osd` 和原胸部形状响应预设。三个运行时滑块默认都是 0（普通贴身）：把 `Necoco UniBoob` 调到 100 时，服装外侧跟随身体生长，前中线由外侧带高并保持 5.2 束胸的压平外观；`Necoco UniBoob Smooth` 与 `Scale` 按需增加前中线覆盖，束胸需平整时保持为 0 或调小。三个滑块只作用于服装，不改身体。

> **重复转换保护（0.5.1）**：CBBE UniBoob 模式始终从原模组 BodySlide 项目的干净 `ShapeData` 源 NIF 转换（CBBE UniBoob 的胸部混合不依赖旧构建网格）；普通 CBBE 模式也会对清单中已转换过的项目重转时改用干净源，并自动识别当前游戏网格里带 UBE 皮肤的 `BaseShape`。因此即使之前构建过、或 BodySlide 把结果写到了服装模组目录，再次转换也不会把旧转换结果当原始 CBBE 网格二次拟合。

### GUI

1. 顶部“转换来源”选 **`CBBE / 3BA → Necoco（UniBoob 束胸参考）`**，点 **① 扫描 CBBE/3BA 服装（UniBoob）**。
2. 筛选并选择需要束胸化的上衣（建议先试 1–2 件全包裹上衣；低胸、开胸、吊带、比基尼等本来就不适合束胸，效果可能不理想）。
3. 点 **转换选中**，或点“全部转换（默认重转已有项目）”重转当前筛选下全部可转换项（包括已转换项并覆盖同名项目文件）。普通模式已转换过的项目在此来源下会显示 **“已转换 (普通)”**；已转换为 UniBoob 的项目显示 **“已转换 (UniBoob)”**。
4. 后续照常：重启 MO2 → BodySlide 选组 `Necoco Full Conversions` → Batch Build → 回工具点 **收集 BodySlide 构建结果**（或从 MO2 启动后自动构建）。普通版与 UniBoob 版共用同一个项目名和原 mesh 路径，后转换的版本会覆盖旧项目，旧构建结果需要重新构建才能看到新几何。

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py scan --source uniboob --filter "Bodysuit"
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Cinder Phantom\\Bodysuit" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --redo
.\python\python.exe -s -E necoco_full_tailor.py --uniboob-ref "UBE 2.0 Uni_everything" convert --source uniboob --filter "Bodysuit" --limit 1
```

- `--source uniboob` 与 `--source cbbe` 扫描同一批 CBBE/3BA 服装；默认会转换并重转已转换项（包括当前 UniBoob 版本已转换项，覆盖同名项目）。要用旧行为跳过已转换项，加 `--no-redo`。0.5.1 及更早的 UniBoob 记录因缺少 `uniboob_version = 2` 会被视为待重转（显示为普通已转换）。
- `--uniboob-ref <ShapeData 名>`（或 `settings.json` 的 `uniboob_ref`）选择 UBE 2.0 UniBoob 参考，默认 `UBE 2.0 Uni_everything`。本项目在本机验证了这个参考具有胸部束胸桥接；`UBE SE 2.0 Uni_All` 在当前安装中胸部与普通 UBE Release Body 相同，不是本模式的默认束胸参考。
- 转换记录写入 manifest 的 `conversion_mode = uniboob`、`reference = UBE 2.0 Uni_everything`、`uniboob_version = 2`，`source` 为 `CBBE/3BA -> Necoco (UniBoob)`；普通转换记录保持 `CBBE/3BA -> Necoco`。
- 与现有 CBBE/3BA 模式一样，转换质量依赖参考场；该模式不改变服装拓扑/UV/材质，也不替代手动 Outfit Studio 精修。极端深 V、独立罩杯或带复杂装甲的胸部可能需要手工微调；建议先测试少量全包裹上衣并检查游戏内效果。
- 本节的 CBBE UniBoob 模式仅用于 CBBE/3BA → Necoco；UBE 2.0 服装请使用 0.5.0 的 `UBE 2.0 → Necoco（UniBoob 束胸）` 来源（`--source ube-uniboob`），见下方专节。
- 无 CBBE/3BA BodySlide 项目的服装需要 stage1；GUI 默认不显示这类物品，CLI `--all-cbbe` 可包含，但 UniBoob + stage1 组合本轮未实测。

## UBE 2.0 → Necoco（UniBoob 束胸，0.5.0 新增）

适用于**已经在 UBE 2.0 上、覆盖胸口**的上衣、衬衫、紧身衣、连衣裙等。与 CBBE UniBoob 模式不同，UBE 2.0 服装已经贴合普通 UBE 身体，所以本模式不重建整件衣服：

- 使用 UBE 2.0 的 `3BA to UBE 2.0` 参考作为共同参数化，把普通 `UBE SE 2.0 Release Body + Feet + Hands` 与 UniBoob 参考（默认 `UBE 2.0 Uni_everything`）对应起来；
- 对胸口前方的布料做平滑的束胸位移（默认 kNN 8，胸口区域权重平滑衰减，离身体超过 5–8 单位不套用）；
- 用项目随附的 SSE NIF 原地补丁只改写顶点位置和包围球，**保留原有 UBE 滑块 OSD 数据、骨骼权重、UV、法线、材质、分区以及 HDT/SMP 数据**；
- 继续补全缺失的 Necoco 滑块，0 位移的滑块不写入；若项目已经具备全部 Necoco 滑块（状态 `ready`），则只做束胸几何并保留原 OSP 滑块（不生成新 OSD）；
- 输出仍为 `Necoco Auto - <原名>`，同一输出模组、同一 mesh 路径、同一 `Necoco Full Conversions` 组与统一裸体流程。

### GUI

1. 顶部“转换来源”选择 **`UBE 2.0 → Necoco（UniBoob 束胸）`**，点 **① 扫描 UBE 2.0 服装（UniBoob）**。
2. 筛选并选择覆盖胸口的上衣/连衣裙（建议先试 1–2 件；鞋子、手套、饰品、敞开胸口等没有胸部布料的项目会失败并记录原因）。
3. 点 **转换选中**，或点“全部转换（默认重转已有项目）”转换当前筛选下全部可转换项。普通 UBE 转换记录显示 **“已转换 (普通)”**；已 UBE UniBoob 转换的记录显示 **“已转换 (UniBoob)”**，重转会覆盖同名项目；已有完整 Necoco 滑块的项目显示 **“已有完整滑块（束胸待转换）”**。
4. 转换后照常：重启 MO2 → BodySlide 选组 `Necoco Full Conversions` → Batch Build → 回工具点 **收集 BodySlide 构建结果**（或从 MO2 启动后自动构建）。普通版与 UniBoob 版共用同一个项目名和原 mesh 路径，旧构建结果需要重新构建才能看到新几何。

### CLI

```powershell
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube-uniboob --filter "Volleyball Shirt"
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --redo
.\python\python.exe -s -E necoco_full_tailor.py --uniboob-ref "UBE 2.0 Uni_everything" convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
```

- `--source ube-uniboob` 与 `--source ube` 扫描同一批 UBE 服装。所有 `convert` 默认强制重转（包括已转换的 UniBoob 项并覆盖同名项目）；需要跳过已转换项时用 `--no-redo`。普通 UBE 已转换项也会自动切换并覆盖同名项目。状态筛选新增 `converted-normal`（普通 UBE 已转换）。
- `--uniboob-ref <ShapeData 名>` / `uniboob_ref` 同上。默认 `UBE 2.0 Uni_everything`；若所选参考在胸口没有足够的前移束胸变化，转换会报错并提示改用默认参考。`UBE SE 2.0 Uni_All` 在当前安装的胸部与普通 UBE 相同，不能作为束胸参考。
- manifest 新增 `conversion_mode = uniboob`、`reference`、`geometry`（重塑形状/顶点数/最大位移/胸部评分）；`source = UBE -> Necoco (UniBoob)`，`mode = ube`。普通 UBE 记录新增 `conversion_mode = normal`（旧记录按 normal 读取）。

### 实现与限制

- 只重塑**胸口前方**的布料；后胸、腹部、头部、腿和四肢不在作用范围。离身体 5–8 单位以外的布料不再受胸部场影响，极端宽松/离体很远的披风或前摆不会移动。
- 使用 `UBE SE 2.0 Release Body/Feet/Hands` → `UBE 2.0 Uni_everything` 的胸部对应位移；不改变服装拓扑、骨骼权重、UV、法线、材质、SMP/HDT 数据（只改顶点位置和包围球）。
- 不改变角色裸体；要让角色本身也呈束胸身体，需要另外使用 UniBoob 身体。张开/深 V/露胸服装的裸露部分不会自动变成束胸，建议只对覆盖胸口的上衣使用。
- 只对非外部引用的服装形状生效；OSP 中带 `DataFolder` 的外部参考形状（通常是 `BaseShape`）与 UBE 头/脚等辅助形状保持不动。名称匹配 `Virtual*`、`Collision*`、`IgnoreMe*`、`poN` 的辅助形状会被跳过。
- 无胸部布料、胸口布料离身体过远或敞开胸口的项目会失败并给出原因；不会写入半成品记录。鞋、手套、饰品等请使用普通 UBE 来源。
- 需要启用 UBE 2.0 及其 Conversion references；UBE UniBoob 几何使用自带的普通 UBE Release 身体和转换参考，不需要 CBBE 3BA 参考。
- 本模式与普通 UBE 模式共用项目和原 mesh 路径，后转换的版本覆盖旧项目；切换模式后需要重新构建并收集。
- 本轮未验证真实 BodySlide 构建 UBE UniBoob 项目、游戏内截图/手感；仅验证 NIF/OSP/OSD/manifest、几何指标与现有回归。

## 自动构建（可选）

1. 首次转换后关闭 MO2，确认 `Necoco Tailor Full Output` 已在 modlist 顶部启用、冲突的 CoS 身体包已禁用（点 **启用输出并统一裸体** 可自动完成）。
2. 重新打开 MO2，把工具添加为 MO2 可执行程序并从 MO2 启动：
   - 文件：`Necoco Tailor Full\Necoco Tailor Full.bat`（会自动设置 `PYTHONHOME`）
   - 参数：留空
   - 工作目录：`Necoco Tailor Full`（留空也可以，`.bat` 会自己切到工具目录）
   - 不要直接把 `pythonw.exe` + `-s -E necoco_full_gui.py` 填进 MO2（原因见下方排障）。
3. 点 **② 自动构建**：调用 BodySlide 的
   `--groupbuild=Necoco Full Conversions --preset=-Zeroed Sliders- --targetdir=<输出模组> --trimorphs --quiet`。
   组内已自动加入两个统一裸体项目（CBBE/3BA 与 UBE 2.0 转换出的服装也在同一个组里）；构建后会自动收集并写出两套裸体路径，无需再手动收集。
   - 如果服装已经构建过、只想快速重建裸体：勾选旁边的 **仅统一裸体**（或 CLI `build --body-only`）。它只构建专用组 `Necoco Unified Body`（两个裸体项目），不会重建全部服装；之后同样会自动收集裸体。
- 不勾选“仅统一裸体”会重建完整组（当前 CBBE/3BA 基线约 820 项；如果又转换了 UBE 2.0 服装，还会加上这些项目），可能耗时几十分钟；GUI 在项目很多时会先弹窗确认（超时 2 小时），CLI 可用 `build --timeout` 调整超时。
4. 若工具不是从 MO2 启动，按钮会禁用并给出明确提示。

## 从 MO2 启动时窗口一闪就没（已修复）

MO2 的虚拟文件系统会合并 StockGame\Data；如果其他模组（例如 A.N.D Auto Tagger）
在那里自带一个 `python` 目录，随附的 Python 3.12 可能把 `StockGame\Data\python`
误认成自己的标准库，启动时立刻报 `No module named 'encodings'` 并退出。

现在的 `Necoco Tailor Full.bat` 会在启动前设置 `PYTHONHOME=%~dp0python`，并且
不再向 Python 传 `-E`（`-E` 会忽略 `PYTHONHOME`）。从 MO2 请选择
**`Necoco Tailor Full.bat`** 这个可执行项，而不是直接选 `pythonw.exe`；`.bat`
必须和 `python\` 文件夹放在同一目录。CLI 也有相同的修复（`Necoco Tailor Full CLI.bat`）。

如果 GUI 仍启动失败，`logs\gui_startup_*.log` 会记录启动过程和 Python traceback，
并弹出错误提示框，方便把日志发来排查。

---

## 自动统一裸体到 UBE Necoco（0.2.0 新增）

目标：让**裸体**和转换后的**服装**都使用同一套 UBE Necoco 身体，并且实际在游戏里生效。

### 自动做了什么

- **转换时**：在 `Necoco Tailor Full Output` 中自动生成两个 BodySlide 项目：
  - `Necoco Unified Body - UBE` → `Meshes\!UBE\Body` / `femalebody_tangent`
  - `Necoco Unified Body - Standard` → `Meshes\Actors\Character\Character Assets` / `FemaleBody`
  - 两个项目都直接复制目标身体 `UBE SE 2.0 - Necoco Body` 的项目数据（当前工具目标为 Standalone Repack 1.1.1，269 个有效滑块、`BaseShape` 32512 顶点、UBE 皮肤 `Textures\!UBE\Body\femalebody_1_d.dds`），并加入 `Necoco Full Conversions` 组。
- **取代旧身体项目**：以前把全局 `FemaleBody` 当普通服装转换出的项目会被移出构建组，在 manifest 中标记 `superseded_by_unified_body`，并把旧 OSP 移到工具 `backups\superseded femalebody projects ...\`；BodySlide 不会再选中或重建旧身体。
- **自动构建**：组构建会连同裸体项目一起 Build，输出到输出模组。
- **裸体优先构建**：在 `Necoco Full Conversions` / `UBE` / `UBE Female` 组内，两个统一裸体项目排在成员最前面；即使完整服装构建耗时很久或中断，裸体也会先构建出来。
- **快速裸体构建**：两个裸体项目还会单独组成 `Necoco Unified Body` 组，可在 BodySlide 里单独选中，或使用 GUI 的 **仅统一裸体** / CLI `build --body-only`，无需重建全部服装。
- **构建前检查**：自动构建会先确认输出模组已置顶、冲突身体包已禁用，并确认 BodySlide 的虚拟 `SliderSets` / `SliderGroups` 中真的能看到两个统一裸体项目且组内包含它们；不满足会直接停止并提示。构建后还会检查本次确实新生成了两套裸体文件。
- **收集/校验**：校验 NIF 的 `BaseShape`、**精确顶点数（与目标身体一致）**、UBE 贴图和 TRI 大小/Necoco 数据；拒绝 3BA/CBBE 以及旧 `0Kaidan`（31,239 顶点）候选，然后写入标准路径和 `!UBE` 路径，同时保留旧文件备份。
- **服装收集安全**：只信任输出模组、`build_output_mods`（默认 `缓存文件-bodyslide`）和 `overwrite`；不会扫描活动模组，因此原始 CBBE/3BA 源服装不会被当作构建结果复制进输出。
- **未构建时回退**：若还没构建裸体，收集会自动使用 `UBE 2.0 1` 的原生 UBE 裸体（`BaseShape`、202 滑块 TRI、几何/UV 与 Necoco 相同）写入两套路径，保证裸体先统一到 UBE；以后成功构建/收集会自动替换为完整 269 滑块版。
- **优先级与冲突**：MO2 的 `modlist.txt` 第一行是最高优先级。工具会把输出模组移到最上方，并禁用冲突的 3BA 身体包（默认 `CoS-Body-Package-Necoco-001`），同时备份 modlist。

> 说明：当前工具目标（Standalone Repack 1.1.1）是 **269 有效滑块**；AIO v2.1 版本是 264 滑块。统一裸体项目从工具当前配置的目标 body 复制，因此与转换服装使用的 269 滑块目标一致，不会把两套数据混在一起。

### 输出文件

| 路径 | 用途 |
|---|---|
| `Meshes\!UBE\Body\femalebody_tangent_0.nif` / `_1.nif` / `.tri` | UBE 种族实际读取的裸体路径 |
| `Meshes\Actors\Character\Character Assets\FemaleBody_0.nif` / `_1.nif` / `.tri` | 标准 `FemaleBody` 路径 |

裸体与服装使用同一套 Necoco `BaseShape` 和 UBE 皮肤；原来的 `3BA` / `3BA_Vagina` / `3BA_Anus` 不再参与统一裸体，也不会在转换服装中恢复。

### 需要注意

- **MO2 运行中不能安全修改 modlist**：如果转换时 MO2 开着，关闭 MO2 后点 **启用输出并统一裸体**（或运行 `enable`），再重启 MO2 才能自动构建。
- **overwrite 优先级最高**：如果 `overwrite` 或更高优先级模组里仍有同名裸体文件，工具会在日志里警告；请手动清理或备份这些旧文件。
- 如果你的 MO2 BodySlide 手动构建输出到其他模组（不是 `缓存文件-bodyslide` 或 `overwrite`），请把该模组名加入 `settings.json` 的 `build_output_mods`，否则收集阶段不会扫描它。
- **下体表现**：原生 UBE `BaseShape` 没有 3BA 那种独立的 `3BA_Vagina` / `3BA_Anus` 外露覆盖层；统一后裸体和穿衣都会显示 UBE 原生的较平滑下体/被外层皮肤覆盖的样子。若要在 UBE 上显示明显下体细节，需要另装 UBE 兼容的下体 addon，这不是本自动流程会伪造的内容。
- 回退/禁用相关配置后可重新启用 CoS 身体包使用其体型功能；详见下方“备份与回滚”。

---

## 转换后的项目长什么样

以测试中的 `Caenarvon\Phoenix\Phoenix_Dress` 为例：

- 输出 set：`Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress`
- 输出路径：`meshes\Caenarvon\Phoenix`，文件 `Phoenix_Dress`（和原服装完全相同的路径）
- 283 个滑块：原 CBBE/3BA 服装的滑块 + 全量 Necoco 目标滑块（含 `Necoco Match … Auto` × 4、`Necoco_Hand`、`TIANTIANQUAN`、社区滑块）
- 添加 Necoco 身体 `BaseShape`；原 `3BA`, `3BA_Vagina`, `3BA_Anus` 等旧身体形状由 `UBEAuto_HideBody` zap 隐藏
- 自动 copied Necoco 身体/脚/手权重；抗穿模 push-out；SMP 安全处理；旧 3BA 身体隐藏
- 不含旧 `Necoco Match V1/V2/Burger/Lys`，使用 `… Auto`（与 1.1.1 身体和预设一致）

无需插件：输出模组在最顶部，且覆盖原 `meshes\...` 路径，原服装 ESP 自动使用新 NIF/TRI。

---

## 与 UBE Tailor 的差异

| | UBE Tailor | Necoco Tailor Full |
|---|---|---|
| 目标 | CBBE/3BA → UBE 2.0 | CBBE/3BA → UBE Necoco 269 滑块 |
| 是否需要 ESP / 插件 | 是，生成 `UBE Tailor.esp` 并重定向 ARMA | **否**，原 ESP 不改 |
| 输出位置 | `meshes\!UBE\...` 新路径 | 原 `meshes\...` 路径覆盖 |
| 额外步骤 | Requirements 检查、Scan/Repoint、插件启用 | 只需转换 + BodySlide Build + 收集 |
| 分组 | `UBE Auto Conversions` | `Necoco Full Conversions` |
| 核心 | UBE Tailor 0.11.x 引擎 | 同一引擎的 Necoco 适配版 |
| 扫描/设置 | 同 | 同（共享 UBE Tailor scan 结果） |

注意：如果你之前用过 UBE Tailor，请确保它的 `UBE Tailor Output` 不覆盖本工具的输出路径（它一般写 `!UBE\...` 新路径；本工具写原路径，不冲突）；如果同一条原路径另有 UBE 补丁，本输出模组置顶后会覆盖它——请自行决定优先级。

---

## 配置（`settings.json`）

| 字段 | 默认 | 说明 |
|---|---|---|
| `mo2_dir` | `D:\SkyrimSE\iniRePather-Skyrim` | MO2 根目录 |
| `profile` | `JueLunV6.1 -VC` | profile 目录名 |
| `mods_dir` / `mo2_ini` | 由 `mo2_dir` 推导 / 自动定位 | 自定义 mods 目录或 MO2 配置文件位置 |
| `language` | `zh` | 界面/输出语言：`zh`（中文）或 `en`（English） |
| `output_mod` | `Necoco Tailor Full Output` | 输出模组 |
| `group` | `Necoco Full Conversions` | BodySlide 项目组 |
| `extra_groups` | `["UBE","UBE Female"]` | 同时加入，便于预设列表显示 |
| `body_mod` / `body_osp` | Necoco Repack 1.1.1 | 目标身体 |
| `uniboob_ref` | `UBE 2.0 Uni_everything` | CBBE/3BA 与 UBE 2.0 的 UniBoob 模式共用的 UBE 2.0 UniBoob 参考 ShapeData 文件夹名；需在已启用的 Conversion references 中 |
| `unify_body` | `true` | 是否自动生成/构建/收集统一 UBE Necoco 裸体 |
| `body_fallback_mod` | `UBE 2.0 1` | 裸体项目尚未构建时，回退使用的原生 UBE 裸体模组 |
| `body_fallback_to_native` | `true` | 是否允许回退；关闭后未构建就只报告缺失 |
| `body_group` | `Necoco Unified Body` | 只包含两个统一裸体项目的专用 BodySlide 组 |
| `build_output_mods` | `["缓存文件-bodyslide"]` | BodySlide 手动构建可能写入的模组名；只有这些模组、输出模组和 `overwrite` 会被收集 |
| `disable_conflicting_body_mods` | `true` | 置顶输出时是否自动禁用冲突身体包 |
| `body_conflict_mods` | `["CoS-Body-Package-Necoco-001"]` | 要禁用的 3BA 身体包列表；置空可保留 CoS 功能 |
| `match_cutoff` | `6.0` | UBE 2.0 → Necoco 滑块传递：形状顶点距身体超过该值时不施加新滑块（BodySlide 长度单位） |
| `knn_k` | `8` | UBE 2.0 → Necoco 滑块传递使用的最近邻数量；UBE UniBoob 胸部场也使用该 k 值 |
| `skip_hair` | `true` | UBE 2.0 扫描时跳过头发、碰撞等辅助 SliderSet |

修改 MO2/profile 后需重启本工具（UBE Tailor 引擎在启动时加载）。GUI 修改配置会写回 `settings.json`。

---

## 命令行

```powershell
.\python\python.exe -s -E necoco_full_tailor.py doctor
.\python\python.exe -s -E necoco_full_tailor.py scan --filter "Phoenix"
.\python\python.exe -s -E necoco_full_tailor.py scan --all-cbbe --filter "DawnWitch"
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube --filter "Doomsday"
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube --status partial
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix_Dress" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix" --limit 20
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube --filter "Doomsday" --redo
.\python\python.exe -s -E necoco_full_tailor.py scan --source ube-uniboob --filter "Volleyball Shirt"
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source ube-uniboob --filter "Volleyball Shirt" --redo
.\python\python.exe -s -E necoco_full_tailor.py scan --source uniboob --filter "Bodysuit"
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Bodysuit" --redo
.\python\python.exe -s -E necoco_full_tailor.py build
.\python\python.exe -s -E necoco_full_tailor.py build --body-only
.\python\python.exe -s -E necoco_full_tailor.py collect
.\python\python.exe -s -E necoco_full_tailor.py enable
.\python\python.exe -s -E necoco_full_tailor.py restore
```

命令行语言：

```powershell
.\python\python.exe -s -E necoco_full_tailor.py --lang en doctor
.\python\python.exe -s -E necoco_full_tailor.py --lang en build --body-only
```

`--lang zh|en` 可放在命令任意位置，仅本次运行覆盖 `settings.json` 的 `language`；未指定时使用配置中的语言。GUI 的语言下拉框会写回 `settings.json`，下次启动继续使用。

在普通终端里可以这样直接运行；**要在 MO2 里运行 CLI，请改用 `Necoco Tailor Full CLI.bat`
加同样参数**（它已设置 `PYTHONHOME`）。在 MO2 的虚拟文件系统中直接运行
`python.exe -s -E ...` 会因上文的 stdlib 前缀问题启动失败。

测试转换可用全局 `--out-dir "<绝对测试目录>"`，不启用输出模组、不改 modlist。
如只想转换服装、不生成/收集统一裸体，可在子命令前加全局 `--no-unify-body`。

- `convert`：转换后自动准备统一裸体项目，并按配置置顶输出/禁用冲突身体包（`--out-dir` 测试模式不会改 modlist）。
- `build`：自动构建组内全部项目（含统一裸体），成功后自动收集；`--body-only` 只构建统一裸体专用组，适合已构建过服装、只需快速统一裸体的场景。
- `--source cbbe|ube|uniboob|ube-uniboob`（`scan` / `convert`）：选择输入来源。默认 `cbbe`（CBBE/3BA → Necoco，完整几何转换）；`uniboob` 使用 UBE 2.0 UniBoob 参考（CBBE/3BA 束胸版）；`ube` 使用 UBE 2.0 → Necoco 的 kNN 滑块传递；`ube-uniboob` 对 UBE 2.0 服装做 UniBoob 束胸几何 + 滑块传递。`scan --status` 可筛选 `pending` / `converted` / `ube-only` / `partial` / `ready` 等状态；两个 UniBoob 来源中普通模式已转换项显示为 `converted-normal`，UniBoob 已转换项显示为 `converted`；UBE UniBoob 的 `ready` 项仍可转换（只重塑几何）。
- 所有 `convert` 默认强制重转已由本工具转换过的项并覆盖项目文件（等同默认带 `--redo`，对全部来源生效）。`--redo` 保留为兼容参数；要只转换尚未转换的项，用 `--no-redo`。GUI 的“全部转换”默认包含已转换项，勾“只看待转换”或使用“只选待处理”可只处理未转换项；UBE 普通来源的 ready 项仍跳过。
- `--workers N`（`convert`）：并行转换的进程数；未指定时读取设置 `convert_workers`，仍未设置则为 1（顺序转换）。
- `--uniboob-ref <ShapeData 名>`（全局）：本次运行覆盖 `uniboob_ref`，影响 CBBE/3BA 与 UBE 2.0 两个 UniBoob 模式。
- `build` / `convert --build` 会检查优先级、BodySlide 虚拟组和本次新生成的裸体文件；不满足会返回失败与操作提示。`build --timeout` 可调整超时。
- `collect`：复制 BodySlide 构建结果到输出模组；自动准备/校验/写入统一裸体，必要时回退原生 UBE。
- `enable`：准备统一裸体项目、把输出模组移到 modlist 顶部并禁用冲突身体包（需要 MO2 已关闭）。
- `restore`：移除输出模组并备份；如果之前禁用了冲突身体包，会尝试恢复启用。
- `doctor`：显示版本、目标身体、VFS/BodySlide、统一裸体状态。

---

## 备份与回滚

- 原始服装模组：**只读**，不修改。
- 输出模组：`Necoco Tailor Full Output`（可随时移除；GUI 的“移除输出模组”会先备份到工具 `backups\`）。
- `modlist.txt` 修改前备份到工具 `backups\modlist before body-unify ...txt`（移除时备份为 `modlist before removing ...txt`）。
- 置顶/禁用冲突身体包的状态记录在工具 `backups\body_unify_priority_state.json`，其中包含 MO2 目录、profile 和 modlist 路径；回滚只对同一 profile 生效，避免误启用其他 profile 的身体包。GUI 的“移除输出模组”或 CLI `restore` 会移除输出并在 MO2 关闭时恢复之前禁用的身体包（例如 `CoS-Body-Package-Necoco-001`）。
- 旧的全局 `FemaleBody` OSP 会被移到 `backups\superseded femalebody projects ...\`，不再留在 BodySlide 的 `SliderSets` 中。
- 覆盖输出模组里的旧裸体文件前，会备份到工具 `backups\body before unify ...\`。
- 若 BodySlide 构建输出写到了 `缓存文件-bodyslide` / `overwrite`，移除输出模组后这些新构建文件可能仍在；请连同对应路径的构建文件一起恢复/删除。
- 想保留 CoS 的 3BA 体型功能：关闭 MO2 后在 MO2 里重新启用 `CoS-Body-Package-Necoco-001`，或把 `settings.json` 的 `body_conflict_mods` 置空/`disable_conflicting_body_mods` 设为 `false`；但输出模组仍会覆盖同名裸体文件，CoS 的 PNS 档案可能与其他模组产生预期外影响。
- 若你不确定，先在 MO2 里备份 `缓存文件-bodyslide` 和本输出模组。

---

## 实测状态（0.6.3）

> 指标说明：胸部内凹量 = 正面（+Y）胸部切面的侧胸最前 Y − 中线最前 Y；正值表示中线凹进去（有乳沟），越小/为负表示越接近束胸桥接。**0.5.1 及更早的历史记录把 -Y 背面误当成前胸，下面保留的旧数值（如 1.060 → 0.076、0.041 → -0.406）来自错误指标，仅作历史记录；正确结果见 0.6.2 节。**

### 0.6.3 当前实测：Dark Mage 与 Fairy Queen 的高跟脚型

- **自动化测试全部通过（7 个）**：`test_body_hide.py`、`test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py`、`test_convert_parallel.py`、新增 `test_heel_fit.py`。原有胸部、下体、滑块、路径与并行转换行为未受影响。
- **高跟检测**：`test_heel_fit.py` 用隔离输出验证：平脚反例被拒绝；`Caenarvon\Thraja\Thraja_heels` 选择 **60%**，初始偏差 **0.148**，生成后 `Feet` 与源 3BA 脚平均偏差 **0.148**，`Feet` 最低点 **-4.915**（源 3BA 脚约 **-4.889**）；`Coco_Cloths\Fairy_Queen\shoes1` 和 `shoes2` 均选择 **100%**，偏差 **0.353**，`Feet` 最低点 **-8.345**。三个工程均不再包含 `HiHeelz_CBBE` 滑块。
- **未误伤平脚**：平脚输入返回“不采用高跟”；在 37 个能从干净源中取得 `Feet` 的鞋类项目扫描中，连续高度拟合能识别旧逻辑漏掉的半高跟项目，同时完全平脚的 `Cinder Phantom - Shoes` 仍保持平脚。
- **视觉核对**：在隔离生成的 ShapeData NIF 上做了俯视与侧视渲染。`Thraja_heels` 的脚现在位于高跟内，鞋带和鞋跟包围正确；Fairy Queen 也处于高跟姿态。此为离线网格渲染，不是新的游戏内截图。
- **限制**：本轮没有重写用户实际输出模组，也没有重新运行真实 BodySlide 构建；需要用户用 0.6.3 重转相关服装、重建并收集后再做游戏内确认。绝对误差上限仍保留 **1.5**，极少数源脚差异更大的特殊靴类可能仍需单独检查。

### 0.6.2 当前实测：束胸中线抬升、外侧跟随身体、身体与下体完整

- **自动化测试全部通过（6 个）**：`test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py`、`test_body_hide.py`、`test_convert_parallel.py`。默认强制重转另外通过源码检查、临时 GUI 选择测试和并行转换测试验证。
- **身体完整**：`BaseShape` 32,512 顶点与普通模式逐一比较 **max diff 0.000000**；默认滑块下身体位移 **0.000000**；普通模式静态隐藏 Cinder **25309** / UniBoob **0**（UniBoob 不再隐藏任何身体部件；脚和手仍按普通逻辑）。UniBoob 的 3BA/3BA_Vagina/3BA_Anus 旧部件位移均为 0.000。
- **三个运行时滑块**（只作用于服装）默认都是 **0 / 0 / 0**（普通贴身）：`Necoco UniBoob` 0%→100% 时 Cinder 前胸内凹 **0.973 → 0.176**，`Smooth 100%` 为 **-0.513**；`Scale 0→100` 时整件服装 X 宽度保持 **51.12**，上胸最前 Y **8.324 → 20.925**。`Scale` 是三轴缩放（前后、左右、上下都有分量），整件服装最宽处不在胸部带，不能用整件 X 宽度判断胸部是否横向扩大。
- **真实预设下的服装内凹量**：`UBE_YOIL` 普通 **3.022** / UniBoob 默认 0/0/0 **1.696** / 束胸设定 100/60/10 **0.413** / 仅 UniBoob 100 **1.101**；`Big` 普通 **2.590** / 默认 **1.392** / 100/60/10 **-0.220** / 仅 UniBoob 100 **0.365**。默认时身体胸部穿出顶点 `UBE_YOIL` **49**、`Big` **0**；100/60/10 时 **89 / 1**；属于穿出而不是身体缺失。
- **下体/身体消失修复**：普通转换的隐藏检查现在对照完整 3BA 身体（含 `3BA_Vagina`、`3BA_Anus`），阈值改为 1.5。Fairy Queen `clothtop1` 回归测试：`BaseShape` 32,512 顶点，隐藏 **0**。生成的 UBE 身体参考/项目还把阴部与肛门三角面并入 `SBP_32_BODY`，避免在标准护甲槽下被游戏隐藏。
- **多进程转换**：`test_convert_parallel.py` 中 normal 与 uniboob 两种模式分别用 1 进程和 2 进程转换，输出逐字节一致（各 11 个文件）。
- **默认强制重转**：CLI 所有 `convert` 来源默认等同 `--redo`，`--no-redo` 可跳过已转换项；GUI“全部转换”和“转换选中”也会重转已转换项；UBE 普通来源的 ready 项仍跳过。
- **限制**：本轮未运行 BodySlide 实际构建或游戏内截图；上表穿出数为近似统计；旧项目需要重转并重建后才能获得修复。

#### 0.6.1 更新（历史；初始版本，滑块默认和衣型已被 0.6.2 取代）

- **身体完全不被 UniBoob 修改**：CBBE 测试中 `BaseShape` 32,512 顶点逐一比较 **max diff 0.000000**；应用默认滑块后身体位移 **0.000000**。BaseShape 的静态隐藏顶点数与普通模式相同（Cinder：普通 26926 / UniBoob 26926），不再有额外隐藏或收回。
- **三个运行时滑块**（仅作用于服装）：
  - `Necoco UniBoob`：默认 100；`Necoco UniBoob Smooth`：默认 60；`Necoco UniBoob Scale`：默认 0。
  - Cinder 基础内凹量（Smooth 0）：UniBoob 0% **0.973**、100% **0.176**；默认 Smooth 60% 为 **-0.302**；Smooth 100% 为 **-0.513**。
  - `Necoco UniBoob Scale` 0→100：服装胸部最前 Y **8.825 → 21.163**；测试确认只放大服装前胸。
  - 真实 `UBE_YOIL` 预设下服装内凹量 **0.721**，`Big` 下 **0.048**（与 0.6.0 束胸衣型相同）。
- **Candy Galaxy 真实测试**：0.6.0 项目 `BaseShape` 隐藏 9481 个顶点；0.6.1 仅保留普通转换的 1372 个静态隐藏，不再额外隐藏/收回胸部。`UBE_YOIL` 下默认 `Scale 0` 时身体胸部完整可见（允许穿出）；把 `Necoco UniBoob Scale` 设为 100 后，胸部衣物明显放大并覆盖身体胸部。
- 四个测试通过：`test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py`。CBBE 测试新增了对第三滑块默认值/仅服装目标/缩放效果的检查，并断言默认滑块不移动 BaseShape。

#### 0.6.0 新增（历史；额外隐藏胸前身体顶点的做法已在 0.6.1 移除）

- 生成项目中的 `BaseShape` 32,512 顶点与普通模式逐一比较 **max diff 0.000000**；OSP 外部 OSD 引用与普通模式相同，不含 UniBoob 自定义身体 OSD。
- 生成的 Cinder Phantom UniBoob 项目包含：
  - `Necoco UniBoob`：默认 100，`Necoco UniBoob Smooth`：默认 60；两者只写入服装形状的局部 OSD。（0.6.1 新增 `Necoco UniBoob Scale`，默认 0。）
  - 平滑度设为 0 时，UniBoob 0% / 100% 的基础内凹量对照为 **0.973 / 0.176**；使用默认平滑度 60 时为 **-0.302**，平滑度 100% 时为 **-0.513**。真实 `UBE_YOIL` 预设下为 **0.721**，`Big` 下为 **0.048**。
  - 中心 228 个服装顶点平均前移 +1.109，非胸口最大位移 0.002。
- 真实 Noel `upper` 项目：默认 `Necoco UniBoob 100 / Smooth 60`、`UBE Burger_Necoco` 预设下，白色束胸布片跨胸连续；在测试预设中把 UniBoob 设为 0 或平滑度设为 100，服装几何会随滑块变化。BaseShape 几何与 OSD 不变；普通模式隐藏 1512 个、UniBoob 模式隐藏 8480 个 BaseShape 顶点，额外隐藏只在衣服覆盖区。
- `test_uniboob_path.py` 明确验证：两个滑块的默认值、OSD 目标、0%/100% 与平滑度对服装内凹量的可调效果；`BaseShape` 几何和 OSD 引用不变。`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py` 全部通过。

#### 0.5.5 修复：身体原样，服装恢复 5.2 束胸并进一步平滑

- **身体保持原样**：CBBE 测试中 `BaseShape` 32,512 顶点逐一比较 max diff **0.000000**；BaseShape 的 OSP 外部 OSD 引用与普通模式相同，均不含 UniBoob 自定义 OSD。
- **服装恢复 5.2 完整束胸**：Cinder Phantom 服装基础几何正面内凹量 **0.973 → 0.176**，中心 228 顶点平均前移 +0.514，非胸口最大位移 0.002；`UBE_YOIL` 预设 **3.022 → 0.876**，`Big` 预设 **2.590 → 0.354**。0.5.4 的对应值为 1.483 / 0.989，0.5.5 在 5.2 束胸衣型上进一步平滑。
- **大预设防穿出**：真实 Noel `upper` + `UBE Burger_Necoco`，普通模式隐藏 `BaseShape` 1512 个顶点，UniBoob 模式隐藏 **8480** 个，额外隐藏的 6968 个仅位于衣服覆盖区；BaseShape 几何与 OSD 不变，露出的上胸、颈部和手臂不变。
- 用真实 0.5.4 构建文件、真实 `cloth_d.dds` 贴图和 `UBE Burger_Necoco` 预设确认：0.5.4 白色布料中线有交叉接缝；0.5.5 候选中线跨胸连续，没有皮肤从束胸区穿出，也没有 0.5.3 的内收折叠。
- `test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py` 全部通过。

#### 0.5.4 修复：去除中线内收，消除布片交叉折叠

- 在用户真实 0.5.3 构建的 `upper_1.nif` 及 `UBE Burger_Necoco` 预设上确认：胸前 X 向内收把左右布片压在一起，在中线形成交叉折叠。
- 0.5.4 将服装局部的 X 内收量设为 0，只保留 Y 向前桥接；基础几何也保持不使用 X 压缩。重新转换后，同一 `UBE Burger_Necoco` 预设下中线不再有交叉折叠。
- 指标（zap 处理后）：Cinder Phantom 服装 `UBE_YOIL` 3.022 → **1.483**，`Big` 2.590 → **0.989**；内置 `BaseShape` 仍与普通模式完全一致，32,512 顶点 max diff 0.000、OSD 引用与普通模式相同。
- `test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py` 全部通过。

#### 0.5.3 修复：身体完全原样，只有衣服桥接变化

- 修复 0.5.2 把内置 `BaseShape` 改成束胸的问题：现在 CBBE UniBoob 转换前后，`BaseShape` 的 32,512 个顶点逐一比较 **max diff 0.000**；`BaseShape` 的 OSP 外部 OSD 引用集合与普通模式完全相同（普通 Necoco OSD，不含任何 UniBoob 自定义 OSD）。
- 服装基础几何只做温和的中线桥接（参考强度 40%，不再把两侧整体后压）：Cinder Phantom 的 `Milltina_body` 正面内凹量 0.973 → 0.685；Noel upper 的 `upperclothHiPoly` 0.11 → -0.25。非胸口区域基本不变。
- 服装局部 OSD：在保留原身体胸部左右侧正常生长的同时，只对胸口中线增加前移/内收桥接。`UBE_YOIL` 下 Cinder 服装内凹量 **3.022 → 1.355**，`Big` 下 **2.590 → 0.502**；Noel `upperclothHiPoly` 在 `UBE_YOIL` 下 **2.94 → 1.22**，`Big` 下 **1.77 → 0.07**。内置 `BaseShape` 在相同预设下与普通模式一致（仍为原身体的大胸形状）。
- 修正了测试/渲染用的预设模拟器：现在与 BodySlide 一样处理 `UBE_Auto_HideBody` 的 zap 顶点删除。用它模拟真实 0.5.2 项目 + `UBE_YOIL`，与用户真实构建出的 `upper_1.nif` 比较：全部形状顶点数一致，服装顶点最大误差 <0.0003、`BaseShape` 平均误差 0.000，验证了模拟结果。
- 测试：`test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py` 全部通过；CBBE 测试明确断言 `BaseShape` 不变、BaseShape OSD 引用与普通模式一致，以及 UBE_YOIL/Big 下服装效果。

### 0.5.2 修复（历史；其中对 BaseShape 的修改已由 0.5.3 撤回）

- 根因：0.5.1 的 `ube_uniboob.chest_weight` 用 `1 - smoothstep(1,4,y)` 选取胸口，但角色正面是 +Y，导致混合实际落在背面（Y<1），正面束胸没有生效；同时服装滑条仍是普通 Necoco 数据，大胸预设会把胸口重新撑开，`BaseShape` 也没有按束胸目标更新。
- 修复：`chest_weight` 改为 +Y 正面；CBBE UniBoob 的参考场现在只在前胸混合束胸目标。CBBE UniBoob 转换还会为服装和内置 `BaseShape` 生成束胸滑条数据：共同滑条映射 `UBE 2.0 Uni_everything` 的束胸 OSD，Necoco 独有胸部滑条在前胸冻结；内置 `BaseShape` 也只有前胸改为束胸几何并引用自定义 `Necoco UniBoob Body <hash>.osd`。UBE 2.0 UniBoob 同样受到胸部方向修正。
- Cinder Phantom Bodysuit（临时输出，真实 `UBE_YOIL` / `Big` 预设 XML 与项目 OSD 按 BodySlide 公式逐滑条计算）：
  - 基础几何：服装正面内凹量 **0.973 → 0.176**，前胸中心 228 顶点平均前移 +0.518，非胸口最大位移 0.002；内置 `BaseShape` **0.897 → 0.089**，非胸口最大位移 <0.02，仍为 32,512 顶点。
  - `UBE_YOIL`：服装 **3.022 → 1.367**，`BaseShape` **2.987 → 1.182**（束胸参考自体约 1.23）。
  - `Big`：服装 **2.590 → 0.657**，`BaseShape` **2.397 → 0.544**（束胸参考自体约 0.50）。
- 全部 9 个 Noel 部件在临时输出用 0.5.2 重新转换：**9 成功、0 失败，约 47 秒**；`upper` / `upper slutty01` / `upper slutty02` 保持 32,512 顶点 `BaseShape` 和旧 `3BA` 隐藏身体。`upper` 的 `upperclothHiPoly` 正面内凹量在 `UBE_YOIL` 下 **2.94 → 0.49**、在 `Big` 下 **1.77 → -0.32**；`BaseShape` 与服装使用同一束胸场。
- UBE 2.0 输入：Volleyball Shirt 的 `8_shirt` 前胸中心平均前移 +0.420、侧胸 +0.064，z≈95 正面内凹量 **0.071 → -0.968**，远离胸口最大位移 0.001；NIF 不变量、`ready` 项目几何-only 与无胸部项目失败路径回归通过。
- 自动化：`test_uniboob_path.py`（新增真实 `UBE_YOIL` / `Big` 项目 OSD 预设模拟与旧记录待重转检查）、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py` 全部通过。
- **你需要做的**：0.5.1 及更早的 UniBoob 项目需要重新转换（GUI 中会显示为待重转/已转换普通；CLI 可加 `--redo`），然后在 BodySlide 重新 Batch Build 并收集。0.5.2 的真实 Noel 项目已由本机隔离测试验证；真实 BodySlide 构建与游戏内画面未在本轮自动验证。

### 0.5.1 修复（历史；以下前胸/BaseShape 数值基于错误 Y 轴，已被 0.5.2 更正）

- 根因 1（身体/背部完全不对）：CBBE 转换的 `prepare_sources` 会优先读取游戏当前生效的已构建网格。如果那件衣服之前已经被转换并构建过（生成项目的 `BaseShape` 带 `!UBE` 皮肤），再次转换就会把旧转换网格当作 CBBE 源再拟合一次，造成身体二次变形。用 `hololive Shirogane Noel - upper` 的坏构建复现时，旧输出 `BaseShape` 只有 31,048 顶点且包围盒异常；从干净 CBBE `ShapeData` 源转换则得到 32,512 顶点的正常 Necoco `BaseShape` 和旧 `3BA` 隐藏身体。
- 修复 1：CBBE UniBoob 转换（`full_bridge`）强制所有待转 base 使用干净 CBBE/3BA BodySlide `ShapeData` 源；普通 CBBE 转换对清单中已有记录的重转 base 也强制干净源。`tailor_core.prepare_sources` 另外检测当前生效网格是否已是 UBE/Necoco 转换结果（存在带 UBE 皮肤的 `BaseShape`），若是也回退干净源；`_projects_map` 排除名称/文件夹以 `Necoco Auto -`、`Necoco Unified Body` 开头的生成项目。以实际被坏构建覆盖的 Noel upper 重测：修复后输出 8 个形状（含 `3BA`、`3BA_Vagina`、`3BA_Anus` 和 32,512 顶点 `BaseShape`），不再使用 31,048 顶点的坏 `BaseShape`。
- 全 9 个 Noel 部件在临时输出中用 0.5.1 重新转换均成功；`upper`、`upper slutty01`、`upper slutty02` 的 `BaseShape` 均恢复为 32,512 顶点、y[-12.4, 8.2]，并带回各自的旧 `3BA` 隐藏身体。
- 根因 2（背部/身体被带动）：此前 CBBE UniBoob 把整件服装拟合到 `UBE 2.0 Uni_everything` 全身参考，背部和腹部会偏离普通 Necoco 目标。
- 修复 2：CBBE UniBoob 的参考场现在只在**前胸**从普通 Necoco 平滑混合到 UniBoob 目标，其余区域保持普通 Necoco 拟合。干净源对比（Noel upper）：`BaseShape` 与旧 `3BA` 隐藏身体不变；肩甲、胸甲、上衣背面区域最大位移 ≈ 0（修复前 `upperclothHiPoly` 背面平均外移 0.175、最大 1.106）；只有前胸布料明显前移。
- 回归：Cinder Phantom Bodysuit 的 CBBE UniBoob 测试仍通过：胸前中心 92 顶点平均向前 0.394，胸口内凹量 1.060 → 0.076；非胸口最大位移降到 0.001，旧 `3BA`/`3BA_Vagina`/`3BA_Anus` 形状位移均为 0.000。新增源网格自吞测试（用本工具自己的转换输出模拟“已构建游戏网格”，验证会回退到干净 CBBE 源）通过。
- 自动化测试：`tests/test_uniboob_path.py`（含新增源保护与仅胸口断言）、`tests/test_ube_path.py`、`tests/test_ube_uniboob_path.py`、`tests/test_find_mo2_ini.py` 全部通过。
- **已用 0.5.0 转换/构建过且身体异常的服装，需要用 0.5.1 重新转换并重新 Batch Build**：例如 `convert --source uniboob --filter "Shirogane Noel" --redo`（或 GUI 选已转换的 Noel 项目点“转换选中”），然后在 BodySlide 用 `-Zeroed Sliders-` 或你的正常构建流程重建并收集。

### 0.5.0 UBE 2.0 UniBoob 束胸

- 新增第四来源 `UBE 2.0 → Necoco（UniBoob 束胸）`（CLI `--source ube-uniboob`）。参考场（隔离缓存）：普通 UBE Release 身体 + `3BA to UBE 2.0` 拟合 mean 0.0127；`UBE 2.0 Uni_everything` 拟合 mean 0.0895；胸部加权平均位移 0.1367，胸前中心（|x|<3、z 88–102）平均向前 0.339。
- 真实样本（临时隔离输出，不改真实输出/modlist）：`[UBE] [Caenarvon] Cosplay Sportdays Volleyball Shirt`，源 OSP 204 个滑块、缺 67 个 Necoco 滑块。普通 UBE 模式转换记录为 `UBE -> Necoco`、源 NIF 哈希不变；随后无 `--redo` 升级为 UniBoob：同一 `Necoco Auto - …` 项目名/路径，`+67` 滑块、123 条 OSD 记录、约 1.9 秒；源 OSP/NIF/OSD 哈希均未变化。
- 几何（`8_shirt`，2,296 顶点）：544 个顶点位移超过 0.05，最大位移 0.807；胸前中心 79 个顶点平均向前 **0.320**，侧胸平均 0.087；z≈95 胸口切面“中线内凹量”**0.041 → -0.406**（从小幅内凹变成向前的束胸桥接曲面）；远离胸口的顶点最大位移 0.031（<0.05）。`BaseShape` 外部参考形状保持不变。
- NIF 不变量检查：源/输出形状的三角面、UV、法线、骨骼名称、骨骼权重、贴图引用完全一致；文件字节数不变（只原地改写顶点位置与包围球）。OSP 中 204 个原滑块的全部属性与 Data 引用逐项一致，新增滑块全部引用新 OSD，OSD 可解析。
- 已完整滑块项目（`Candy_Galaxy_dress - upper`，270 滑块、缺 0 个）：UniBoob 几何-only 成功，2 个形状共 1,842 个顶点重塑（最大 0.669），`added_sliders=0`、`osd_entries=0`、`new_osd=None`，原滑块列表不变。
- 无胸部布料项目（M Charm 鞋/指甲类）转 UniBoob 失败并给出原因，不写入 manifest 记录；普通 `--source ube` 行为不变（M Charm UBE +67 滑块等回归通过）。
- CLI 端到端（隔离输出）：`--source ube-uniboob --filter "Volleyball Shirt" --limit 1` 成功 1、失败 0，manifest `conversion_mode=uniboob`、`geometry.moved_vertices=544`；`scan --source ube-uniboob` 可把普通 UBE 已转换项显示为 `converted-normal`。GUI 四个来源标签/映射通过烟测。
- 自动化测试：新增 `tests/test_ube_uniboob_path.py` 全部通过；`tests/test_ube_path.py`、`tests/test_uniboob_path.py`、`tests/test_find_mo2_ini.py` 回归通过。
- 未做：真实 BodySlide 构建 UBE UniBoob 项目、游戏内截图/手感、角色裸体本身替换为 UniBoob 身体。

### 0.4.0 UniBoob 参考模式

- 参考场构建（隔离缓存）：默认 `UBE 2.0 Uni_everything` 的参考+滑块→目标面 mean 0.0895、p99 0.7801（阈值 mean ≤ 0.5 通过）；相对普通 Necoco 参考，胸前中心（|x|<2.5、z 88–102）平均向前位移 0.397、T3 胸前中心平均向前 0.362，说明目标面确实在胸口形成束胸桥接。
- 真实服装转换（临时隔离输出，不动真实输出模组）：`Cinder Phantom\Bodysuit` 的干净 CBBE/3BA BodySlide 源 NIF，对比普通模式与 UniBoob 模式；UniBoob 项目成功生成，项目名 `Necoco Auto - Cinder Phantom - Bodysuit`，Necoco 添加的 `BaseShape`（32,512 顶点）在两种模式间完全一致。
- 服装形状 `Milltina_body`（8,735 顶点）：胸前中心 92 个顶点平均向前 0.395；z≈95 胸口切面“中线内凹量”（中线最前 Y − 侧胸最前 Y）由普通版 **1.060 → 0.076**（普通版胸前明显凹进去，UniBoob 版接近平直）；侧面、腹部等非胸口区域变化很小。该数据为 NIF 几何对比，未做游戏内截图。
- `convert_bases` 模式管线与 manifest 验证：`made=1`、无失败；记录 `conversion_mode=uniboob`、`reference=UBE 2.0 Uni_everything`、`source=CBBE/3BA -> Necoco (UniBoob)`，输出路径仍为 `meshes\Cinder Phantom` / `Bodysuit`，生成 OSP 存在；原服装模组未被修改。
- 新增测试 `tests/test_uniboob_path.py` 全部通过；原有 `tests/test_find_mo2_ini.py`、`tests/test_ube_path.py` 回归通过（UBE 路径 1982 项扫描、M Charm UBE 转换 +67 滑块等）。CLI `scan --source uniboob --filter "Cinder Phantom"` 可识别 9 个 Cinder 项目；`--help` 已列出三种来源。
- 未做：真实 BodySlide 构建 UniBoob 项目的输出验证、游戏内截图/手感、UniBoob + stage1（无 CBBE 项目）组合。（UBE 2.0 输入直接转为 UniBoob 已在 0.5.0 完成并验证，见上一节。）

### 0.3.0 UBE 2.0 服装转换

- 扫描当前环境：UBE-like SliderSet 2006 个，经安全检查排除 16 个 UBE 自带/男性附件后为 **1990 个**（1759 个普通 UBE、228 个部分 Necoco、3 个已有完整滑块）；`M Charm`、`Doomsday` 等筛选正常。
- 真实转换（临时输出目录，不改真实输出/modlist）：
  - `M Charm UBE` → `Necoco Auto - M Charm UBE`：原 211 滑块，**+67 滑块、479 条 OSD、17 个形状，约 1.2 秒**；
  - `M Charm Bra UBE`：91 → 164 滑块（+73、344 条 OSD、6 形状，约 0.54 秒）；
  - `[Doomsday] Belt [UBE]` / `Boots [UBE]`：各 +20 滑块、72/106 条 OSD。
- 清单/OSD/OSP 校验：`source = UBE -> Necoco`、新项目名、无重复滑块、新增滑块全部来自目标身体、OSD 数据引用与可解析性、复制 NIF 哈希一致、原始 OSP 未被修改；
- 与统一裸体/组集成：同一输出模组自动准备 `Necoco Unified Body - UBE`/`- Standard`，新 UBE 转换项目加入 `Necoco Full Conversions`、`UBE`、`UBE Female`，组内包含 2 个统一裸体项目和 UBE 转换项目；未被错误标记为 superseded；
- 独立 BodySlide 6.2 组构建成功（`--groupbuild="Necoco Full Conversions" --preset="-Zeroed Sliders-" --trimorphs --quiet`，3 个项目：M Charm UBE + 2 个统一裸体；exit 0）。`AE_M_Charm.tri` 24,538,582 bytes，包含 `Necoco Match V1 Auto`、`Necoco Match Burger Auto`、`Necoco_Boob_Base`、`Necoco_Body_w|o_Boob`、`TIANTIANQUAN`、`Necoco_Body_Addon_Leg`、`Draenei_Leg` 等新增滑块；统一裸体 TRI 13,916,121 bytes、BaseShape 32,512 顶点，校验通过；
- 从独立可信构建输出根收集成功：3 个服装文件 + 6 个统一裸体文件写入测试输出，统一裸体状态 `built`；
- 无头 GUI 测试：来源切换到 UBE、扫描 1990 项、筛选 M Charm、转换 M Charm UBE、取消“只看待转换”后对已转换项重新转换、清单更新、自动隐藏已转换项、界面重建切到中文且保留筛选；CBBE/3BA 回归（`Phoenix_Dress`）扫描与转换通过；
- 升级兼容性：`0.2.0` 已构建的统一裸体指纹与 `0.3.0` 计算结果一致，升级不会重置已构建的统一裸体状态（真实输出读数 `built`）；
- 真实 MO2 VFS 自动构建和游戏内视觉效果仍未纳入自动测试（与 0.2.0 相同）。

### 0.2.0 自动统一裸体

- 自动生成两个裸体项目（`Necoco Unified Body - UBE` / `- Standard`）：269 滑块、`BaseShape` 32512 顶点、`Textures\!UBE\Body\femalebody_1_d.dds`；
- 独立 BodySlide 6.2 组构建成功：两个项目均输出 `_0.nif` / `_1.nif` / `.tri`；NIF 为 `BaseShape` 32512 顶点 + UBE 皮肤，TRI 13,916,121 bytes 且含 Necoco 滑块数据；
- 写入标准路径与 `!UBE\Body` 路径后再次校验通过；重复收集幂等（不会重复复制/覆盖）；
- 模拟旧输出（含旧 `0Kaidan` 全局 `FemaleBody` 项目）时：旧项被标记取代、移出构建组、旧 OSP 移入备份；新裸体项目正常加入组；
- 没有构建结果时回退 `UBE 2.0 1` 原生 UBE 裸体成功（202 滑块 TRI，BaseShape 32512 顶点/UBE 皮肤）；重复收集不反复复制；
- 故意放入更新时间的 CoS 3BA 裸体候选会被拒绝（`缺少 BaseShape 形状（实际: 3BA）`），随后安全回退原生 UBE，并备份旧输出文件；
- 故意放入更新时间的旧 `0Kaidan` 裸体候选（31,239 顶点）会被精确顶点校验拒绝（`31239 != 32512`），随后安全回退原生 UBE；
- 模拟从 `缓存文件-bodyslide` 收集成功；模拟 MO2 modlist 的置顶、禁用 CoS、备份、重复执行、移除输出后恢复 CoS 均通过；跨 profile 回滚不会误启用；
- 构建前优先级/组内容/OSP 可见性门禁、构建后本次新生成裸体文件检查、仅统一裸体快速组均通过；
- 中/英语言选项：GUI 运行中切换与标题/按钮/日志更新、CLI `--lang en` 的 help/doctor/convert/collect、核心消息英文输出均通过；
- 仍在真实 MO2 VFS / 游戏内未实测；详见 `TEST_REPORT_0.2.0_CN.md`。

### 0.1.0 转换引擎基线

- 适配后的转换引擎在当前 1968 个启用模组环境下可用；
- 目标 Necoco 身体/脚/手：32512 / 8837 / 15500 顶点，269 / 69 / 43 滑块；
- UBE Tailor 参考场 cache 对 Necoco 身体构建成功（reference→base mean 0.0127）；
- 扫描到 4224 个 UBE/其它相关项，其中 2921 pending、676 个已有 CBBE/3BA BodySlide 项目；
- **`Caenarvon\Phoenix\Phoenix_Dress` 直接 CBBE/3BA → Necoco 转换成功**：15 形状、旧 3BA 身体隐藏、Necoco body 添加、push-out 4159 点、10.4 秒；输出 283 滑块、Auto 4 个、Necoco 20 个、原路径 `meshes\Caenarvon\Phoenix\Phoenix_Dress`；
- 用独立 BodySlide 6.2 构建成功：`Phoenix_Dress.tri` 21.96 MB，含 `Necoco Match V1/Burger Auto`、`Necoco_Boob_Base`、`Necoco_Body_w|o_Boob`、`Necoco_Hand`、`TIANTIANQUAN`、`Necoco_Body_Addon_Leg`、`Draenei_Leg`。
- 其余测试细节见 `TEST_REPORT_0.1.0_CN.md`。

---

## 限制

- 当前仅支持 **已有 CBBE/3BA BodySlide 项目** 的服装；无项目时的 stage1（vanilla→CBBE）调用未在本轮实测，可能较慢或失败。
- 仅身体/服装几何、权重等由 UBE Tailor 引擎处理；不生成新 ESP、不修改原 ESP、不处理 localized plugins（与 UBE Tailor 相同限制）。
- 目标只有 Necoco 269 滑块身体；不像“Necoco Tailor 0.1.0”那样只做 UBE→Necoco 的简单 kNN。转换时间较长（每件约 5–15 秒），批量转换请先筛选一套服装。
- 转换质量依赖 UBE Tailor 的几何适配；该引擎在 CBBE/3BA→UBE 上已有大量使用，但 Necoco 身体比 UBE 多 3214 个胸部顶点，我们已用参考场验证吻合（mean 0.0127），仍建议先在游戏里测试少量服装。
- HDT-SMP 物理、SMP 安全网、高跟脚型、旧 3BA BODYTRI 中和等沿用 UBE Tailor 的实现；部分极端模组可能仍需手动修复。
- 自动统一裸体默认使用本工具目标身体（Standalone Repack 1.1.1，269 滑块）；若改用 AIO 等其他 Necoco 版本，请同步修改 `body_mod` / `body_osp` / `body_set` 并确认项目仍是 269 滑块或相应版本。
- 原生 UBE 裸体不提供 3BA 式的独立下体细节覆盖层；自动统一只保证裸体与服装使用同一套 UBE Necoco 身体/皮肤，不添加额外的下体外露 addon。
- 普通 UBE 2.0 → Necoco 路径只传递身体参考滑块：不重做几何/权重/抗穿模/SMP/高跟，不转移 Feet/Hand 专用参考；鞋、手、饰品等需测试，极端预设下可能有少量穿插，必要时调低 `match_cutoff` 后重新转换。
- UBE 2.0 UniBoob 模式只在普通 UBE 路径之上重塑**胸口前方**的布料（约 z 80–107、|x|≤16、身体前侧）；不改角色裸体、不重建整件服装，不改变拓扑/UV/法线/骨骼权重/材质/SMP；鞋、手套、敞开胸口或胸口离身体太远的项目会失败；游戏内视觉与真实 BodySlide 构建尚未验证。
- UBE 2.0 扫描只处理已安装的 BodySlide SliderSet（含 `SourceFile`/`ShapeData`）；纯 BSA 内没有 BodySlide 项目的服装不处理。UBE 2.0 的 Preview、SoS/TNG、碰撞对象、男性附件会被自动过滤。
- UBE 2.0 路径与独立版 `Necoco Tailor 0.1.0` 使用同一套 kNN 滑块传递逻辑；不要同时启用两个输出模组中的同名 UBE 转换项目，建议停用旧的 `Necoco Tailor Output`。
- 自动流程会禁用 `CoS-Body-Package-Necoco-001` 以阻止 3BA BodyPack 覆盖裸体；依赖 CoS 体型/档案的功能可能失效，可按“备份与回滚”重新启用。
- MO2 运行期间不能自动改 modlist；首次启用置顶/禁用冲突需要关闭 MO2 后点一次“启用输出并统一裸体”。
- 不处理男性、LE、FO4。

---

## 许可 / 致谢

- 转换引擎：**UBE Tailor** by Desertravel（GNU GPL v3 or later）— 本工具的 `ubecore\` 是其女性转换源的适配副本（已修改：Necoco 目标、Auto 残差、原路径输出、无插件、内联 worker）。
- UBE 2.0 → Necoco 滑块传递路径沿用本项目上一版 **Necoco Tailor 0.1.0** 的实现（同为本项目 GPLv3 代码；OSD 格式与 kNN 思路参考 UBE Tailor），现在整合进 `nt_core.py` / `ube_bridge.py`。
- UBE 2.0 UniBoob 胸部重塑由本项目 `ube_uniboob.py` 实现（本项目 GPLv3）；复用 UBE Tailor 的 `nif_patch.py` 原地改写 SSE NIF 顶点与包围球，其余块保持字节不变。
- [PyNifly](https://github.com/BadDogSkyrim/PyNifly)（GPLv3，随附）。
- Python、numpy、scipy、tkinter 随附于 `python\`。
- 本工具同样以 **GNU GPL v3 or later** 发布；详见 `LICENSE` / `CREDITS.md`。
- 原始 UBE 2.0、CBBE 3BA、Necoco Body、BodySlide 及服装模组均由各自作者提供，不随本工具分发。
