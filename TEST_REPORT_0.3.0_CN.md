# Necoco Tailor Full 0.3.0 测试记录

测试日期：2026-12-29（Asia/Shanghai）  
测试环境：`D:\SkyrimSE\iniRePather-Skyrim`，profile `JueLunV6.1 -VC`，2045 个启用模组，MO2 运行中。  
测试产物：临时目录 `D:\DeepSeekWorkingZone\work\nt_ube_030_test`、`nt_ube_gui_test`、`nt_cbbe_gui_smoke` 等。**未修改真实 `mods\Necoco Tailor Full Output`、真实 `modlist.txt` 或原始服装模组。**

## 1. 环境与版本

- `python -s -E necoco_full_tailor.py --lang en doctor`：
  - `Necoco Tailor Full 0.3.0`
  - `UBE Tailor core: 0.11.2-beta | READY: True`
  - `body BaseShape 32512 verts 269 sliders`、feet 69 / hands 43 sliders
  - 真实输出 `unified body: built`，manifest items 814
- 单元/集成测试：`python -s -E tests\test_ube_path.py`，全部通过。
- 回归：`scan --source cbbe` 正常；无头 GUI 的 CBBE/3BA `Phoenix_Dress` 扫描与转换正常。

## 2. UBE 2.0 扫描

- 直接扫描原有 `scan_outfits`：2006 个 UBE-like SliderSet（1775 `ube-only`、228 `partial`、3 `ready`）。
- 新安全过滤排除 16 项：
  - `UBE 2.0 U.0.7 fix` 的 SoS / TNG Addon 5 项；
  - `UBE 2.0` 的 Preview / Preview (Penis) / SMP Object for 3BA configs 5 项；
  - 6 个 `TRX-ERF ... Futanari/Canine ... trx_schlong` 附件（`schlong` 子串过滤，包含带下划线/驼峰命名的变体）。
- 过滤后 **1990 项**：1759 `ube-only`、228 `partial`、3 `ready`。
- CLI 筛选验证：
  - `scan --source ube --filter "Doomsday"`：9 项（全部 `partial`，236/257 滑块，缺 33）；
  - `scan --source ube --filter "M Charm"`：9 项（全部 `ube-only`，主衣装 `M Charm UBE` 211 滑块，缺 67）；
  - `scan --source ube --filter "M Charm UBE"` 因 filter 同时匹配模组名 `[I] M Charm UBE`，显示该模组 9 项（筛选行为符合“名称或模组”的说明）。
- GUI 来源切换到 UBE 后：1990 项；默认只显示待转换 1987 项（228 partial），隐藏 3 个 `ready`。

## 3. UBE → Necoco 临时输出转换

均写入临时输出目录，未改真实输出/modlist。

| 源 UBE SliderSet | 结果 | 用时 |
|---|---|---:|
| `M Charm UBE`（主衣装，211 滑块，缺 67，17 形状） | `Necoco Auto - M Charm UBE`：**+67 滑块、479 条 OSD、17 形状** | 约 1.2–1.3 s |
| `M Charm Bra UBE`（91 滑块，缺 184，6 形状） | `Necoco Auto - M Charm Bra UBE`：+73 滑块、344 条 OSD | 约 0.54 s |
| `[Doomsday] Belt [UBE]`（236 滑块，缺 33，4 形状） | `Necoco Auto - [Doomsday] Belt [UBE]`：+20 滑块、72 条 OSD | 约 0.62 s |
| `[Doomsday] Boots [UBE]`（236 滑块，缺 33，7 形状） | `Necoco Auto - [Doomsday] Boots [UBE]`：+20 滑块、106 条 OSD | 约 0.58 s |

说明：只写入有实际位移的缺失滑块，所以“缺失数”可能大于实际新增数（如 Doomsday 缺 33、新增 20）。

### OSP / OSD / NIF 校验（`tests\test_ube_path.py`）

- 清单记录 `source = "UBE -> Necoco"`、`mode = "ube"`、`new_set = "Necoco Auto - <原名>"`；
- 新 OSP 的 SliderSet 名称正确；滑块名无重复；总数 = 原滑块数 + 实际新增数；新增滑块全部属于目标身体 269 滑块；
- 新增滑块的 `Data` 文本指向新 OSD（`NT_<hash>.osd\...`），OSD 可被 `read_osd` 解析；
- 输出复制 NIF 与原 NIF SHA256 一致；原始服装 OSP SHA256 未变（只读）；
- `ensure_unified_body_project` 后清单 `body_unify.status = prepared`，2 个统一裸体项目自动生成；UBE 转换记录未被标记 `superseded_by_unified_body`；
- 组 XML：`Necoco Full Conversions` 同时包含 `Necoco Auto - M Charm UBE`、`Necoco Unified Body - UBE`、`Necoco Unified Body - Standard`；`Necoco Unified Body.xml` 只含两个统一裸体项目。

## 4. 独立 BodySlide 6.2 构建

将 `M Charm UBE` 测试输出、原 `M Charm UBE` ShapeData 与 `nt-bs2` 合并到独立暂存目录 `work\nt_ube_full_bs`，执行：

