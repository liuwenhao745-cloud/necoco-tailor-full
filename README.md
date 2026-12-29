# Necoco Tailor Full 0.2.0

**CBBE / CBBE 3BA 服装 → 完整 Necoco 的一步批量转换工具。**

**中文** | [English](README_EN.md)

发布包下载 / Downloads: [GitHub Releases](https://github.com/liuwenhao745-cloud/necoco-tailor-full/releases)

和 UBE Tailor 相比省掉了这些步骤：

- 不用先跑 UBE Tailor，再另开 Necoco Tailor；
- 不用生成/勾选 `UBE Tailor.esp` 或其它插件；
- 不用在 ESP 里重定向 armor addon；
- 不用手动新建/启用输出模组（MO2 关闭时工具自动置顶启用）；
- 转换结果沿用原服装的 mesh 路径，直接在置顶输出模组里覆盖；内置 BodySlide 构建/收集/自动构建。
- **自动把裸体统一到 UBE Necoco**：自动生成两个裸体 BodySlide 项目（标准 `FemaleBody` + `!UBE\Body\femalebody_tangent`），随服装一起构建、校验并写入输出模组；自动处理输出模组置顶与 3BA 身体包冲突。

> 本工具内部使用了 **Desertravel / UBE Tailor** 的 GPLv3 转换引擎（适配版）来完成 CBBE/3BA 的几何 conform、Necoco 身体/脚/手添加、权重、抗穿模和滑块传递；目标身体改成 **Necoco 269 滑块身体**，输出路径改成原服装路径，并去掉了插件/重定向步骤。详见 `CREDITS.md` / `LICENSE`。

---

## 支持范围

| 来源 | 说明 |
|---|---|
| **CBBE / CBBE 3BA / 3BBB 女性服装** ✅ | 优先支持已有 CBBE/3BA BodySlide 项目（OSP + ShapeData）的服装；当前环境扫描到 676 个 |
| 没有 CBBE/3BA BodySlide 项目的 vanilla/SOS/SAM 等服装 | 可取消勾选“只看已有 CBBE/3BA BodySlide 项目”后显示；会调用 UBE Tailor 的 stage 1（先生成 CBBE 3BA 项目）；该路径未在本轮实测 |
| 目标身体 | 只支持 **Necoco Body for UBE 2.0 (Regular Repack 1.1.1)**，269 有效滑块（含 4 个 Auto、TIANTIANQUAN、14 个 Necoco 专属、28 社区滑块） |
| 男性 / Skyrim LE / FO4 | ❌ 不支持 |
| 已在 UBE 上的普通 UBE 服装 | 用上一版 `Necoco Tailor 0.1.0`（UBE → Necoco）；本工具是 CBBE/3BA 专用 |

需要已安装/启用：

- UBE 2.0 + 它的 **Conversion references**（3BA to UBE 2.0）→ 用于 CBBE/3BA → UBE 基准面；
- CBBE 3BA (3BBB) 的 `CBBE 3BA Ref.nif`；
- Necoco Repack 1.1.1 身体/脚/手；
- BodySlide and Outfit Studio 6.2+；MO2 profile。

---

## 快速开始

1. 解压到游戏目录外（如 `D:\Modding\Necoco Tailor Full`）。压缩包已含 Python 运行时、PyNifly 和全部依赖。
2. 双击 **`Necoco Tailor Full.bat`**。右上角 **Language / 语言** 下拉框可切换 **中文 / English**；切换后界面立即更新，并保存到 `settings.json` 的 `language` 字段。
3. 点 **① 扫描 CBBE/3BA 服装**（约 8–10 秒）。
   - 默认只显示已有 CBBE/3BA BodySlide 项目的服装（当前环境 676 项）；
   - 可按名称/插件名筛选（如 `Phoenix`、`Lune Fluer`、`DawnWitch`）；
   - 列表显示服装 Base、来源插件、类型、槽位、CBBE 项目状态、是否已转换。
4. 选择一套衣服的各个部件（或点 **⚡ 一键转换筛选下全部待处理**；当前筛选下全部待转换项）。
5. 点 **转换选中**。工具会直接生成完整的 Necoco BodySlide 项目（每套约 5–15 秒；顺序单线程），并自动生成统一裸体项目（`Necoco Unified Body - UBE` / `Necoco Unified Body - Standard`）。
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

> 如果 BodySlide 还没有构建裸体项目，**收集**会先回退写入原生 UBE 裸体（`UBE 2.0 1`，202 滑块 TRI，几何/UV 与 Necoco 相同）；之后重新构建/收集会自动升级到完整 269 滑块版。

### 自动构建（可选）

1. 首次转换后关闭 MO2，确认 `Necoco Tailor Full Output` 已在 modlist 顶部启用、冲突的 CoS 身体包已禁用（点 **启用输出并统一裸体** 可自动完成）。
2. 重新打开 MO2，把工具添加为 MO2 可执行程序并从 MO2 启动：
   - 文件：`Necoco Tailor Full\Necoco Tailor Full.bat`（会自动设置 `PYTHONHOME`）
   - 参数：留空
   - 工作目录：`Necoco Tailor Full`（留空也可以，`.bat` 会自己切到工具目录）
   - 不要直接把 `pythonw.exe` + `-s -E necoco_full_gui.py` 填进 MO2（原因见下方排障）。
3. 点 **② 自动构建**：调用 BodySlide 的
   `--groupbuild=Necoco Full Conversions --preset=-Zeroed Sliders- --targetdir=<输出模组> --trimorphs --quiet`。
   组内已自动加入两个统一裸体项目；构建后会自动收集并写出两套裸体路径，无需再手动收集。
   - 如果服装已经构建过、只想快速重建裸体：勾选旁边的 **仅统一裸体**（或 CLI `build --body-only`）。它只构建专用组 `Necoco Unified Body`（两个裸体项目），不会重建全部服装；之后同样会自动收集裸体。
   - 不勾选“仅统一裸体”会重建完整组（当前约 820 项），可能耗时几十分钟；GUI 在项目很多时会先弹窗确认（超时 2 小时），CLI 可用 `build --timeout` 调整超时。
4. 若工具不是从 MO2 启动，按钮会禁用并给出明确提示。

### 从 MO2 启动时窗口一闪就没（已修复）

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
- **构建前检查**：自动构建会先确认 BodySlide 的虚拟 `SliderSets` 中真的能看到两个统一裸体 OSP；如果输出模组尚未启用或 MO2 未重启，会直接提示，避免静默漏构建。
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
| `unify_body` | `true` | 是否自动生成/构建/收集统一 UBE Necoco 裸体 |
| `body_fallback_mod` | `UBE 2.0 1` | 裸体项目尚未构建时，回退使用的原生 UBE 裸体模组 |
| `body_fallback_to_native` | `true` | 是否允许回退；关闭后未构建就只报告缺失 |
| `body_group` | `Necoco Unified Body` | 只包含两个统一裸体项目的专用 BodySlide 组 |
| `build_output_mods` | `["缓存文件-bodyslide"]` | BodySlide 手动构建可能写入的模组名；只有这些模组、输出模组和 `overwrite` 会被收集 |
| `disable_conflicting_body_mods` | `true` | 置顶输出时是否自动禁用冲突身体包 |
| `body_conflict_mods` | `["CoS-Body-Package-Necoco-001"]` | 要禁用的 3BA 身体包列表；置空可保留 CoS 功能 |

修改 MO2/profile 后需重启本工具（UBE Tailor 引擎在启动时加载）。GUI 修改配置会写回 `settings.json`。

---

## 命令行

```powershell
.\python\python.exe -s -E necoco_full_tailor.py doctor
.\python\python.exe -s -E necoco_full_tailor.py scan --filter "Phoenix"
.\python\python.exe -s -E necoco_full_tailor.py scan --all-cbbe --filter "DawnWitch"
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix_Dress" --limit 1
.\python\python.exe -s -E necoco_full_tailor.py convert --filter "Phoenix" --limit 20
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

## 实测状态（0.2.0）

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
- 自动流程会禁用 `CoS-Body-Package-Necoco-001` 以阻止 3BA BodyPack 覆盖裸体；依赖 CoS 体型/档案的功能可能失效，可按“备份与回滚”重新启用。
- MO2 运行期间不能自动改 modlist；首次启用置顶/禁用冲突需要关闭 MO2 后点一次“启用输出并统一裸体”。
- 不处理男性、LE、FO4。

---

## 许可 / 致谢

- 转换引擎：**UBE Tailor** by Desertravel（GNU GPL v3 or later）— 本工具的 `ubecore\` 是其女性转换源的适配副本（已修改：Necoco 目标、Auto 残差、原路径输出、无插件、内联 worker）。
- [PyNifly](https://github.com/BadDogSkyrim/PyNifly)（GPLv3，随附）。
- Python、numpy、scipy、tkinter 随附于 `python\`。
- 本工具同样以 **GNU GPL v3 or later** 发布；详见 `LICENSE` / `CREDITS.md`。
- 原始 UBE 2.0、CBBE 3BA、Necoco Body、BodySlide 及服装模组均由各自作者提供，不随本工具分发。
