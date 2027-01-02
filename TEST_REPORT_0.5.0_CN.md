# Necoco Tailor Full 0.5.0 测试报告（UBE 2.0 输入支持 UniBoob 束胸）

日期：2026-12-31  
环境：Windows，MO2 profile `JueLunV6.1 -VC`，游戏目录 `D:\SkyrimSE\iniRePather-Skyrim`，工具自带 Python 3.12 / PyNifly / numpy / scipy 环境；真实输出模组 `Necoco Tailor Full Output` 未写入。

## 新增功能

- 新增第四输入来源：`UBE 2.0 → Necoco（UniBoob 束胸）`；CLI 为 `--source ube-uniboob`。
- 对已安装的 UBE 2.0 服装做**仅胸口前方**的束胸几何重塑，并保留原有 UBE 滑块数据，继续补全缺失的 Necoco 滑块。
- 对已具备全部 Necoco 滑块的 `ready` 项目，UBE UniBoob 模式允许只做几何重塑（新增 0 滑块、0 OSD、不生成新 OSD 文件）。
- manifest 记录 `conversion_mode = uniboob`、`reference`、`geometry`（重塑形状、移动顶点数、最大位移、胸部评分）与 `source = UBE -> Necoco (UniBoob)`；普通 UBE 记录新增 `conversion_mode = normal`（旧记录按 normal 读取）。
- GUI 来源从 3 项增至 4 项；UBE UniBoob 来源中普通 UBE 已转换项显示“已转换 (普通)”并自动纳入待转换，已 UniBoob 项显示“已转换 (UniBoob)”并需选中重转；`ready` 项显示“已有完整滑块（束胸待转换）”；普通 UBE 来源行为保持原样。
- 新增 `ube_uniboob.py`（几何场、胸部权重、NIF 原地改写）与 `tests/test_ube_uniboob_path.py`。

## 实现与参考

- 复用 UBE 2.0 的 `3BA to UBE 2.0` 参考作为共同参数化：
  - 普通侧：`UBE SE 2.0 Release Body + Release Feet + Release Hands`；
  - 束胸侧：默认 `UBE 2.0 Uni_everything`（由 `uniboob_ref` / `--uniboob-ref` 配置）。
- 在参考参数空间计算 UniBoob 相对普通 UBE 的胸部有限位移，并对参考点做前胸权重（z 约 80–107、|x|≤16、前侧，边界平滑过渡）；离身体 5–8 单位之外的布料不套用位移。
- 用 `ubecore/nif_patch.py` 的 `SseNif` 原地改写 SSE NIF 的顶点位置与包围球；权重、分区、着色器、HDT/SMP 数据保持不变。
- 该 UBE 版 UniBoob 几何不依赖 CBBE 3BA Ref；只使用 UBE 2.0 的 Release 身体与 Conversion references。默认参考若胸口前移不足会报错而不是静默生成普通版。
- 本次构建的缓存签名：普通侧与 `3BA to UBE 2.0` 参考/滑块拟合 mean **0.0127**；`UBE 2.0 Uni_everything` 拟合 mean **0.0895**；胸部加权平均位移 **0.1367**，胸前中心（|x|<3、z 88–102）平均向前 **0.339**。

## 真实样本：Volleyball Shirt（隔离临时输出）

源服装：`[UBE] [Caenarvon] Cosplay Sportdays Volleyball Shirt`（`[UBE] Cosplay Pack`，源 OSP 204 滑块、缺 67 个 Necoco 滑块；形状 `8_shirt` 2,296 顶点 + 外部 `BaseShape`）。

1. 普通 UBE 转换：记录 `conversion_mode=normal`、`source=UBE -> Necoco`，输出 NIF 哈希与源 NIF **完全一致**。
2. 对同一服装切到 UBE UniBoob 来源：扫描不标记为已转换，CLI 状态 `converted-normal`，进入待转换；无需 `--redo` 即升级同一 `Necoco Auto - …` 项目：
   - `+67` 滑块、123 条 OSD 记录、耗时约 1.9 秒（首次构建场缓存另计约 12 秒）；
   - `source=UBE -> Necoco (UniBoob)`、`conversion_mode=uniboob`、`reference=UBE 2.0 Uni_everything`；
   - 原 OSP/NIF/OSD 哈希全部未变化；源服装模组只读。
3. 胸部几何（`8_shirt`）：
   - 544 个顶点位移 > 0.05，最大位移 0.807；
   - 胸前中心 79 个顶点平均向前 **0.320**，侧胸平均向前 0.087；
   - z≈95 胸口切面“中线内凹量”（中线最前 Y − 侧胸最前 Y）：普通 **0.041 → UniBoob -0.406**，从小幅内凹变为向前的跨胸桥接曲面；
   - 远离胸口（z<78、z>108、|x|>17 或背部）顶点最大位移 0.031（<0.05）；
   - 外部 `BaseShape` 完全不变（最大差 0）。
4. NIF 不变量（PyNifly 对比源/输出）：
   - 两个形状的顶点数、三角面、UV、法线、骨骼名称、骨骼权重、贴图引用逐项一致；
   - 输出 NIF 与源 NIF 字节数一致（3,305,168 bytes），仅顶点位置/包围球变化。
