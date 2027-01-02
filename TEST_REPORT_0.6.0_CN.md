# Necoco Tailor Full 0.6.0 测试报告

日期：2027-01-01  
版本：**0.6.0**

## 1. 用户目标

- 身体变化按 **0.5.3**：保持 UBE Necoco 原身体；
- 衣服变化按 **0.5.2**：完整束胸衣型；
- 给转换后的衣服增加两个可调滑块：**UniBoob 程度**、**平滑度**。

## 2. 实现

### 2.1 身体

- 内置 `BaseShape` 的 32,512 个顶点几何与普通转换完全一致，不写自定义 UniBoob 身体 OSD，不改身体滑条、角色裸体。
- 为兼容“原身体 + 更贴身束胸衣”，BodySlide 构建时额外隐藏被衣服覆盖、本来不可见的 `BaseShape` 胸部顶点；不修改可见身体。

### 2.2 服装与两个运行时滑块

在 `CBBE / 3BA → Necoco（UniBoob 束胸参考）` 生成的项目中：

- 服装基础 NIF 改为普通 CBBE/3BA → Necoco 的贴身形状；`BaseShape` 仍是原身体。
- 服装胸部滑条响应仍使用 0.5.2 的完整 UniBoob 映射。
- 新增两个只作用于服装形状的局部 OSD 滑块：
  - **`Necoco UniBoob`**：0–100，默认 **100**。滑块 OSD 为该服装“普通贴身 → 5.2 完整束胸”的顶点差；100% 时基础形状正好是 5.2 束胸。
  - **`Necoco UniBoob Smooth`**：0–100，默认 **60**。滑块 OSD 只增加向前（Y）中线位移，100% 时约 +1.0 cm；不做向内（X）收，不改身体。
- 默认值按 BodySlide 规则写入：多权重项目写 `small`/`big`，单权重项目写 `default`，三者都带上。BodySlide 预设未列出这两个滑块时自动使用默认值（核实自 BodySlide 源码 `SliderData.cpp`、`SliderManager.cpp` 和 `BodySlideApp.cpp` 的默认值逻辑）。
- 旧 UniBoob 记录（`uniboob_version < 6`）自动待重转。

### 2.3 范围

这两个滑块加在 CBBE/3BA UniBoob 项目中（用户当前 Noel 项目走这条路径）；`UBE 2.0 → Necoco（UniBoob）` 输入模式保持原有行为。

## 3. 验证结果

### 3.1 自动化测试

- `test_uniboob_path.py`：通过。覆盖 BaseShape 不变、两个滑块的默认值和 OSD 目标、UniBoob 0/100 与平滑度对服装内凹量的影响、BaseShape 的 OSD 引用不变、额外隐藏顶点只增不减、旧记录待重转。
- `test_ube_uniboob_path.py`：通过。
- `test_ube_path.py`：通过。
- `test_find_mo2_ini.py`：通过。

### 3.2 Cinder Phantom（`Milltina_body`，真实 `UBE_YOIL` / `Big` 预设）

- 运行时滑块在生成 OSP 中：`Necoco UniBoob` 默认 100，`Necoco UniBoob Smooth` 默认 60；只写入服装的局部 OSD。
- 基础正面内凹量：
  - UniBoob 0%、Smooth 0%：**0.973**（普通贴身）
  - UniBoob 100%、Smooth 0%：**0.176**（5.2 完整束胸）
  - 默认 UniBoob 100%、Smooth 60%：**-0.302**
  - UniBoob 100%、Smooth 100%：**-0.513**
- 真实预设：`UBE_YOIL` **0.721**，`Big` **0.048**。
- 中心 228 个服装顶点平均前移 +1.109，非胸口最大位移 0.002。
- `BaseShape` 32,512 顶点逐一比较 **max diff 0.000000**；BaseShape 的 OSP 外部 OSD 引用与普通模式一致。

### 3.3 真实 Noel `upper`

- 用真实 `UBE Burger_Necoco` 预设模拟：
  - 生成项目默认（UniBoob 100 / Smooth 60）：`upperclothHiPoly` z≈95 正面内凹量 **0.91**；
  - UniBoob 0% / Smooth 0%：**2.138**；
  - UniBoob 100% / Smooth 0%：**1.510**（5.2 原始）；
  - UniBoob 100% / Smooth 100%：**0.510**。
- 用真实 `cloth_d.dds` 贴图、NIF UV/法线渲染：0.5.4 的白色布料中线交叉接缝在 0.6.0 候选中不再出现；默认 100/60 时白色束胸布片跨胸连续；降低 UniBoob 或调整平滑度时几何随之变化；被衣服覆盖区没有身体穿出。
- BaseShape 仍为 32,512 顶点；普通模式隐藏 1512 个、UniBoob 模式隐藏 8480 个 BaseShape 顶点（额外隐藏仅限衣服覆盖区）。

### 3.4 与 0.5.5 的差异

- 0.5.5 的中线 Y 桥接是固定在身体滑条里的；0.6.0 将其替换为运行时 `Necoco UniBoob Smooth`，并把服装基础形状拆成 `Necoco UniBoob` 0–100 可调。因此 0.6.0 的滑条可以关闭额外平滑（Smooth 0 时服装滑条响应为纯 5.2）。

## 4. 未做与限制

- 本轮没有自动操作 BodySlide 执行真实 0.6.0 程序构建，也没有游戏内截图；验证为真实预设 XML、BodySlide 公式模拟、BodySlide 源码默认值核实、真实贴图和自动化测试。需要用户用 0.6.0 重转后重新 Batch Build 并收集。
- `Necoco UniBoob` 调整的是服装基础形状；BodySlide 无法表达滑块之间的乘法交叉项，因此身体滑条（如 Breast）在胸部的形变仍使用 5.2 束胸映射。UniBoob 设为较低值时，基础几何会回到普通贴身，但大胸预设下仍会按 5.2 束胸滑条响应变形。
- 额外隐藏区域按默认（UniBoob 100%）束胸衣覆盖区固定；把 UniBoob 调低时不会恢复这些不可见身体顶点，因此没有为所有滑块组合重新计算遮挡。本轮用真实 Burger 预设检查了 UniBoob 0%/100% 和 Smooth 0/60/100 的渲染，未见明显破洞。
- 没有自动改写用户真实输出中的 9 个 Noel 项目；它们仍是低于 v=6 的旧记录，需要重新转换。
