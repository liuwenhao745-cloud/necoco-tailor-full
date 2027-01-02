# Necoco Tailor Full 0.6.3 测试报告

日期：2027-01-02  
版本：**0.6.3**（`nt.VERSION = "0.6.3"`，`nt.UNIBOOB_VERSION = 8`，`make_projects.METHOD = 6`）

## 1. 修复目标

修复 CBBE/3BA → UBE Necoco 普通转换后，Dark Mage（`Caenarvon\Thraja\Thraja_heels`）与 Fairy Queen（`Coco_Cloths\Fairy_Queen\shoes1`、`shoes2`）等高跟鞋的脚型与鞋体不匹配问题。游戏内表现为脚没有穿进鞋里，鞋面/鞋跟像只剩零散部件。

0.6.2 及更早版本中，源模组的鞋子 NIF 并没有缺面；问题发生在转换阶段：输出的 UBE `Feet` 没有摆成鞋子需要的高跟姿态。

## 2. 根因

旧逻辑只尝试两种 UBE 脚型：

1. 平脚（`HiHeelz_CBBE` 0%）；
2. 拉满 100% 的 `HiHeelz_CBBE`。

并且要求 100% 高跟的平均脚型偏差同时小于平脚偏差的一半且小于 1.5。部分 3BA 鞋子是为**半高跟**制作的：

| 项目 | 源 3BA 脚最低 Z | UBE 平脚最低 Z | UBE 100% 高跟最低 Z | 正确高度最低 Z |
|---|---:|---:|---:|---:|
| Dark Mage `Thraja_heels` | -4.889 | +0.042 | -8.345 | -4.915（60%） |
| Fairy Queen `shoes1/2` | -7.838 | +0.042 | -8.345 | -8.345（100%） |

高跟检测与源 3BA 脚的平均最近点偏差：

| 项目 | 平脚 | 100% 高跟 | 拟合最优高度 |
|---|---:|---:|---:|
| Dark Mage `Thraja_heels` | 3.752 | 2.371（旧条件拒绝） | **0.148 @ 60%** |
| Fairy Queen `shoes1/2` | 6.177 | 0.353 | **0.353 @ 100%** |

旧版会拒绝 `Thraja_heels` 的高跟姿态，使 UBE 脚保持平脚（最低点 +0.042）；鞋子仍按高跟脚制作，因此进游戏后脚和鞋错位。Fairy Queen 的旧输出同样是此前生成的、未烘焙高跟的工程；当前干净源转换能识别 100% 高跟。

## 3. 0.6.3 实现

- `ubecore/make_projects.py`
  - 新增 `fit_heel_pose(verts, delta, probe)`：先保留原来的 100% 高跟判断；如果不满足，则按 **5% 步长搜索 20%–95%** 的半高跟高度，使用同样的 `<1.5` 和 `<平脚偏差一半` 条件。
  - 接受拟合高度后，把 `HiHeelz_CBBE` 的对应位移烘焙进 UBE `Feet` 形状；工程中不再生成 `HiHeelz_CBBE` 滑块，避免把已经匹配的脚改回平脚。
  - 转换方法版本 `METHOD` 由 5 升到 6。日志会记录实际高度，例如 `HEELS (feet fit 0.148, heel 60%)`。
- `nt_core.py`：`VERSION = "0.6.3"`。
- `tests/test_heel_fit.py`：新增隔离环境回归测试，不读写用户真实输出模组。
- `README.md` / `README_EN.md` / `CREDITS.md` / `SOURCE_BUILD.md`：同步 0.6.3 说明。

## 4. 自动化测试

运行环境：当前安装版自带 Python 3.12.10、NumPy、SciPy；所有转换测试使用隔离临时工程/输出。