5. OSP/OSD：
   - 输出 OSP 滑块名唯一，数量 204 + 67 = 271；
   - 源 OSP 的 204 个滑块（属性 + Data 引用）逐项保持不变；
   - 新增 67 个滑块全部引用新 OSD；新 OSD 可被 `nt_core.read_osd` 解析，所有引用的条目存在。
6. 转换后再次扫描：UBE UniBoob 来源标记为 `converted`，默认不再待转换；`--redo` 会重新纳入。普通 UBE 来源仍按原规则把有转换记录的项视为已转换。

## 已完整滑块项目：Candy Galaxy Dress - upper

源项目：`…Candy_Galaxy_dress - upper`（270 滑块、缺 0 个 Necoco 滑块；形状 `CG_Dress_02`、`CG_Dress_16` 等）。

- 被 UBE UniBoob 来源正确视为待转换；
- 成功仅重塑几何：2 个形状共 **1,842** 个顶点移动（最大位移 0.669）；
- `added_sliders=0`、`osd_entries=0`、`new_osd=None`；输出 OSP 滑块数量/名称与源一致，不生成新 OSD；
- 输出 OSP、NIF 存在，manifest `geometry.moved_vertices=1842`。

## 无胸部布料项目

- 选择 M Charm 的鞋/指甲类无胸部部件执行 UBE UniBoob 转换：`made=0`，返回明确失败原因（没有可束胸的胸部布料），未写入 manifest 记录；未留下半成品项目。
- 普通 UBE 模式对这些部件的原有转换不受影响。

## CLI / GUI

- CLI 端到端（隔离输出）：
  - `convert --source ube-uniboob --filter "Volleyball Shirt" --limit 1 --no-enable --no-unify-body` 返回 0：1 成功、0 失败；manifest `conversion_mode=uniboob`、`geometry.moved_vertices=544`；
  - `scan --source ube-uniboob` 对普通 UBE 已转换项显示 `converted-normal`；对 UBE UniBoob 已转换项显示 `converted`；`ready` 项可被识别。
  - `--help` 已列出 `cbbe / ube / uniboob / ube-uniboob` 来源，`doctor` 输出 UniBoob 参考名。
- GUI 烟测：四个来源标签及映射正确（`cbbe / ube / uniboob / ube_uniboob`）；标题/版本 0.5.0；模式化 `_is_converted` / `_is_pending` / `_ube_status_text` 通过单元测试。未做 Tk 窗口完整点击流程测试。

## 自动化测试

全部使用隔离 `fb.HOME` 与临时输出目录（真实输出、modlist、MO2 配置和真实 `ubecore_home` 设置不被修改）：

- **新增 `tests/test_ube_uniboob_path.py`：全部通过**。覆盖：胸部权重/距离门控；模式化 pending/状态/manifest；普通 UBE→UniBoob 无 `--redo` 升级；真实 Volleyball Shirt 几何指标；NIF 不变量；OSP/OSD 保留与新增；ready 项 geometry-only；非胸部项目失败且不落 manifest；源文件哈希不变。
- `tests/test_ube_path.py`：全部通过（UBE 扫描 1,982 项、M Charm UBE +67 滑块、OSD 479 条、统一裸体/组集成）。
- `tests/test_uniboob_path.py`：全部通过（CBBE/3BA UniBoob 模式、`Cinder Phantom Bodysuit` 胸口内凹 1.060 → 0.076、manifest/OSP/OSD、模式标签更新为 0.5.0）。
- `tests/test_find_mo2_ini.py`：全部通过。
- `py_compile`：`ube_uniboob.py`、`ube_bridge.py`、`nt_core.py`、`full_bridge.py`、`necoco_full_tailor.py`、`necoco_full_gui.py` 及测试文件全部通过。

## 未验证 / 注意事项

- 未用真实 BodySlide 6.2 构建 UBE UniBoob 项目，未做游戏内截图/手感/视觉验收；项目结构、NIF/OSP/OSD、几何指标与 CLI 转换已测。
- 本模式不改变角色裸体；只有覆盖胸口的上衣被重塑；深 V/敞开/露胸服装的裸露部分不会变成束胸，建议先测试 1–2 件全包裹上衣。
- 只改顶点位置/包围球，不改拓扑、UV、法线、权重、材质、SMP/HDT；不重做抗穿模/高跟/权重。极端宽松离体布料（>5–8 单位）或带独立硬质罩杯的服装可能需要 Outfit Studio 手工调整。
- 与普通 UBE 模式共用 `Necoco Auto - …` 项目名和原 mesh 路径；切换模式/重转后必须在 BodySlide 重新构建并收集才会在游戏里生效。
- 普通 UBE 2.0 路径仍只做 kNN 滑块传递；普通 CBBE/3BA 路径和 CBBE UniBoob 路径行为未改变。
- UBE UniBoob 几何需要 UBE 2.0 的 Conversion references 与 Release Body/Feet/Hands；不需要 CBBE 3BA Ref。
- 当前发布包只在本地生成，未上传 GitHub/DwemerMods，也未修改网吧/网站内容。
