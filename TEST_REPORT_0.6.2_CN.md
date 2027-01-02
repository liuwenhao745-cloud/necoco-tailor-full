# Necoco Tailor Full 0.6.2 测试报告

日期：2027-01-02  
版本：**0.6.2**（`nt.UNIBOOB_VERSION = 8`）

## 1. 目标

1. 转换后的身体模型是 UBE Necoco，身体部件不缺失：UniBoob 工程不静态隐藏身体；普通转换也不能误隐藏下体。
2. 修复“普通转换后下体/身体消失”：对照完整 3BA 身体（含 `3BA_Vagina`、`3BA_Anus`）判断隐藏；生成的 UBE 身体网格把阴部/肛门分区并入标准身体槽。
3. 保留 5.2 束胸外观：外侧胸部跟随身体预设生长，前中线由外侧带高，避免平胸/Big 下中线鼓出，也避免凹成普通大胸。
4. 三个运行时服装滑块默认都是 0（普通贴身）；`Necoco UniBoob` 拉到 100 才启用束胸基础。
5. 所有转换入口默认强制重转已转换项目（不再需要手动 `--redo`），并保留跳过选项。

## 2. 当前实现

- `ubecore/make_projects.py`：
  - 普通转换的身体隐藏检查使用全部身体形状（含 `3BA_Vagina`、`3BA_Anus`），阈值 1.5。
  - CBBE/3BA UniBoob 工程中，UBE 身体（非 feet/hands 部件）的静态隐藏 `UBEAuto_HideBody` 置空；脚和手保持普通规则。
  - `centre_below_bust` 限制束胸参考中线的前突，`binder_bust` 作为 UniBoob 服装滑条的基础。
- `full_bridge.py`：
  - 胸口中线滑条由外侧胸部（|x| ≥ 5、z 80–108）的最近 8 个顶点增长量带高；外侧保留原身体增长，中线不再单独保持旧束胸映射。
  - 输出模组中的 UBE 身体参考 NIF 复制/修正为 `SBP_32_BODY` 单分区，生成的 UBE 形状也合并分区。
  - 支持 `--workers N` 多进程转换，输出与单进程逐字节一致。
- `ubecore/ube_project.py`：复制/生成的 UBE `BaseShape` 将 `SBP_53_MOD_LEG_RIGHT` 中的阴部/肛门三角面并入主分区 `SBP_32_BODY`，避免标准护甲槽下被游戏隐藏。
- `ube_uniboob.py`：`UNIBOOB_SLIDER_DEFAULT = 0`、`UNIBOOB_SMOOTH_DEFAULT = 0`、`UNIBOOB_SCALE_DEFAULT = 0`；`UNIBOOB_SCALE_GAIN = 1.5`，绕 `(0, 0, 92)` 三轴缩放。
- `nt_core.py`：`VERSION = "0.6.2"`，`UNIBOOB_VERSION = 8`；新增设置项 `convert_workers`。
- GUI / CLI：
  - CLI 的所有 `convert` 来源默认 `use_redo = True`；`--redo` 保留兼容，新增 `--no-redo` 显式跳过已转换项。
  - GUI 的“全部转换（默认重转已有项目）”和“转换选中”都会重转已转换项；UBE 普通来源的 ready 项仍跳过；UBE 的“只看待转换”默认关闭。

## 3. 自动化测试

项目自带 Python 3.12.10 / numpy 2.5.4 / scipy 1.18.1。测试均使用隔离临时输出，不改真实输出项目。

| 测试 | 结果 |
|---|---|
| `test_body_hide.py` | 通过：Fairy Queen `clothtop1` 的 `BaseShape` 32,512 顶点，隐藏 **0** |
| `test_uniboob_path.py` | 通过（含真实 MO2 环境 worker） |
| `test_ube_uniboob_path.py` | 通过 |
| `test_ube_path.py` | 通过 |
| `test_find_mo2_ini.py` | 通过 |
| `test_convert_parallel.py` | 通过：normal/uniboob 各以 1 和 2 进程转换，输出逐字节一致（各 11 个文件） |

