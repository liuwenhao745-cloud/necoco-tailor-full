# Necoco Tailor Full 0.5.2 测试报告

日期：2026-12-31  
版本：**0.5.2**

## 1. 本轮问题

用户反馈：“现在的版本大胸身形看不出区别啊”。用户已用 0.5.1 重新转换 `hololive Shirogane Noel`（9 个部件），并在 BodySlide 用 `-Zeroed Sliders-` 构建；预览过 `UBE_YOIL` / `Big`。

## 2. 根因

1. **前胸 Y 轴方向写反**
   - 角色模型正面是 **+Y**（胸部在 Y≈+8，臀部/背部在 Y≈-8）；`ube_uniboob.chest_weight` 0.5.1 用 `1 - smoothstep(1, 4, y)` 选胸口，实际选中的是背面（Y<1）。
   - 因此 0.5.1 的“仅前胸 UniBoob 混合”实际改的是背面，正面衣物的束胸没有生效。
   - 旧的自动化指标也用 `Y<0` 和 `min Y`，同样测到背面，所以 1.060 → 0.076 等数值是错误区域的结果。

2. **大胸预设的滑条数据仍是普通 Necoco**
   - 即使基础衣物是束胸，应用 `UBE_YOIL` / `Big` 预设时，普通服装局部 OSD 与 `BaseShape` 外部 OSD 仍按普通 Necoco 的胸部膨胀数据变形，胸口会被重新撑开。
   - `UBE_YOIL` 的 122 个预设滑条中，99 个在 `UBE 2.0 Uni_everything` 参考里有对应束胸 OSD，23 个是 Necoco 独有的大胸滑条。

3. **内置 `BaseShape` 没改成束胸**
   - CBBE UniBoob 项目会添加 `BaseShape`。0.5.1 让它保持普通 Necoco 直胸，服装变成束胸后与内置身体不一致；大胸预设下身体仍会恢复乳沟。

## 3. 修复内容

### 3.1 真正的前胸方向

- `ube_uniboob.chest_weight`：`wy = smoothstep(1.0, 4.0, y)`，只在前胸（+Y）生效；后、侧、上胸外、腹部、四肢和头部为 0。
- `ube_uniboob._load_field` 的参考场评分改为 +Y 的中心胸部。默认 `UBE 2.0 Uni_everything` 的中心胸部平均前移评分约 +0.42（实际值由测试输出）。
- UBE 2.0 → Necoco 的 UniBoob 模式也使用同一函数，因此一起修正。

### 3.2 CBBE UniBoob 的滑条数据

文件：`full_bridge.py`

- 读取 UniBoob 参考（默认 `UBE 2.0 Uni_everything`）的 `.osp` 与 `.osd`，优先在参考 NIF 所在模组中查找。
- 对目标 Necoco 269 滑条：
  - **共同滑条**：把参考束胸 OSD 的方向量按 kNN 映射到目标身体；只在前胸用 `normal + (mapped - normal) * chest_weight` 替换；
  - **Necoco 独有滑条**：只在前胸冻结（`normal * (1 - chest_weight)`）；非胸口保持普通变形。
- 服装局部 OSD 由修改后的身体数据通过原有 kNN 传递生成，因此服装在大胸预设下保持束胸参考的变形。

### 3.3 内置 BaseShape 也使用束胸

