# Necoco Tailor Full 0.5.1 测试报告（CBBE UniBoob 仅前胸 + 防重复转换）

日期：2026-12-31  
环境：Windows，MO2 profile `JueLunV6.1 -VC`，`D:\SkyrimSE\iniRePather-Skyrim`，工具自带 Python 3.12 / PyNifly / numpy / scipy。除特别说明外，真实测试均在隔离临时 HOME/输出目录中完成；真实输出模组 `Necoco Tailor Full Output` 与 modlist 未被本报告的自动化测试修改。

## 问题与根因

用户反馈：`hololive Shirogane Noel` 在重建/重新转换后身体完全不对、背部凹陷。

1. **把已转换的构建结果当成了 CBBE 原始源**  
   UBE Tailor 适配引擎的 `prepare_sources` 对“自带 CBBE/3BA BodySlide 项目”的服装优先读取游戏当前生效的已构建网格（`meshes\...\upper_1.nif` 等）。本工具的输出模组覆盖原 mesh 路径，且用户环境中 BodySlide 构建结果位于服装模组目录。若之前已转换并构建过，这份“游戏当前网格”就是旧的 UBE/Necoco 转换结果（`BaseShape` 带 `!UBE` 皮肤）；再次转换时它被当作 CBBE 源，再次 conform 到参考，造成身体二次变形。
   - 复现证据：`Hololive Shirogane Noel - upper` 被污染的 `upper_1.nif` 含 31,048 顶点、`Textures\!UBE\Body\femalebody_1_d.dds` 的 `BaseShape`；从该网格转换得到的 `Necoco Auto - ... - upper` 也有 31,048 顶点 `BaseShape`、包围盒 y[-14.2, 8.5]（正常 Necoco 身体为 32,512 顶点、y[-12.4, 8.2]），且没有旧 `3BA` 隐藏身体。用修正后的代码从干净 CBBE `ShapeData\upper.nif`（8 个形状，含 `3BA` / `3BA_Vagina` / `3BA_Anus`）转换则输出 32,512 顶点 `BaseShape`，身体比例正常。
2. **CBBE UniBoob 把整件衣服拟合到 `Uni_everything` 全身参考**  
   `UBE 2.0 Uni_everything` 在胸部提供束胸桥接，但在背部/腹部/头部等区域与普通 Necoco 目标存在差异。0.4.0 起的 CBBE UniBoob 模式把整个 field target 直接替换为 `Uni_everything`，因此覆盖背部/躯干的服装会被带动（干净 Noel upper 的 `upperclothHiPoly` 背面平均外移 0.175、最大 1.106）。这与前一个重复转换问题叠加，造成用户看到的身体/背部严重异常。

## 修复内容

1. **源网格保护（`ubecore/tailor_core.py`）**
   - CBBE UniBoob 转换（`full_bridge`）现在固定优先使用干净 CBBE/3BA BodySlide `ShapeData` 源；普通 CBBE 转换对清单中已有记录的重转 base 也强制使用干净源（`FORCE_CLEAN_SOURCE`）。
   - 新增 `_already_converted(path)`：检测当前生效的 loose 构建网格是否存在带 UBE 皮肤且 ≥20,000 顶点的 `BaseShape`。
   - `prepare_sources` 对自带 CBBE/3BA 项目的服装：若检测到当前网格已是 UBE/Necoco 转换结果，则改用 `cbbe_sources()` 中该项目原始 `ShapeData` 源 NIF，并写入日志。
   - `_projects_map` 排除 SliderSet 名称或 DataFolder 以 `Necoco Auto -` / `Necoco Unified Body` 开头的生成项目，避免本工具或其它生成结果被当作干净 CBBE 源。