`test_uniboob_path.py` 关键结果：

- `BaseShape` 几何 UniBoob 与普通模式逐顶点差异 **0.000000**；默认滑块下身体位移 **0.000000**。
- `BaseShape` 静态隐藏顶点：普通 **25309** / UniBoob **0**；旧 `3BA`、`3BA_Vagina`、`3BA_Anus` 形状位移均为 0.000。
- 三个运行时滑块只作用于服装（目标 `Milltina_body`），默认值 **0 / 0 / 0**。
- 服装中心 228 个顶点平均前移 2.188；非胸部最大位移 0.002。
- 运行时滑块：`Necoco UniBoob` 0% → 100%：前胸凹陷 **0.973 → 0.176**；`Necoco UniBoob Smooth` 100% 时 **-0.513**。
- `Necoco UniBoob Scale` 0→100：整件服装 X 宽度保持 **51.12**，上胸最前 Y **8.324 → 20.925**。测试中的“width”是整件服装 X 极值，不是胸部带宽度；Scale 公式本身是三轴缩放，胸部带横向也会扩大。
- 真实预设下的服装前胸凹陷量：
  - `UBE_YOIL`：普通 **3.022**；UniBoob 默认 **1.696**；100/60/10 **0.413**；仅 `Necoco UniBoob = 100` 时 **1.101**。
  - `Big`：普通 **2.590**；默认 **1.392**；100/60/10 **-0.220**；仅 `Necoco UniBoob = 100` 时 **0.365**。
- 身体胸部穿出顶点（近似统计）：
  - `UBE_YOIL`：默认 49，100/60/10 为 89；
  - `Big`：默认 0，100/60/10 为 1。

额外的默认重转检查（临时验证脚本，不写入真实输出）：

- 源码检查：CLI 两处 `use_redo = not bool(getattr(args, "no_redo", False))`，无残留 `args.redo`；`convert --help` 同时显示 `--redo` 与 `--no-redo`。
- GUI 选择测试：CBBE 全部转换包含已转换项；选中转换也会重转已转换项；UBE 普通来源包含已转换项但跳过 ready；UBE UniBoob 包含已转换项与 ready 项。

## 4. 真实文件检查（非自动化测试）

- 输出模组的 `UBE SE 2.0 - Necoco Body.nif`：所有 63,180 个三角面位于 `SBP_32_BODY`，不再有 `SBP_53` 分区。
- Fairy Queen `clothtop1` 生成项目：`BaseShape` 32,512 顶点，隐藏顶点 0；22:45 构建的 `clothtop1_1.nif` / `clothtop2_1.nif` 中 `BaseShape` 为 32,512 顶点、单一 `SBP_32_BODY` 分区。
- 当前输出模组转换清单 841 条记录均在修复后重转（时间 21:50 之后，2027-01-01）。

## 5. 限制

- 本轮没有运行 BodySlide 实际构建或游戏内截图；数值来自 BodySlide 公式模拟与真实项目文件。
- 大胸预设下仍可能有少量身体顶点穿出（以上近似统计）；这是穿出而不是身体缺失，可用 `Necoco UniBoob Scale` 手动调整覆盖。
- `Necoco UniBoob Scale` 是三轴缩放；增大它可能同时扩大领口/胸下缘开口，需要按服装微调。
- 已有的旧普通模式/UniBoob 项目不会自动更新文件：需要重新转换、重建 BodySlide 并收集；普通模式不自动标记旧记录，建议使用默认强制重转或显式 `--redo`。
- 程序内的 `UNIBOOB_VERSION = 8` 只能自动标记较旧的 UniBoob 记录；同为版本 8 但由旧代码生成的项目仍建议重转。

## 6. 主要运行记录

- 2027-01-02：在当前安装版上执行 `test_body_hide.py`、`test_uniboob_path.py`、`test_ube_uniboob_path.py`、`test_ube_path.py`、`test_find_mo2_ini.py`，全部通过。
- 2027-01-02：在新增默认强制重转后执行 `test_convert_parallel.py`，全部通过；GUI/CLI 默认重转检查通过。
