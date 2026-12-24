# Necoco Tailor Full 0.1.0 测试记录

测试日期：2026-12-24（Asia/Shanghai）  
环境：`D:\SkyrimSE\iniRePather-Skyrim`，profile `JueLunV6.1 -VC`，1968 个启用模组，MO2 未运行。  
所有转换都写入独立测试目录（`work\nt-full-output2`, `work\nt-full-test`, `work\nt-full-bs-out`），未修改真实 modlist 或真实输出模组。

## 1. 适配后的引擎环境

`doctor`：

```
MO2: ... | profile: JueLunV6.1 -VC
UBE Tailor core READY: True
body refs: body UBE SE 2.0 - Necoco Body; feet ...Necoco Feet; hands ...Necoco Hand
Ref: body BaseShape 32512 verts 269 sliders
Ref: feet Feet 8837 verts 69 sliders
Ref: hands Hands 15500 verts 43 sliders
field cache: (32530, 3) | ok
```

参考场构建日志：

```
reference+slider -> UBE base surface: mean 0.0127  p99 0.3673  max 1.345
3BA Ref -> reference surface: mean 0.3196  p99 11.2752
3BA Ref points usable: 31115 of 31923
```

有效 body ref 的 269 滑块包含 4 个 `Necoco Match … Auto`，不包含旧 `Necoco Match`。

## 2. 扫描

`tailor_core.scan()`（适配后）：

- 总项 4224：`pending` 2921，`native` 1303；
- pending 中 676 项 `cbbe == 'mod'`（已有 CBBE/3BA BodySlide 项目）。

## 3. CBBE/3BA → Necoco：Phoenix_Dress

`--out-dir work\nt-full-output2 convert ...` 直接转换：

```
Caenarvon\Phoenix\Phoenix_Dress
== Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress:
   shapes 15 (old body ['3BA', '3BA_Anus', '3BA_Vagina']),
   UBE parts ['body'],
   hidden {'BaseShape': (1337, 32512)},
   slider data 1198, body fit 0.015, pushed out 4159
made: Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress
time 10.5 s（CLI 单独运行 10.4 s）
```

输出文件：

- `CalienteTools\BodySlide\SliderSets\Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress.osp`（224,573 bytes）
- `CalienteTools\BodySlide\ShapeData\Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress\Phoenix_Dress.nif`（7,254,115）
- `...\Phoenix_Dress.osd`（15,132,748）
- `SliderGroups\Necoco Full Conversions.xml`

OSP 检查：

- SliderSet 名：`Necoco Auto - Caenarvon - Phoenix - Phoenix_Dress`
- 滑块 **283**；Auto：`Necoco Match V1/V2/Burger/Lys Auto`；`Necoco_Hand`、`TIANTIANQUAN` 及社区滑块；旧 `Necoco Match` 已不再添加
- `OutputPath=meshes\Caenarvon\Phoenix`, `OutputFile=Phoenix_Dress`（原服装路径，无 `!UBE`、无插件）
- `BaseShape` DataFolder = `UBE SE 2.0 - Necoco Body`；旧 `3BA`, `3BA_Vagina`, `3BA_Anus` 保留并有 `UBEAuto_HideBody` zap
- 输出 / 列表：`necoco_tailor_manifest.json` 记录 base、set、output_path、output_file、slots 等。

## 4. 独立 BodySlide 6.2 构建

将转换项目、目标 Necoco ShapeData（NIF/OSD）与依赖复制到独立测试用 BodySlide 6.2 可执行目录，运行：

```
BodySlide.exe --groupbuild=Necoco Full Conversions --preset=-Zeroed Sliders- --targetdir=work\nt-full-bs-out --trimorphs --quiet
```

结果（exit 0，2.6 s）：

```
meshes\Caenarvon\Phoenix\Phoenix_Dress.tri     21,961,988
meshes\Caenarvon\Phoenix\Phoenix_Dress_0.nif    5,273,692
meshes\Caenarvon\Phoenix\Phoenix_Dress_1.nif    5,273,692
```

`Phoenix_Dress.tri` 内关键字验证：

| 名称 | 出现次数 |
|---|---:|
| `Necoco Match V1 Auto` | 13 |
| `Necoco Match Burger Auto` | 13 |
| `Necoco_Boob_Base` | 18 |
| `Necoco_Body_w\|o_Boob` | 13 |
| `TIANTIANQUAN` | 2 |
| `Necoco_Body_Addon_Leg` | 2 |
| `Draenei_Leg` | 1 |
| `Necoco_Hand` | 1 |

确认：旧 3BA 身体被 Necoco 身体替换/zap、几何 conform、权重复制、全量 Necoco 滑块迁移、BodySlide 构建与 TRI 输出全部成功。

## 5. 未实测

- 没有 CBBE/3BA BodySlide 项目的服装（UBE Tailor stage 1：vanilla→CBBE）本轮未实测。
- 真实 MO2 VFS 下的“自动构建”按钮：需要在 MO2 中启动工具后测试；本轮用独立 BodySlide 命令行完成等价构建验证。
- 游戏内视觉效果与 OBody 预设测试尚未进行（需要用户启动游戏）。
