# Necoco Tailor Full 0.1.0

**CBBE / CBBE 3BA 服装 → 完整 Necoco 的一步批量转换工具。**

和 UBE Tailor 相比省掉了这些步骤：

- 不用先跑 UBE Tailor，再另开 Necoco Tailor；
- 不用生成/勾选 `UBE Tailor.esp` 或其它插件；
- 不用在 ESP 里重定向 armor addon；
- 不用手动新建/启用输出模组（MO2 关闭时工具自动置顶启用）；
- 转换结果沿用原服装的 mesh 路径，直接在置顶输出模组里覆盖；内置 BodySlide 构建/收集/自动构建。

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
2. 双击 **`Necoco Tailor Full.bat`**。
3. 点 **① 扫描 CBBE/3BA 服装**（约 8–10 秒）。
   - 默认只显示已有 CBBE/3BA BodySlide 项目的服装（当前环境 676 项）；
   - 可按名称/插件名筛选（如 `Phoenix`、`Lune Fluer`、`DawnWitch`）；
   - 列表显示服装 Base、来源插件、类型、槽位、CBBE 项目状态、是否已转换。
4. 选择一套衣服的各个部件（或点 **⚡ 一键转换筛选下全部待处理**；当前筛选下全部待转换项）。
5. 点 **转换选中**。工具会直接生成完整的 Necoco BodySlide 项目（每套约 5–15 秒；顺序单线程）。
6. 若 MO2 没有运行，转换后会自动把 `Necoco Tailor Full Output` 放到 modlist 顶部并启用（先备份 modlist）。
7. **重启 MO2**，让新输出模组可见；打开 BodySlide：
   - 选组 **`Necoco Full Conversions`**；
   - 预设 `-Zeroed Sliders-`（给 OBody 用）或任意你的 Necoco 预设；
   - 勾 **Build Morphs**；
   - **Batch Build**。
8. 回到工具点 **收集 BodySlide 构建结果**。工具会把 BodySlide 写入 `缓存文件-bodyslide` / `overwrite` 的结果复制到置顶的 `Necoco Tailor Full Output` 中的原 mesh 路径。
9. 启动游戏；OBody 重新应用 Necoco 预设。因为项目已含完整的 269 个 Necoco 滑块，你的 `ILNGary`、`UBE_YOIL`、`Hot Babe`、V1/V2/Burger/Lys 等预设都能作用到这套衣服上。

### 自动构建（可选）

1. 首次转换后关闭 MO2，确认 `Necoco Tailor Full Output` 已在 modlist 顶部启用。
2. 重新打开 MO2，把工具添加为 MO2 可执行程序并从 MO2 启动：
   - 文件：`Necoco Tailor Full\python\pythonw.exe`
   - 参数：`-s -E necoco_full_gui.py`
   - 工作目录：`Necoco Tailor Full`
3. 点 **② 自动构建**：调用 BodySlide 的
   `--groupbuild=Necoco Full Conversions --preset=-Zeroed Sliders- --targetdir=<输出模组> --trimorphs --quiet`。
   直接写到输出模组，无需再收集。
4. 若工具不是从 MO2 启动，按钮会禁用并给出明确提示。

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
| `output_mod` | `Necoco Tailor Full Output` | 输出模组 |
| `group` | `Necoco Full Conversions` | BodySlide 项目组 |
| `extra_groups` | `["UBE","UBE Female"]` | 同时加入，便于预设列表显示 |
| `body_mod` / `body_osp` | Necoco Repack 1.1.1 | 目标身体 |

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
.\python\python.exe -s -E necoco_full_tailor.py collect
.\python\python.exe -s -E necoco_full_tailor.py restore
```

测试转换可用全局 `--out-dir "<绝对测试目录>"`，不启用输出模组、不改 modlist。

---

## 备份与回滚

- 原始服装模组：**只读**，不修改。
- 输出模组：`Necoco Tailor Full Output`（可随时移除；GUI 的“移除输出模组”会先备份到工具 `backups\`）。
- `modlist.txt` 修改前备份到工具 `backups\modlist before Necoco Tailor Full Output ....txt`。
- 若 BodySlide 构建输出写到了 `缓存文件-bodyslide` / `overwrite`，移除输出模组后这些新构建文件可能仍在；请连同对应路径的构建文件一起恢复/删除。
- 若你不确定，先在 MO2 里备份 `缓存文件-bodyslide` 和本输出模组。

---

## 实测状态（0.1.0）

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
- 不处理男性、LE、FO4。

---

## 许可 / 致谢

- 转换引擎：**UBE Tailor** by Desertravel（GNU GPL v3 or later）— 本工具的 `ubecore\` 是其女性转换源的适配副本（已修改：Necoco 目标、Auto 残差、原路径输出、无插件、内联 worker）。
- [PyNifly](https://github.com/BadDogSkyrim/PyNifly)（GPLv3，随附）。
- Python、numpy、scipy、tkinter 随附于 `python\`。
- 本工具同样以 **GNU GPL v3 or later** 发布；详见 `LICENSE` / `CREDITS.md`。
- 原始 UBE 2.0、CBBE 3BA、Necoco Body、BodySlide 及服装模组均由各自作者提供，不随本工具分发。