2. **CBBE UniBoob 仅前胸混合（`full_bridge.py`）**
   - `_load_uniboob_ref` 同时加载普通 Necoco 场与 Uni_everything 场，按 `ube_uniboob.chest_weight`（前胸区域平滑权重）仅将 `Rtb` / `T3tb` 在前胸混合到 UniBoob 目标，其余区域保持普通 Necoco 场。
   - 身体 `BaseShape`、旧 CBBE 身体形状、以及服装的背部/腹部/四肢不再被 UniBoob 全身参考带动；普通模式不变。
3. 版本升为 **0.5.1**；README、README_EN、CREDITS、SOURCE_BUILD 更新；新增本报告与发布说明。

## 真实样本验证（隔离临时输出）

### A. 干净 CBBE 源：Noel upper 普通 vs UniBoob

- 干净源：`Hololive Shirogane Noel Outfit\CalienteTools\Bodyslide\ShapeData\Hololive Shirogane Noel Default [3BA]\upper.nif`。
- 普通 CBBE 转换：8 个形状（含旧 `3BA`、`3BA_Vagina`、`3BA_Anus` 与 32,512 顶点 `BaseShape`），`UBE parts ['body']`，隐藏 `BaseShape` 1,464 顶点，`body fit 0.016`。
- 修复后的 CBBE UniBoob 转换：同样 8 个形状、32,512 顶点 `BaseShape`，隐藏/旧身体与普通模式一致；仅前胸服装发生明显位移。
- 区域位移（UniBoob − 普通）：
  - `upperbeltsclothHiPoly`：前胸平均 |d| 0.126（最大 0.701），背面平均 0.000（最大 0.014）；
  - `upperclothHiPoly`：前胸平均 0.146（最大 0.571），背面平均 0.000（最大 0.000；修复前背面平均外移 0.175、最大 1.106）；
  - `uppershouldersHiPoly`：前胸平均 0.095（最大 0.926），背面最大 0.000；
  - 胸甲 `leftbreastmetalHiPoly`：前侧最大 0.104，背面最大 0.000；
  - 旧 `3BA` 身体：背面/腹部平均 0.000（修复前背面平均外移 0.166、腹部最大 3.069），`3BA_Vagina` / `3BA_Anus` 位移 0.000；
  - `BaseShape` 位移 0.000。

### B. 被坏构建污染的 Noel upper：源保护复现

- 当前真实环境中 `Hololive Shirogane Noel Outfit\meshes\...\upper_1.nif` 为 31,048 顶点 UBE 坏构建（重命名后用临时输出测试；未改写真实项目）。
- 不修改 `prepare_sources` 时，修复后的 `prepare_sources` 检测到该网格并改用干净 `ShapeData\upper.nif`：
  - 输出 8 个形状（含旧 `3BA` / `3BA_Vagina` / `3BA_Anus` 与 32,512 顶点 `BaseShape`）；
  - 不再使用 31,048 顶点的坏 `BaseShape`；
  - 转换成功（1 项，无失败）。

### B2. 全部 9 个 Noel 部件（临时输出，默认源选择）

- 在当前被坏构建污染的源模组状态下，用 0.5.1 的默认流程（不手工指定源）转换全部 9 个 CBBE/3BA UniBoob 项目：**9 项成功、0 失败，用时约 49 秒**。
- `upper` / `upper slutty01` / `upper slutty02`：均输出 32,512 顶点、y[-12.4, 8.2] 的正常 Necoco `BaseShape`，并带回各自的旧 `3BA` / `3BA_Vagina` / `3BA_Anus` 隐藏身体（旧 `3BA` 顶点数分别为 15,911 / 18,436 / 17,051）。
- 强制干净源后，`gauntlets` 正确保留旧 `Hands_old3BA`（6,374 顶点）并添加 UBE `Hands`（15,500 顶点，隐藏在 0）；其余部件输出形状与干净 CBBE 源一致（boots、circlet、gauntlets、panty、skirt、torso 本身不含 CBBE 3BA 身体，故没有 `BaseShape`，这是正常结构）。

### C. Cinder Phantom Bodysuit（CBBE UniBoob 回归）