- 用同一 UniBoob 场，仅前胸把 Necoco 身体参考几何位移到束胸目标；非胸口逐点不变。
- 将修改后的身体 NIF 写入 `env.WORK\uniboob_body\Necoco_UniBoob_Body_<hash>.nif`（私有工作目录，不改角色裸体资产或身体模组）。
- 写入文件：`Necoco UniBoob Body <hash>.osd`，位于输出模组 `CalienteTools\BodySlide\ShapeData\UBE SE 2.0 - Necoco Body\`；`BaseShape` 的外部滑条记录指向此 OSD。文件名包含参考/输入版本哈希，不同版本不会互相覆盖。

### 3.4 旧记录待重转

- 新的 CBBE/UBE UniBoob manifest 记录写入 `uniboob_version = 2`（`nt_core.UNIBOOB_VERSION`）。
- `full_bridge.item_mode` 与 `ube_bridge._rec_mode` 把缺少该字段的 UniBoob 记录视为旧的普通转换；GUI/CLI 显示为“已转换（普通）”/待转换，可自动纳入 0.5.2 重转流程。
- 0.5.1 的干净源保护（`FORCE_CLEAN_SOURCE`、UBE `BaseShape` 自吞检测、`_projects_map` 过滤）保持不变。

## 4. 验证结果

### 4.1 指标定义

以下“正面内凹量”均指 **+Y 正面** z≈95 切面：`侧胸最前 Y - 中线最前 Y`。正值表示中线凹进去（乳沟），越小/为负表示越接近束胸。0.5.1 及以前的旧报告/历史数字使用错误 Y 轴，不能作为正面指标。

### 4.2 Cinder Phantom Bodysuit（真实 CBBE/3BA 源，隔离输出）

| 项目 | 正常模式 | UniBoob 0.5.2 |
|---|---:|---:|
| 服装 `Milltina_body` 基础正面内凹量 | 0.973 | **0.176** |
| `BaseShape` 基础正面内凹量 | 0.897 | **0.089** |
| 服装 + `UBE_YOIL` | 3.022 | **1.367** |
| `BaseShape` + `UBE_YOIL` | 2.987 | **1.182** |
| 服装 + `Big` | 2.590 | **0.657** |
| `BaseShape` + `Big` | 2.397 | **0.544** |

- 前胸中心 228 个顶点平均前移 +0.518；服装非胸口最大位移 0.002。
- `BaseShape` 保持 32,512 顶点；非胸口最大位移 <0.02。
- 参考 `UBE 2.0 Uni_everything` 自身在 `UBE_YOIL` / `Big` 下的正面内凹量约为 **1.23 / 0.50**；修复后的 UniBoob 服装与 `BaseShape` 接近参考。
- 预设模拟直接读取真实 `UBE_YOIL.xml` / `Big.xml`（122 / 145 个 `SetSlider`），按 BodySlide 的 `value/100` 与 `invert` 规则，对生成项目的局部 OSD 和外部 `BaseShape` OSD 逐滑条计算；无缺失数据项。

### 4.3 全部 9 个 Noel 部件（临时隔离输出）

- 0.5.2 转换：**成功 9、失败 0，约 47 秒**。
- `upper` / `upper slutty01` / `upper slutty02`：`BaseShape` 均为 32,512 顶点、y[-12.4, 8.2]，保留各自的旧 `3BA` / `3BA_Vagina` / `3BA_Anus` 隐藏身体。
- `upper` 的 `upperclothHiPoly` 正面内凹量：
  - `UBE_YOIL`：正常 2.94 → UniBoob 0.49；
  - `Big`：正常 1.77 → UniBoob -0.32。
- 其余 6 个不含 `BaseShape` 的部件输出形状正常（boots、circlet、gauntlets、panty、skirt、torso）。

### 4.4 UBE 2.0 → Necoco UniBoob（Volleyball Shirt）

- 前胸中心平均前移 +0.420，侧胸 +0.064；正面内凹量 0.071 → -0.968；远离胸口最大位移 0.001。
- NIF 不变量：源/输出形状的三角面、UV、法线、骨骼、权重、贴图引用逐项一致。
- `ready` 项目 geometry-only 转换与无胸部项目失败路径通过。

### 4.5 自动化回归

全部通过：

- `tests/test_find_mo2_ini.py`
- `tests/test_ube_path.py`（1982 项扫描、M Charm UBE +67 滑块、统一裸体）
- `tests/test_uniboob_path.py`（新增真实 UBE_YOIL/Big 项目 OSD 预设模拟、BaseShape 束胸、旧记录待重转）
- `tests/test_ube_uniboob_path.py`（+Y 方向纯函数、Volleyball Shirt、NIF 不变量、旧记录待重转）

## 5. 未在本轮自动化中验证

- 真实 BodySlide 6.2 可执行文件构建 0.5.2 项目，以及游戏内截图/手感。
- 预设模拟依据 BodySlide 的公开公式与项目文件引用解析；实际 BodySlide 对自定义外部 OSD 的解析需在构建时确认。
- UniBoob + 无 CBBE 项目的 stage1、极低胸/敞开式服装不在本轮范围。

## 6. 用户操作

0.5.1 或更早生成的 UniBoob 项目需用 **0.5.2 重新转换**，再在 BodySlide 中重新 Batch Build、收集；内置 `BaseShape` 也应使用同一预设重新构建。

```powershell
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Shirogane Noel" --redo
```

GUI 中选择 `CBBE / 3BA → Necoco（UniBoob 束胸参考）`，选中旧的 Noel UniBoob 项目重新转换即可。0.5.2 的旧记录自动待重转逻辑会帮助 GUI/CLI 识别这些项目。