```
BodySlide.exe --groupbuild="Necoco Full Conversions" --preset="-Zeroed Sliders-" --targetdir="work\nt_ube_full_bs_out" --trimorphs --quiet
```

结果：

- 日志：`Command-line build: 3 outfit(s) belong to the specified group(s).`、`All command-line build sets processed successfully!`，exit 0；
- 处理项目：`Necoco Auto - M Charm UBE`、`Necoco Unified Body - Standard`、`Necoco Unified Body - UBE`；
- 生成 9 个文件：
  - `Meshes\!UBE\AE_M_Charm\AE_M_Charm_0.nif` / `_1.nif` / `.tri`；
  - `Meshes\!UBE\Body\femalebody_tangent_0.nif` / `_1.nif` / `.tri`；
  - `Meshes\Actors\Character\Character Assets\FemaleBody_0.nif` / `_1.nif` / `.tri`。
- `AE_M_Charm.tri` **24,538,582 bytes**，包含 `Necoco Match V1 Auto`（17 次）、`Necoco Match Burger Auto`（14）、`Necoco_Boob_Base`（16）、`Necoco_Body_w|o_Boob`（14）、`TIANTIANQUAN`（3）、`Necoco_Body_Addon_Leg`（5）、`Draenei_Leg`（1）等新增滑块名；`Necoco_Hand` 未出现（该服装未覆盖手部形状，符合预期）；
- 两个统一裸体 NIF 均为 `BaseShape` 32,512 顶点；两个统一裸体 TRI 均为 13,916,121 bytes，含 Necoco 数据，`_validate_ube_body_tri(require_necoco=True)` 返回 `(True, 'ok')`；
- 从独立可信输出根模拟收集（`build_output_mods` 指向临时构建输出）：复制 3 个服装文件 + 6 个统一裸体文件，共 9 个；测试输出 `body_unify.status = built`；UBE 清单记录的 `output_path/output_file` 可被现有 `collect_built_outputs` 正常处理。

## 5. GUI 测试（无头 Tk，临时配置/输出）

测试脚本：`work\test_gui_ube.py`、`work\test_gui_cbbe_smoke.py`。

### UBE 来源

- 顶部“Input source”显示 `CBBE / 3BA → Necoco` 与 `UBE 2.0 → Necoco`；
- 切到 UBE 来源后自动扫描：1990 项，状态文案/列标题/筛选框正确；`Only show pending` 勾选时显示 1987 项；
- 筛选 `M Charm UBE`：9 项；选中主衣装 `M Charm UBE` 并转换：成功 1，manifest 更新，表格重新筛选后隐藏已转换项；调试输出 `Necoco Auto - M Charm UBE sliders: 67`；
- 转换为 UBE 后不会调用 `full_bridge.configure`（不依赖 UBE Tailor 引擎），会自动调用统一裸体准备；启用输出按预期由 MO2 状态决定（测试中打桩，不改 modlist）；
- GUI redo：取消 `Only show pending` 后显示 9 项（含已转换的 `M Charm UBE`），选中已转换项再点转换，成功重新转换并覆盖项目文件，说明重转换入口可用；
- 在 UBE 标签下切到中文：界面重建、来源保持 UBE、列标题变为中文、筛选词保留；显示 8 个待处理 M Charm 项（原 9 项中主衣装已转换，隐藏）；
- 英文界面 `reqwidth` 检查并通过；窗口默认尺寸调整为 1380×860 以容纳英文按钮。

### CBBE/3BA 回归

- 无头 GUI 在临时配置/输出下扫描：3717 项总表，其中 814 项有 CBBE/3BA 项目；
- 筛选 `Phoenix_Dress` 并转换成功：输出 `Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress`，GUI 行状态变为 `Converted`，说明清单更新与 `_is_converted/_is_pending` 改造未破坏原有路径。

## 6. 升级兼容性

- 0.2.0 真实输出 manifest 中 `body_unify.fingerprint` 与 0.3.0 计算值一致（测试 `unified body fingerprint compatibility: ok`）；升级 0.3.0 不会重新生成/重置已构建的统一裸体项目。
- 新增 UBE 记录与 CBBE 记录共存于同一 `necoco_tailor_manifest.json`；CBBE 记录 `source` 为 `CBBE/3BA -> Necoco`，UBE 记录为 `UBE -> Necoco`。GUI 内部 `self.manifest` 统一保存 `items` 字典，避免混用两种 schema。
- 本机真实输出在测试前后未改动（测试均使用 `--out-dir` 或临时 settings/output_mod）。

## 7. 未覆盖 / 限制

- 真实 MO2 VFS 下从 MO2 启动并自动调用 BodySlide、真实版主/扫描环境下的自动构建未在本次自动化测试中重跑（与 0.2.0 相同；手动独立 BodySlide 构建已验证）。
- 游戏内视觉效果未验证；UBE→Necoco 的 kNN 传递属于近似，对极端服装、鞋/手/饰品、SMP/高跟仍可能需要手工微调。
- 发布包哈希、GitHub Release 与 DwemerMods 审核状态见交付说明。