- `Milltina_body`（8,735 顶点）：UniBoob − 普通，胸前中心 92 顶点平均向前 **0.394**；总体平均位移由 0.4.0 的 0.137 降到 **0.014**；非胸口区域最大位移 **0.001**。
- 胸口 z≈95 内凹量（中线最前 Y − 侧胸最前 Y）：普通 **1.060 → UniBoob 0.076**，束胸效果保持不变。
- 旧 `3BA`（0.186→0.000）、`3BA_Vagina`（0.294→0.000）、`3BA_Anus`（2.373→0.000）全部不再被 UniBoob 参考带动；`BaseShape` 仍为 32,512 顶点且两种模式完全一致。
- 新增受保护源测试：用本工具生成的 UBE `BaseShape` 转换 NIF 模拟“游戏已构建网格”，验证 `_already_converted` 能识别，且 `prepare_sources` 会回退复制原始干净 CBBE 源（形状集合匹配干净源、不含 `BaseShape`）。

## 自动化测试

全部在隔离 HOME/输出目录下运行：

- `tests/test_uniboob_path.py`：**全部通过**。新增：源自吞保护 worker（`guard`）、旧 CBBE 身体形状必须不变、非胸口区域位移阈值。
- `tests/test_ube_path.py`：**全部通过**（普通 UBE 滑块传递、M Charm UBE +67 滑块、统一裸体/组集成）。
- `tests/test_ube_uniboob_path.py`：**全部通过**（UBE 2.0 UniBoob 几何/OSP/OSD/NIF 不变量、ready 项、失败项、模式 helper）。
- `tests/test_find_mo2_ini.py`：**全部通过**。
- `py_compile`：修改过的 `nt_core.py`、`full_bridge.py`、`necoco_full_gui.py`、`necoco_full_tailor.py`、`ube_bridge.py`、`ube_uniboob.py`、`ubecore/tailor_core.py` 及测试文件全部通过。

## 用户现有 Noel 数据处理

- **真实输出模组中之前的 9 个 Noel 项目仍是 0.5.0 生成的坏版本**，本次代码修复不会自动重写它们；必须用 0.5.1 重新转换，再在 BodySlide 重建并收集。
- 推荐 GUI：打开 0.5.1 工具 → 来源选 `CBBE / 3BA → Necoco（UniBoob 束胸参考）` → 扫描并筛选 `Shirogane Noel` → 取消“只看待转换”或直接选中已转换的 9 项 → 点“转换选中”（覆盖项目）→ 重启 MO2 → BodySlide 用 `-Zeroed Sliders-`（或你的正常预设）Batch Build 这 9 项 → 收集。
- 或 CLI（替换为 0.5.1 后）：
  ```powershell
  .\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Shirogane Noel" --redo
  ```
  然后照常 BodySlide 构建并运行 `collect`。
- 若 9 项之外还要保留其他 0.5.0 旧转换，也建议在修改过源网格/重新构建后按同样方式重转，避免继续使用 0.5.0 的旧项目文件。

## 限制

- 未在真实 BodySlide VFS 中自动重建并游戏内验收；本轮验证了干净转换、源保护、仅前胸几何、NIF/OSP/OSD 结构和自动化回归。
- 源保护只对“自身带 CBBE/3BA BodySlide 项目”的服装生效；没有 CBBE 项目的 stage1 服装本来就从原始模组网格转换，不走这条回退逻辑。
- 仅检测 loose 构建网格中带 UBE 皮肤的 `BaseShape`；打包在 BSA 中的原始 CBBE 网格不会被误判。特殊作者网格若使用非常规 UBE 纹理命名可能无法识别，但本工具与 UBE Tailor 生成的 `BaseShape` 均使用 `Textures\!UBE\Body\...` 皮肤。
- CBBE UniBoob 仍是几何转换：不改变拓扑/UV/材质；极端深 V、硬质罩杯或远离胸口的布料可能仍需 Outfit Studio 手工微调。
