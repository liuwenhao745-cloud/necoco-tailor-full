# Necoco Tailor Full 0.4.0 测试报告（UniBoob 束胸参考模式）

日期：2026-12-31  
环境：Windows，MO2 profile `JueLunV6.1 -VC`，游戏目录 `D:\SkyrimSE\iniRePather-Skyrim`，工具自带 Python 3.12 / PyNifly 环境。

## 新增功能

- 新增 `CBBE / 3BA → Necoco（UniBoob 束胸参考）` 来源（CLI `--source uniboob`）。
- 几何阶段使用 UBE 2.0 Conversion references 中的 UniBoob 参考 `UBE 2.0 Uni_everything`（默认）拟合服装；输出仍是 Necoco 项目、原 mesh 路径、Necoco 269 滑块、权重与抗穿模。
- 新增 `uniboob_ref` 配置（默认 `UBE 2.0 Uni_everything`）及全局 CLI `--uniboob-ref` 覆盖。
- manifest 新增 `conversion_mode`（`normal` / `uniboob`）与 UniBoob 模式的 `reference`；普通模式记录保持兼容（旧记录视为 `normal`）。
- GUI 第三来源与状态显示（已转换 (普通) / 已转换 (UniBoob)）；CLI 的 `--source uniboob` 与 `--redo` 过滤规则。

## 参考与几何验证

- 正常 Necoco 参考缓存：`reference+slider -> target surface` mean 0.0127、p99 0.3673、max 1.345；`3BA Ref -> reference` mean 0.3196；可用点 31,115 / 31,923。
- UniBoob 参考 `UBE 2.0 Uni_everything`：mean 0.0895、p99 0.7801、max 4.419（阈值 mean ≤ 0.5，通过）。
- 相对正常 Necoco 目标，UniBoob 目标胸部中心（`|x|<2.5`、`z 88–102`、正面）平均向前（-Y）**0.397** 单位；T3 胸前中心平均向前 **0.362**；侧面/腹部/腿部/头部变化明显更小。
- 在本机对比中，`UBE SE 2.0 Uni_All` 的胸部表面与普通 UBE Release Body 相同，没有胸部桥接；`UBE 2.0 Uni_everything` 才是实际束胸桥接参考，因此默认选它。
- 参考加载兼容性：`UBE 2.0 Uni_everything` 位于 `RefTemplates`（没有 `SliderSets` .osp 入口）；`ube_field.parts()` 现在只需 NIF + OSD 即可构建几何场，不再强制 OSP。

## 真实服装转换（隔离临时输出）

测试服装：`Cinder Phantom\Bodysuit`，干净 CBBE/3BA BodySlide 源 NIF（来自 `[SSE] Cinder Phantom` 的 ShapeData），不是已经转换过的 UBE/Necoco 输出。测试用子进程、隔离 `UBE_TAILOR_HOME` 和临时输出目录；真实输出模组未修改。

- 普通模式：生成 `Necoco Auto - Cinder Phantom - Bodysuit`（4 个旧/服装形状 + 添加的 `BaseShape`；隐藏 26,926 / 32,512 个 BaseShape 顶点；滑块数据 262；body fit 0.028）。
- UniBoob 模式：同名项目生成成功（隐藏 28,079 / 32,512 顶点；滑块数据 261；约 22 秒含首次参考缓存构建）。
- 两种模式中新增的 Necoco `BaseShape`（32,512 顶点）顶点差异为 **0.000**。
- 服装形状 `Milltina_body`（8,735 顶点）对比：
  - 胸前中心 92 个顶点平均向前（-Y）**0.395**；平均位移绝对值 0.405，最大 0.800。
  - `z≈95 ± 1.2` 裁面，中线（|x|<1.5）最前 Y 减侧胸（3.5<|x|<7.5）最前 Y 的“内凹量”：普通 **1.060** → UniBoob **0.076**。即普通模式在胸口有明显内凹；UniBoob 版接近平直，形成跨胸束胸桥接。
  - 同一批测试中，非胸口区域变化较小：z<80 平均位移 0.132，z>106 平均位移 0.255（主要来自参考体整体轻微形状差异；添加的 Necoco 身体未变）。
- `convert_bases` 管线（隔离临时输出 + 测试替身让 `prepare_sources` 使用干净源 NIF）：
  - `made = 1`、无失败；
  - manifest 记录：`conversion_mode=uniboob`、`reference=UBE 2.0 Uni_everything`、`source=CBBE/3BA -> Necoco (UniBoob)`、`base=Cinder Phantom\Bodysuit`、`set_name=Necoco Auto - Cinder Phantom - Bodysuit`、`output_path=meshes\Cinder Phantom`、`output_file=Bodysuit`、生成 OSP 存在；
  - 原服装模组未被修改。

## 自动化测试

- 新增 `tests/test_uniboob_path.py`：全部通过（模式 helper/GUI 来源标签、正常 vs UniBoob 真实转换几何、胸口内凹指标、Necoco 身体一致性、`convert_bases`/manifest 管线）。
- 回归：`tests/test_find_mo2_ini.py` 通过；`tests/test_ube_path.py` 通过（UBE 2006 类项目扫描后 1982 项；`M Charm UBE` +67 滑块、479 OSD、17 形状、1.32 秒；统一裸体/组集成通过）。
- CLI 冒烟：`--help` 已显示三种 `--source`；`scan --source uniboob --filter "Cinder Phantom"` 正常识别 9 个 Cinder 项目；`--uniboob-ref` 可用。
- GUI 冒烟：使用 Tk 实际构建主界面（禁用自动扫描后立即销毁），三个来源标签可正确映射回 `cbbe` / `ube` / `uniboob`，版本显示 0.4.0。
- 编译检查：`nt_core.py`、`full_bridge.py`、`necoco_full_tailor.py`、`necoco_full_gui.py`、`ubecore/ube_field.py`、`tests/test_uniboob_path.py` 全部 `py_compile` 通过。

## 未验证 / 注意事项

- 真实 BodySlide 6.2 对 UniBoob 项目的构建输出未在本轮跑（NIF/OSP/OSD/清单结构已检查；项目结构与普通转换相同）。
- 游戏内视觉/手感未验证；建议先用 1–2 件全包裹上衣测试，再批量转换。
- UBE 2.0 输入仍只做滑块传递，不重建几何；要得到束胸版需在源头使用 UniBoob 或先按其说明转换。
- UniBoob + stage1（无 CBBE/3BA BodySlide 项目的服装）未测试；GUI 默认隐藏这类服装，CLI `--all-cbbe` 可包含。
- 不改变拓扑/UV/材质；极端深 V、独立罩杯或带硬装甲的胸部需要手动 Outfit Studio 精修。
- 普通版与 UniBoob 版共用项目名与原 mesh 路径，后转换的覆盖旧项目；切换模式后需重新构建并收集。
