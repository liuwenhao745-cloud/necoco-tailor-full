# Necoco Tailor Full 0.5.3 测试报告

日期：2026-12-31  
版本：**0.5.3**

## 1. 本轮问题

0.5.2 后用户反馈：
- 胸部中间也被一起推得突出，整体像一整块肉；
- 衣服中间的过渡不平滑；
- 明确要求：**衣服里的身体和原本的身体一模一样，只有衣服变化。**

## 2. 根因

1. **0.5.2 修改了内置 `BaseShape`**
   - 服装里的内置身体被改成 UniBoob，几何和自定义 OSD 都变了；身体本身不再是原 Necoco 身体。
   - 大胸预设下整块身体与衣服一起变成圆鼓鼓的一整块，用户看到“胸部像一整块肉”。

2. **0.5.2 把 Uni_everything 的束胸形状整套套到衣服上**
   - 中心填充太强，叠加两侧整体后压，产生明显中心前凸和不平滑的中线过渡。
   - 大胸预设下继续使用参考自己的滑条数据，胸口仍会长得很大。

3. **测试模拟器未按 BodySlide 删除 zap 顶点**
   - 之前把 `UBEAuto_HideBody` 当成普通位移滑条，隐藏顶点没有删除，造成模拟渲染里出现不真实的皮肤穿出和伪影。
   - 已修正：按 BodySlide 逻辑删除 zap 顶点，并用用户真实 BodySlide 构建的 0.5.2 `upper_1.nif` 校验（全部形状顶点数一致、服装最大误差 <0.0003、`BaseShape` 平均误差 0.000）。

## 3. 修复内容

- **撤回所有对内置 `BaseShape` 的修改**：
  - `full_bridge.load_necoco_refs` 不再对 `BaseShape` 做束胸几何，不再写 `Necoco UniBoob Body <hash>.osd`，不再改 `body.osd_files`/`body.osd`。
  - `BaseShape` 仍是 32,512 顶点的普通 Necoco 身体，仍引用普通 `UBE SE 2.0 - Necoco Body.osd`。
- **只改衣服**：
  - `ube_uniboob.natural_target`：服装基础几何只使用 40% 的中心桥接、**不后压两侧**，保持原身体外轮廓和正常覆盖能力。
  - `full_bridge._uniboob_slider_changes`：为服装生成局部 OSD 时，在原身体左右胸部滑条变化的基础上，只给胸口中线增加前移和内收的桥接量；身体 OSD 不变。
  - `make_projects` 使用 `Ref.local_osd`（仅服装滑条传递）而不再修改外部身体数据。
- **构建模拟修正**：测试和导出工具现在按 BodySlide 处理 zap 顶点删除。
- **旧记录待重转**：`nt.UNIBOOB_VERSION` 升为 **3**；0.5.2 及更早的 UniBoob 记录（缺 version 3）自动视为旧的普通转换，请重新转换。

## 4. 验证结果

### 4.1 身体完全不变

- 普通模式 vs UniBoob 模式生成项目中的 `BaseShape`：32,512 个顶点逐一比较 **max diff 0.000**。
- `BaseShape` 的 OSP 外部 OSD 引用集合与普通模式完全一致，均为普通 `UBE SE 2.0 - Necoco Body.osd` 等常规身体数据，不含任何 UniBoob 自定义 OSD。
- `BaseShape` 在 `UBE_YOIL` 下的正面内凹量为 2.99、`Big` 下为 2.40，与普通模式相同；不再被束胸处理。

### 4.2 只有服装变化（正面内凹量，越小越接近束胸）

| Cinder Phantom `Milltina_body` | 普通 | UniBoob 0.5.3 |
|---|---:|---:|
| 基础 | 0.973 | **0.685** |
| `UBE_YOIL` | 3.022 | **1.355** |
| `Big` | 2.590 | **0.502** |

| Noel `upperclothHiPoly` | 普通 | UniBoob 0.5.3 |
|---|---:|---:|
| 基础 | 0.11 | **-0.25** |
| `UBE_YOIL` | 2.94 | **1.22** |
| `Big` | 1.77 | **0.07** |

- 服装基础桥接：Cinder 中心 228 顶点平均前移 +0.204，非胸口最大位移 0.001。
- 大胸预设下服装左右两侧仍按原身体正常生长，仅中线额外桥接；整体不再是 0.5.2 的一整块前凸。

### 4.3 模拟器与真实 BodySlide 构建对照

- 用修正后的模拟器对真实 0.5.2 项目（`Necoco Auto - … - upper`）应用 `UBE_YOIL`，与用户 23:13 真实构建出的 `upper_1.nif` 对比：
  - 全部形状顶点数一致；
  - 服装顶点最大误差 **<0.0003**，平均误差 0；
  - `BaseShape` 顶点数 31,080 一致、平均误差 0（max 0.016）。

### 4.4 自动化回归

- `tests/test_uniboob_path.py`（CBBE UniBoob；断言 BaseShape 几何不变、BaseShape OSD 引用与普通一致、真实 UBE_YOIL/Big 预设下服装效果；zap 处理后的预设指标）
- `tests/test_ube_uniboob_path.py`（+Y 方向、Volleyball Shirt、NIF 不变量、旧记录待重转）
- `tests/test_ube_path.py`
- `tests/test_find_mo2_ini.py`

全部通过。

## 5. 未在本轮自动验证

- 真实 BodySlide 可执行文件对 0.5.3 项目的最终构建与游戏内截图；本轮用已验证的模拟器、真实预设数据和自动化测试验证。
- 极端大胸预设下，原身体与较小的束胸外衣在完全覆盖处仍可能有局部穿插（这是“身体必须原样”与“衣服明显压平”之间的物理取舍）；0.5.3 通过让衣服两侧跟随原身体生长、只桥接中线来避免 0.5.2 的整体前凸和深穿模。

## 6. 用户操作

0.5.1/0.5.2 生成的 UniBoob 项目都需要用 **0.5.3** 重新转换，然后重新 Batch Build、收集。

```powershell
.\python\python.exe -s -E necoco_full_tailor.py convert --source uniboob --filter "Shirogane Noel" --redo
```

GUI：来源选 `CBBE / 3BA → Necoco（UniBoob 束胸参考）`，旧项目会显示为“已转换（普通）”或待转换，选中后点转换选中。