| 测试 | 结果 |
|---|---|
| `test_heel_fit.py`（新增） | 通过：平脚反例被拒绝；Thraja 60%；Fairy Queen shoes1/shoes2 100%；输出不再含 `HiHeelz_CBBE` 滑块 |
| `test_body_hide.py` | 通过：Fairy Queen `clothtop1` 的 `BaseShape` 32,512 顶点，隐藏 0 |
| `test_uniboob_path.py` | 通过：身体/胸部/滑块/真实 MO2 worker 检查全部通过 |
| `test_ube_uniboob_path.py` | 通过 |
| `test_ube_path.py` | 通过 |
| `test_find_mo2_ini.py` | 通过 |
| `test_convert_parallel.py` | 通过：normal 与 uniboob 各 1/2 进程输出逐字节一致（各 11 个文件） |

`test_heel_fit.py` 详细结果：

- `Caenarvon\Thraja\Thraja_heels`：`heel=60%`，初始脚型偏差 `0.148`，生成后 `Feet` 偏差 `0.148`，`Feet` 最低 Z `-4.915`。
- `Coco_Cloths\Fairy_Queen\shoes1`：`heel=100%`，初始偏差 `0.353`，生成后偏差 `0.353`，`Feet` 最低 Z `-8.345`。
- `Coco_Cloths\Fairy_Queen\shoes2`：`heel=100%`，初始偏差 `0.353`，生成后偏差 `0.353`，`Feet` 最低 Z `-8.345`。
- 三个生成工程均不包含 `<Slider name="HiHeelz_CBBE"`；生成 NIF 均包含 `Feet`、`Feet_old3BA` 和对应鞋形状。

## 5. 真实文件与隔离输出核对

- 旧 Dark Mage 转换工程：`HiHeelz_CBBE` 滑块存在；`Feet` 最低 Z `+0.042`（平脚），与鞋的 `-5.334` 不匹配；旧代码隐藏了 5629/8837 个 `Feet` 顶点。
- 0.6.3 隔离转换 `Thraja_heels`：日志 `HEELS (feet fit 0.097, heel 60%)`，`Feet` 最低 Z `-4.915`，隐藏 0 个 `Feet` 顶点，不再写出 `HiHeelz_CBBE` 滑块。源 3BA 脚最低 Z 为 `-4.889`。
- 0.6.3 隔离转换 Fairy Queen `shoes1/2`：日志 `HEELS (feet fit 0.307, heel 100%)`，`Feet` 最低 Z `-8.345`，不再写出 `HiHeelz_CBBE` 滑块。
- 在隔离生成的 `Thraja_heels.nif` / `shoes1.nif` 上做了离线俯视和侧视渲染：`Thraja_heels` 的脚位于高跟鞋内，鞋带和鞋跟包围正确；Fairy Queen 为高跟脚型。该渲染仅用于核对几何关系，不等同于游戏内截图。
- 旧 UBE Tailor 的 Fairy Queen 参考输出（2026-12-05）中 `Feet` 与 `UBE SE 2.0 Release Feet + FeetHiHeelz_CBBE` 顶点一致（100% 高跟），佐证了该鞋应使用高跟脚型。

## 6. 范围与限制

- 保留旧阈值（平均偏差 `<1.5` 且小于平脚的 50%）。在 37 个可从干净 CBBE/3BA 源取得 `Feet` 形状的鞋类项目扫描中，连续高度拟合能识别旧逻辑漏掉的半高跟项目；完全平脚的 `Cinder Phantom - Shoes` 仍不会被误判。
- 仍有极少数极端靴类在最佳高度下的平均偏差超过 1.5，本版不会自动采用高跟脚型；如实际游戏中发现，可提供样本继续调整。
- 本轮没有改动用户真实输出模组，也没有重新运行真实 BodySlide 构建。必须用 0.6.3 重转相关服装，在 BodySlide 重建并收集后，再进游戏确认。
- 0.6.2 及更早生成的旧工程不会自动改变；新版默认强制重转，重转后旧的高跟工程会采用新的脚型拟合。

## 7. 使用提醒

1. 关闭当前运行中的旧工具实例，重新启动 0.6.3。
2. 至少重转 Dark Mage 与 Fairy Queen，或其他鞋类项目；默认转换即会覆盖并重转已转换项。
3. 在 BodySlide 重建这些服装，然后回到工具点击“收集构建结果”。
4. 先只穿一双鞋进游戏检查脚是否在鞋内；确认后再批量处理。
