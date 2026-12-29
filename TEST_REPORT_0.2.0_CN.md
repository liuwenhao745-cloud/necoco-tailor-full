# Necoco Tailor Full 0.2.0 测试记录

测试日期：2026-12-28；2026-12-29 追加中/英语言测试（Asia/Shanghai）  
环境：`D:\SkyrimSE\iniRePather-Skyrim`，profile `JueLunV6.1 -VC`，MO2 未运行。  
本记录中的构建/收集/优先级/语言测试均写入 `work\` 下的临时目录，未由测试修改真实 modlist 或真实输出模组。

## 1. 版本与编译

```
Necoco Tailor Full 0.2.0
UBE Tailor core: 0.11.2-beta | READY: True
Ref: body BaseShape 32512 verts 269 sliders
Ref: feet Feet 8837 verts 69 sliders
Ref: hands Hands 15500 verts 43 sliders
unify body: True | fallback mod: UBE 2.0 1 | conflict mods: ['CoS-Body-Package-Necoco-001']
```

- `nt_core.py` / `necoco_full_tailor.py` / `necoco_full_gui.py` / `full_bridge.py` 全部 `py_compile` 通过。
- CLI `--help`、`doctor` 通过；GUI 启动冒烟测试通过（Tk 窗口创建、模块导入、进入 mainloop 正常，无 traceback）。

> 注：当前工具目标 `UBE SE 2.0 - Necoco Body`（Standalone Repack 1.1.1）的 OSP 实际为 **269 滑块**；AIO v2.1 的 OSP 为 264 滑块。自动统一裸体从工具当前目标 OSP 复制，因此和转换服装一致，使用 269 滑块数据。

## 2. 自动生成统一裸体项目

模拟真实旧输出（复制真实 `necoco_tailor_manifest.json`、`Necoco Full Conversions.xml` 和旧的 `0Kaidan` 全局 `FemaleBody` 项目/文件）后运行 `ensure_unified_body_project()`：

- 生成：
  - `CalienteTools\BodySlide\SliderSets\Necoco Unified Body - UBE.osp`
  - `CalienteTools\BodySlide\SliderSets\Necoco Unified Body - Standard.osp`
- 两个 OSP：
  - `DataFolder = Necoco Unified Body`
  - `OutputPath / OutputFile` 分别为 `Meshes\!UBE\Body` / `femalebody_tangent` 和 `Meshes\Actors\Character\Character Assets` / `FemaleBody`
  - `GenWeights=true`、`PreventMorphFile=false`
  - **269 个滑块**，全部唯一，含 `Necoco_Body_Addon_*`、`TIANTIANQUAN` 等
- 目标 ShapeData 自动复制到输出模组 `CalienteTools\BodySlide\ShapeData\Necoco Unified Body\`：
  - `UBE SE 2.0 - Necoco Body.nif`（3,435,217 bytes）
  - `UBE SE 2.0 - Necoco Body.osd`（22,740,655 bytes）
  - `Necoco Outfit Match.osd`（1,741,003 bytes）
  - `Donut Anus Fixed.osd`（49,946 bytes）
- 构建组成员：819 → 820；旧 `Necoco Auto - Actors - Character - Character Assets - FemaleBody` 已从全部组中移除，新加入两个统一裸体项目；旧 OSP 被移到 `backups\superseded femalebody projects ...\`，不再留在输出模组 `SliderSets` 中。
- 组内排序：两个统一裸体项目排在所有 `Necoco Auto - ...` 成员之前（BodySlide 组构建会先处理它们）。
- 同时生成专用组 `Necoco Unified Body`（只含两个统一裸体项目）。
- manifest：旧全局 FemaleBody 项被标记 `superseded_by_unified_body=true`、`superseded_by=unified_body`；`body_unify` 记录两个项目、目标、6 个输出文件、prepared_epoch、`expected_verts=32512`、`superseded_osp_backups`。
- 二次运行 `ensure`：`prepared=False`、`prepared_epoch` 不变，幂等。

## 3. BodySlide 6.2 实际构建

将两个生成项目与 `ShapeData\Necoco Unified Body` 复制到独立暂存 BodySlide 6.2 目录，使用 `-Zeroed Sliders-` 预设执行组构建：

```
BodySlide.exe --groupbuild="Necoco Unified Body Test" --preset="-Zeroed Sliders-" --targetdir="<临时输出>" --trimorphs --quiet
```

结果：`exit=0`，BodySlide 日志显示 2 个 outfit 全部成功。

输出：

| 文件 | 大小 (bytes) |
|---|---:|
| `Meshes\!UBE\Body\femalebody_tangent_0.nif` | 3,435,303 |
| `Meshes\!UBE\Body\femalebody_tangent_1.nif` | 3,435,303 |
| `Meshes\!UBE\Body\femalebody_tangent.tri` | 13,916,121 |
| `Meshes\Actors\Character\Character Assets\FemaleBody_0.nif` | 3,435,319 |
| `Meshes\Actors\Character\Character Assets\FemaleBody_1.nif` | 3,435,319 |
| `Meshes\Actors\Character\Character Assets\FemaleBody.tri` | 13,916,121 |

校验：

- 两个 NIF 均为 `BaseShape`、**32,512 顶点**、diffuse `Textures\!UBE\Body\femalebody_1_d.dds`；
- 两个 TRI 均 13.9 MB，包含 `Necoco` / `Necoco_Boob_Base` / `TIANTIANQUAN` / `Necoco_Body_Addon` 数据；
- 不再包含 CoS 3BA 的 `3BA` 形状或 CBBE 贴图。

## 4. 收集与校验

### 4.1 直接构建到输出模组

对临时输出目录运行 `collect_unified_body()`：

- `status=built`、`fallback_used=false`；
- 6 个文件的 `origin=body_slide_direct`；再次运行 `copied=0`，状态保持 `built`，无重复备份/改动；
- `body_unify.files` 记录每个文件的 origin、source、size、mtime、sha256。

### 4.2 从 `缓存文件-bodyslide` 收集（模拟手工 Batch Build 输出到 MO2 输出模组）

使用假的 mods 根目录，将构建好的 6 个文件放入 `缓存文件-bodyslide`，运行收集：

- `copied=6`、`status=built`、`fallback_used=false`；
- 所有文件 `origin=body_slide`、`source_label=缓存文件-bodyslide`；
- 输出模组获得同样的 6 个文件。

### 4.3 未构建时回退原生 UBE

全新临时输出只生成项目、不构建，运行收集：

- `status=fallback_native`、`fallback_used=true`、`source=native_fallback`、`fallback_mod=UBE 2.0 1`；
- 写入 6 个文件：NIF 为 `BaseShape` 32512 顶点 / UBE 皮肤，TRI 为原生 UBE **202 滑块**版 10,819,049 bytes；
- 输出日志明确提示“回退”；二次收集 `copied=0`，不会反复覆盖。

### 4.4 拒绝错误 3BA 候选

在临时输出放入 CoS `3BA` 裸体（NIF 3BA 18,436 顶点、CBBE 贴图，TRI 13.4 MB）并把 mtime 设为当前时间：

- 校验日志：`已忽略不符合 UBE Necoco 校验的裸体候选: ... _0.nif: 缺少 BaseShape 形状（实际: 3BA）`；
- 未采用 3BA；安全回退原生 UBE；旧文件先备份到 `backups\body before unify ...\`；
- 最终输出 NIF 为 `BaseShape` / 32512 / UBE 贴图。

### 4.5 收集服装时不再误收原始 CBBE/3BA 源文件

额外修复：`collect_built_outputs()` 以前会把所有活动模组当作构建输出来源；若输出模组里还没有构建结果，可能把原始未转换源 NIF 当作“构建结果”复制进输出。现在只信任：

- 输出模组本身（自动构建 `--targetdir` 直接写入）；
- `build_output_mods` 配置的模组（默认 `缓存文件-bodyslide`）；
- `overwrite`；
- **不再扫描活动服装模组**（即使文件 mtime 晚于转换时间也不信任）。若 BodySlide 输出到自定义模组，把该模组名加入 `build_output_mods`。

模拟测试：把活动模组 `SourceMod` 中的同名服装文件 mtime 设为未来时间 → `copied=0`，输出模组没有生成文件；把构建文件放进配置的 `CustomBSOut` 并把 `build_output_mods=["缓存文件-bodyslide","CustomBSOut"]` → `copied=3`，正常复制。

### 4.6 旧 `0Kaidan` 裸体候选被精确顶点校验拒绝

在临时输出放入真实旧 `0Kaidan` 全局 `FemaleBody`（`BaseShape` 31,239 顶点、旧 TRI 13,574,237 bytes）并设为当前 mtime，同时 `expected_verts=32512`：

- 候选校验失败：`BaseShape 顶点数与目标身体不符: 31239 != 32512`；
- 未被采用为统一裸体；回退原生 UBE 并备份旧文件；
- 最终两套路径均为 `BaseShape` 32512 顶点 / UBE 皮肤 / TRI 10,819,049 bytes。

因此不再只依赖 mtime 区分旧 `0Kaidan`、CoS 3BA 与新统一裸体。

## 5. 自动构建 + 收集端到端

在临时配置中把 `vfs_ready`/`find_bodyslide` 指向暂存 BodySlide，直接调用 `run_bodyslide_build()` + `collect_built_outputs()`：

- `run_bodyslide_build` 内部自动 `ensure` 并构建两个裸体项目；exit 0，找到 2 个 TRI；
- 构建前增加了 BodySlide 可见性检查：如果输出模组中的统一裸体 OSP 不在 BodySlide 的虚拟 `SliderSets` 中（例如输出未启用/MO2 未重启），会拒绝构建并提示先启用/重启 MO2，而不是静默漏构建；
- 用缺少输出 OSP 的假 BodySlide 目录验证：`run_bodyslide_build` 返回 False，并列出缺失的 `Necoco Unified Body - UBE` / `- Standard` 与重启提示，没有启动构建；
- 还验证了：输出未置顶/CoS 仍启用时构建直接停止；SliderGroup 缺少统一裸体项目时停止；BodySlide 返回 0 但本次没有新生成两套裸体文件时判定失败；
- `collect_built_outputs` 自动收尾：`status=built`，6 个文件均 `body_slide_direct`；
- 同一流程此前也已在 SnowQueen bra/braf 的独立构建中验证过 BodySlide 命令可用。

### 5.1 仅统一裸体快速构建

新增专用组 `Necoco Unified Body`（只含两个裸体项目），供 GUI 的“仅统一裸体” / CLI `build --body-only` 使用：

- 自动生成该组 XML，仅包含 `Necoco Unified Body - Standard` / `- UBE`；
- 在暂存 BodySlide 中执行 `--groupbuild="Necoco Unified Body"`，exit 0，仅处理 2 个裸体项目（1.8 秒）；
- 随后 `collect_built_outputs()` 自动收集，`status=built`，6 个文件；
- 普通 `build` 仍构建整个 `Necoco Full Conversions` 组（含服装 + 裸体）。

## 6. 模组优先级与回滚

使用假 MO2 目录（`profiles\TestProfile\modlist.txt`）：

初始顺序（第一行最高优先级）：

```
+ModA
+CoS-Body-Package-Necoco-001
+ModB
+Necoco Tailor Full Output
-ModC
+DLC
```

`try_enable_output_mod()` 后：

```
+Necoco Tailor Full Output
+ModA
-CoS-Body-Package-Necoco-001
+ModB
-ModC
+DLC
```

- 输出模组从中间移到顶部，CoS 被禁用；
- 原 modlist 备份为 `backups\modlist before body-unify <stamp>.txt`；
- 状态写入 `backups\body_unify_priority_state.json`；
- 再次执行无改动、不产生新备份；
- `remove_output_mod()`：输出模组移动备份，modlist 移除输出行并**恢复 CoS 为启用**，state 记录 `restored=['CoS-Body-Package-Necoco-001']`；
- 当 `unify_body=false` 时：输出仍置顶，但 CoS 保持启用；
- 模拟 MO2 运行中且尚未就绪：`try_enable_output_mod()` 返回 False 并给出中文提示，不改 modlist；
- 模拟 MO2 运行中且输出已置顶、CoS 已禁用：`try_enable_output_mod()` 只读检查后返回 True（无需改 modlist），不再误报失败；
- state 现在记录 `mo2_dir` / `profile` / `modlist`；模拟 P1 的禁用记录在 P2 执行回滚时不会启用 P2 的 CoS，同一 P1 才恢复；
- `run_bodyslide_build` 在构建前检查优先级；输出未置顶/CoS 仍启用时返回 False 并提示“构建已停止”，不会继续构建；
- GUI 的后台线程改为使用主线程生成的配置快照（不再从 worker 读取 Tk 变量）；整组构建项目数 ≥100 时先弹窗确认，并明确提示可勾选“仅统一裸体”；转换后若输出尚未置顶，弹窗会显示必须先“关闭 MO2 → 启用输出并统一裸体 → 重启 MO2”。

## 7. 中 / 英语言选项测试（2026-12-29）

- GUI 使用临时 `settings.json` 实例化；在运行中切换 **中文 → English → 中文**：
  - 窗口标题、按钮文本随语言立即更新（如 `① 扫描 CBBE/3BA 服装` ↔ `① Scan CBBE/3BA outfits`，`② 自动构建` ↔ `② Auto Build`）；
  - 切换后的新日志使用新语言（`Interface language switched to English.` / `界面语言已切换为中文。`）；切换前已输出的旧日志保留原语言；
  - 语言值写入 `language` 配置项，切换回中文后恢复。
- 用临时英文配置实际执行一次 GUI 自动扫描（3717 项，显示 584 项）：状态栏、Treeview 表头/状态、计数与日志均为英文（如 `Unified body: Built`、`Existing CBBE/3BA project`、`Converted`）。
- CLI：
  - `--lang en --help` 输出英文帮助与全部新参数说明；
  - `--lang en doctor` 和 `doctor --lang en` 均输出英文（`--lang` 可放在命令任意位置）；
  - `--lang en --out-dir <临时目录> convert --filter Phoenix_Dress --limit 1` 完整跑通：进度、完成统计、统一裸体项目、下一步提示均为英文；
  - 同目录 `--lang en collect` 跑通：英文收集提示、原生 UBE 回退提示、警告均为英文，并成功写入 6 个统一裸体文件。
- 核心消息：英文模式下 `ensure_unified_body_project`、`collect_unified_body`、`try_enable_output_mod`、`_modlist_priority_ready` 的返回消息与日志均不含中文；验证了自动生成、回退、优先级置顶/禁用 CoS 的英文输出。
- 新增 `i18n.py`、`README_EN.md`；中文 `README.md` 顶部可切换英文文档。

## 8. 未实测 / 限制

- 未在真实 MO2 VFS 中执行“从 MO2 启动工具 → 自动构建”，仅用暂存 BodySlide 6.2 做等价命令行构建；真实环境首次使用仍建议按 README 重启 MO2。
- 未在游戏内观察 UBE 裸体/服装效果；UBE 原生下体为平滑/被外层皮肤覆盖，统一不会新增 3BA 下体细节。
- 未对真实 modlist 执行置顶/禁用；测试只操作临时文件，实际运行时会先备份 modlist。
- 当前自动流程禁用 `CoS-Body-Package-Necoco-001`；依赖 CoS 3BA 体型/档案的功能可能失效，可按 README 回滚。
- 未批量重建现有 819 个服装项目；现有旧全局 FemaleBody 项会被新裸体项目取代，其余服装项目未改动。
- 默认 `build` 仍会重建完整 `Necoco Full Conversions` 组（约 820 项），可能耗时很久；GUI 已增加确认/2 小时超时与“仅统一裸体”快速选项，CLI 用 `build --body-only`。
- 若手动 BodySlide 输出到 `缓存文件-bodyslide` / `overwrite` 之外的模组，需要在 `build_output_mods` 中登记，否则收集不会扫描。
- GUI 的整组构建确认弹窗、“仅统一裸体”勾选与后台线程配置快照只做了启动冒烟、代码检查和底层函数测试，未做自动点击式 UI 测试；建议首次使用时按 README 步骤操作。
- 英文模式下，UBE Tailor 转换引擎自身输出的少量底层日志保持原语言；工具 GUI、CLI 与主要流程消息已双语化。
