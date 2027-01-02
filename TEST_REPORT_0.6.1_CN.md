# Necoco Tailor Full 0.6.1 测试报告

日期：2027-01-01  
版本：**0.6.1**

## 1. 用户反馈

> 滑块不错，衣服也很好，但是身体的胸部消失了。

用户随后明确取舍：

> 不要在意原身体穿出问题，保证无论如何身体不会缺失，然后再加一个调整胸部衣物缩放的滑块来手动调节衣物覆盖问题。

## 2. 根因

- 0.6.0 为防止原身体在 `UBE_YOIL` 等大胸预设下从束胸衣中穿出，额外将衣服覆盖区的 `BaseShape` 胸部顶点加入 `UBEAuto_HideBody` 静态 zap。
- 在用户实际转换的 Candy Galaxy 裙装项目中，`BaseShape` 被隐藏 **9481** 个顶点（普通转换基线约 1372 个），导致身体胸部在项目预览/调低滑块时消失。
- 这个隐藏是静态的，无法随 `Necoco UniBoob` 滑块恢复；0.6.1 曾尝试随滑块收回身体（BaseShape OSD），但仍有遮挡痕迹，不符合“无论如何身体不会缺失”。

## 3. 0.6.1 修复

- **彻底移除 UniBoob 对身体的额外处理**：
  - 不额外隐藏、收回或移动 `BaseShape` 胸部顶点。
  - 不向 `BaseShape` 写入任何新滑块 OSD。
  - `BaseShape` 几何、原有身体滑条 OSD、裸体保持不变；只保留普通转换原有的静态 zap 基线。
- **保留 5.2 束胸服装与两个原滑块**：
  - `Necoco UniBoob`：0–100，默认 100；0 = 普通贴身基础，100 = 5.2 完整束胸。
  - `Necoco UniBoob Smooth`：0–100，默认 60；仅服装向前（Y）中线平滑，不做内收。
- **新增 `Necoco UniBoob Scale`**：
  - 0–100，默认 **0**；只作用于服装前胸，围绕胸部中心 `(0, 0, 92)` 做线性缩放。
  - 0 = 保持当前 5.2 胸部衣物大小；100 = 增加 1.5 倍缩放量（约为胸部衣物尺寸的 2.5 倍），用于手动放大衣服、改善身体穿出/覆盖。BodySlide 中可输入大于 100 的值继续放大。
  - 只写入服装局部 OSD，不作用于 `BaseShape`。
- 版本升为 0.6.1，`nt.UNIBOOB_VERSION = 7`；旧 UniBoob 记录自动待重转。
- 接受原身体从束胸衣中穿出，不再自动处理；由用户通过 `Necoco UniBoob Scale` 手动调节。

## 4. 验证结果

### 4.1 自动化测试

- `test_uniboob_path.py`：通过。
  - Cinder 测试中 `BaseShape` 的 32,512 个顶点与普通模式逐一比较 **max diff 0.000000**；应用默认滑块后身体位移 **0.000000**。
  - BaseShape 静态隐藏顶点数：普通 **26926** / UniBoob **26926**（无额外隐藏）。
  - 项目含三个只作用于服装的滑块：`Necoco UniBoob` 默认 100、`Necoco UniBoob Smooth` 默认 60、`Necoco UniBoob Scale` 默认 0；无自定义滑块以 `BaseShape` 为目标。
  - 服装基础内凹量（Smooth 0）：UniBoob 0% **0.973**、100% **0.176**；默认 Smooth 60% **-0.302**；Smooth 100% **-0.513**。
  - `Necoco UniBoob Scale` 0→100：服装胸部最前 Y **8.825 → 21.163**，确认缩放有效。
  - 真实 `UBE_YOIL` 预设：服装内凹量 **0.721**；`Big`：**0.048**（与 0.6.0 5.2 束胸衣型一致）。
- `test_ube_uniboob_path.py`：通过。
- `test_ube_path.py`：通过。
- `test_find_mo2_ini.py`：通过。

### 4.2 Candy Galaxy 真实项目

- 0.6.0 的 Candy Galaxy 项目：BaseShape 隐藏 9481 个顶点。
- 0.6.1 隔离重新生成同一件衣服：
  - BaseShape 静态隐藏 **1372** 个（普通转换基线），无额外胸部隐藏/收回；身体完整。
  - OSP 中有 `Necoco UniBoob`、`Necoco UniBoob Smooth`、`Necoco UniBoob Scale` 三个滑块，均不作用于 BaseShape。
- 用 `UBE_YOIL` 预设和真实贴图渲染：
  - `Scale 0`（默认）：身体胸部完整保留，原身体会穿出束胸衣（按用户最新要求接受）。
  - `Scale 100`：胸部衣物明显放大，覆盖身体胸部；身体仍完整存在。
- 另用真实 Noel `upper` 场景确认束胸服装、UniBoob/平滑度滑块与 0.6.0 的衣型一致。

## 5. 限制与说明

- 本轮没有自动操作 BodySlide 执行真实 0.6.1 程序构建，也没有游戏内截图；验证使用真实预设 XML、BodySlide 公式模拟、真实项目文件、真实贴图和自动化测试。
- 原身体穿出束胸衣不再自动处理；靠 `Necoco UniBoob Scale` 手动放大胸部衣物改善覆盖，可能仍需要针对不同身材/预设微调。
- 三个滑块只加在 CBBE/3BA UniBoob 项目中；`UBE 2.0 → Necoco（UniBoob）` 输入模式保持原有行为。
- 用户真实输出中的旧 Noel 项目仍需用 0.6.1 重新转换并重建（旧记录低于 v7）。
