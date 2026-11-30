# Bambu Smart Tuner 更新日志

> 版本号：**1.3**（当前）。下面按版本倒序排，旧内容保留是为了能查到每个问题是怎么被发现的。

## v1.3（2026-11-29，当前版本）

这一版只做四件事，全部来自试用反馈。

**1. 支撑：不再「我给你加上了」**

- 反馈原话：「我模型可以不用支撑打印，但是他还是给我加上了支撑，后面我手动关闭的支撑」。
- 根因：`core/support_plan.py` 判据只有一条 —— 悬垂面积占比 ≥ 6% 就开，而且**开的时候完全不看你在工程里关没关**。一个 5 cm 的小件，悬垂面积 300 mm² 就够触发 6%，其实完全能自己站着。
- 改法（三处）：
  1. 判据换成「绝对量优先」：上部悬垂面积 > **300 mm²**、最长桥接 > **30 mm**，两项任一成立才判需要支撑，占比只在超大件上兜底（`rules/BambuRules.json` 的 `support_policy` 里可改）；
  2. 你在 Studio 里把支撑关掉了 → 这一档**一律不打开**，只在日志里提示「几何上有悬垂，塌了再把下拉选回自动」；
  3. 支撑关着时不再写密度/间隙/形态那一堆键 —— 以前保存后「写入核对」里会多出一排无效项。
- 下拉也换了人话：`自动（悬垂少就不加）` / `一定要加` / `一定不加`，底下多一行说明当前这一档到底看什么。

**2. 耗材：保存后不再被换回「通用耗材」**

- 反馈原话：「我选择的是我的耗材参数，然后保存打开后，它自己选择的是通用耗材参数，它的耗材流量比和我的耗材流量不一样」。
- 根因两个叠在一起：
  1. `core/machine_sync.py` 换机型时会用系统预设名替换 `filament_settings_id`，你自建的「多彩屋petg」在系统预设里找不到，就换成了别的牌子；
  2. `different_settings_to_system` 第 1 槽里没有 `filament_flow_ratio` —— 这个键不声明，Studio 打开时按预设回填，你手调的流量比就没了。
- 改法：①自建耗材（Bambu Studio 的 user 目录里能查到同名文件的那些）**保持原名不动**，并额外检查它的父预设认不认当前机型，不认就提前警告；②新增 `FILAMENT_PIN_KEYS`，把 `filament_type / filament_flow_ratio / filament_max_volumetric_speed / filament_density / filament_cost / nozzle_temperature_range_low|high` 一并钉进耗材槽声明。

**3. 界面：从「工程师控制台」改成「三步走」**

- 顶部一条：左边说这是什么，右边三个胶囊 `① 打开 3mf` `② 核对机器与耗材` `③ 保存新 3mf`。
- 卡片标题改成人话：`① 打开工程文件` / `② 机器与耗材 · 已自动识别，可以改` / `③ 想怎么优化` / `优化完会是什么样（人话版）`。
- 视觉：底色 `#f4f6fb`、卡片圆角 14px、卡片标题降为小号标签、输入框统一加高、只有「开始优化」是实心蓝按钮、其余是浅蓝次级按钮；表头加深、滚动条变细、页签选中项变蓝加粗。
- 结论卡高度改成**按文字实际需要自动撑开**（以前固定 196px，字号一放大就会截掉最后一行）。

**4. 速度优先：做成一档模式**

- 反馈原话：「有些东西不需要那么精密，只需要速度」。
- 先做过一个独立的「取向」下拉（速度/平衡/精细），后来按用户要求撤掉——两处都能调速度，用户会混。现在它只是 `③ 想怎么优化` 里的一档单选：**强度优先 / 表面质量优先 / 均衡 / 速度优先 / 快速草稿 / 精细 / 超精细**。
- 动作（`rules/BambuRules.json` 的 `modes.speed.ops`，14 项）：层高 ×1.2、墙数 2、填充 ×0.6（最低 8%）、改 grid、顶壳 ×0.75 / 底壳 ×0.8（最低 3）、外壁 +25%、内壁 +35%、填充 +35%、内部实心 +30%、顶面 +20%、空驶 +15%、外壁/内壁加速度 +20%。
- 与「快速草稿」的区别：草稿只放大层高、填充不动；速度优先是「少层数 + 少料 + 全面提速」。
- 代码侧（`core/modes.py`）：`MODE_FAMILY["speed"]="draft"`、`MODE_GROUP_MEMBERS["draft"]=("draft","speed")`、`MODE_UI_ORDER` 插在 balanced 之后、`MODE_HINT` 与 `MODE_BASE_FALLBACK["speed"]="balanced"` 补齐。同族的意义：形状层里「加厚墙层 / 提高填充密度」的建议会被 `DRAFT_DROP_KEYS` 丢掉，不会一加上去就白提速。
- `time_budget_pct: 0`：速度优先档不允许比原工程更慢，时长回调只会减压不会减速度。
- 提速仍要过 8a~8d 硬约束，顶不破机型上限与耗材体积流量；不动任何温度。
- 实测（P2S/PLA/0.4）：均衡 层高 0.2、密度 15%、gyroid、外壁 170 → 速度优先 0.24 / 9% / grid / 208.3 → 快速草稿 0.24 / 15% / 200。
- 命令行：`python -m core.cli optimize x.3mf -m speed`（原 `--pref` 参数已删）。

**5. 打印板用 Studio 的中文名；耗材身份对齐；「保存 / 丢弃」讲清楚**

- 反馈原话：「这里打印板没有增稳低温打印板的选项」「选了我设置的耗材，导出后用切片软件打开，流量比例是默认的」。
- 板名（`core/thermal.py::PLATE_LABELS`）改成 Studio 菜单用词：增稳低温打印板 / 纹理PEI打印板 / 光面PEI（高温）打印板 / 工程材料打印板 / 低温打印板；`PLATE_ALIASES` 收 Studio 中文名、`Cool Plate SuperTack` 等写法，`normalize_plate()` 先判 supertack（否则 `Cool Plate SuperTack` 会被认成普通低温板，板温键就写错了）。
- 顺手修的真 bug：下拉只列 3 块板。`core/studio_env.py::_mo_plate_names()` 从翻译表里扫不到 `Supertack Plate`，`_norm_plate()` 又把 `Smooth PEI Plate / High Temp Plate` 与 `High Temp Plate` 归一成两个不同串，`supports_plate()` 于是把它们判成「本机不认识」被过滤掉。现在 `_canon_plate()/_plate_keys()` 按 `/` 拆开再用 `thermal.normalize_plate()` 比对，翻译表也补了 `SuperTack` 探测；实测 5 块板全部回来。`_ZH_PLATES["增稳低温打印板"]` 原来错映射到 `Cool Plate`，已改 `Supertack Plate`。
- 耗材身份对齐（`core/preset_diff.py::align_filament_identity`）：工程里只有通用值（`filament_flow_ratio == 1.0`、`filament_max_volumetric_speed == 0`、缺成本/喷嘴温度区间）而用户预设里有真值时，按预设补上并写回；用户自己调过的值不碰。实测 `flow 1.0 → 0.95`、`max_vol 0 → 18`、`filament_cost/nozzle_temperature_range_low|high` 缺失补齐，槽数与 `filament_settings_id` 一致。
- 新增 `core/preset_names.py::user_preset_values()`（把用户目录预设塞进 `bambu_profiles` 索引再沿 `inherits` 合并，实测「多彩屋petg」→ 114 个键）与 `compat_problem()`（复刻 Studio 的兼容过滤：用户预设看父预设的 `compatible_printers`）。
- 界面（`ui/main_window.py`）：①耗材列表里「Studio 在你当前机型上不会列出」的预设标记 ⚠ + tooltip 写原因，日志末尾汇总「不是预设丢了」；②新增 `_filament_dialog_hint()`，保存后直接说 Studio 弹「保存 / 丢弃」该点哪个（保存=用工程值覆盖预设、丢弃=改动不生效、想都保留就选「新建一份耗材」）。
- 关键验证：真件 3mf 经 `--export-settings` 回读，`filament_flow_ratio=['0.95','0.95','0.95']`、`filament_settings_id=['多彩屋petg']` 都在 —— **工程里的流量比 Studio 是认的**，用户看到「默认值」来自打开时的预设合并语义，不是我们没写进去。

**6. 保存后自检：这份工程的耗材页，Studio 打开会显示什么**

- 反馈原话：「我打开修改后的文件，没有显示我保存或者丢弃」「我用的就是 1.3 修改的」——说明不是 1.2 的老问题，而是**预设文件没找到**：Studio 认为没有差异可合并，于是既不弹窗，又按通用耗材显示默认流量比。
- 新增 `core/filament_check.py::diagnose(settings)`：只读判断三种情形并给人话结论 —— ①本机找不到这支预设（→ 会按通用料显示、不弹窗）②工程值与预设值不一致（→ 会弹「保存/丢弃」，并逐项列出差异）③一致（→ 正常显示）。
- 对比键：`filament_flow_ratio` / `filament_max_volumetric_speed` / `filament_type` / `nozzle_temperature` / `*_plate_temp` / `filament_cost`；数值按浮点比，其余按字符串忽略大小写。
- `core/preset_names.py` 新增 `preset_values(name, kind)`（系统预设也能解析）。`core/preset_diff.py::align_filament_identity` 增加一条判据：工程里的值若等于**基础预设**（`default_filament_profile`）的值，也算过期 → 用自己的预设值覆盖。这一条正是「工程里留着 Generic 的 0.98、预设是 0.93」的解法。
- UI：保存后日志直接打印自检结论（`ui/main_window.py::_filament_selfcheck`）。

**7. 修「选 P3C 却显示成 @BBL A1」**

- 根因：`print_settings_id` 是上一台机器留下的，机型没变 → `machine_sync.plan` 直接「机器页保持原样」，旧预设名原样写进输出；Studio 工艺页据此显示别家预设。
- `core/preset_names.py` 新增 `maker_code` / `preset_machine_code` / `rename_for_machine` / `machine_known`；`core/machine_sync.py` 新增 `_align_process_preset()`（同机型分支也会校验并纠正），换机型分支在 `remap` 失败时退化为「改后缀」并给 warning；本机没有该机器预设时额外警告「Studio 会退回列表第一台」。
- 测试：`tests/test_v12_features.py::TestForeignProcessPreset`（3 条）。

**8. 预设清单也扫用户目录**

- `core/preset_names.py`：`index()` 现在把 `%APPDATA%/BambuStudio/user/*/process|filament` 里的**用户预设**并进索引（同名以用户的为准，`compat` 为空时沿 `inherits` 继承父预设），`_stamp()` 也看用户目录 mtime（用户新装机型后缓存立刻失效）。
- 效果：用户自己加的机型/自己另存的工艺预设也能被匹配到，不再一律判成「本机没有」；`remap` 也能认出「多彩屋petg @BBL P2S」这种带机器后缀的写法对应的自建料。
- 测试：`tests/test_slice_compat.py` 的 strict 用例换成真正不存在的料名，另加 `test_user_preset_is_still_found_by_base_name`。

**测试**：主套件 `396 passed, 2 skipped, 224 subtests`，界面级 `35 passed`（合计 420；v1.2 是 387 + 24）。v1.3 新增 `tests/test_speed_mode.py`（9 条）+ `TestSpeedMode`（3 条），以及支撑三条：`test_user_disabled_support_is_never_turned_on`、`test_user_disabled_wins_even_when_geometry_wants_support`、`test_small_overhang_area_needs_no_support`。

## v1.2（2026-11-26，当前版本）

**这一版新增三项「由你决定」的开关（都在识别面板第 3 行）：**

5. **耗材页怎么写**（`filament_write`）：三档 ——
   - *不改耗材页*：热床温度、风速、喷头温度、压力提前、流量比这些耗材页的键**一个都不写**，只调工艺；
   - *写进当前耗材*（默认）：在你自己那份耗材上改；
   - *新建一份耗材*：参数照写，并把 `filament_settings_id` 换成「原名 + 优化」——
     Studio 打开显示成一份改过但未保存的耗材，在耗材列表点「保存」就多出一份新的，**原预设不动**。
6. **熨烫**（`core/ironing.py`）：先选熨不熨、熨哪儿（跟随工程 / 只熨最顶面 / 熨所有朝上的面 /
   熨所有实心层顶面 / 不熨烫），再决定参数要不要自动优化。自动档按耗材 × 层高 × 喷嘴 × 优化模式算
   流量、间距、速度、图案；关掉自动就只改类型，四个参数保留你原来的值。
   规则库新增 `ironing` 节点（PLA 10%/0.15 mm/30 mm/s、PETG 12%/0.20/25、TPU 8%/0.22/20 等）。
7. **「其他」页的特殊模式**（`core/special.py` + `ui/special_dialog.py`）：逐件打印、螺旋花瓶、
   螺旋平滑、圆弧拟合、磨砂皮肤、避墙时也避支撑、顶面只打一圈墙、墙打印顺序 ——
   **默认全部「跟随工程」，只写你亲手勾的那几项**，软件不会替你开任何一项。
   CLI：`--ironing top --filament-mode new --special spiral_mode=1`。
8. **结论卡新增三行**：熨烫一句（类型 + 流量/间距/速度）、特殊模式一项一行、耗材页处理方式一句；
   行数超过 10 行时先牺牲「模型判定」，保证「要你看一眼」那句不被裁掉。

**修掉一个会让「新建一份耗材」直接保存失败的 bug（v1.2 补丁）**

- 现象：耗材页选「新建一份耗材」后点保存 → 弹「保存失败」，日志里是
  `TypeError: the JSON object must be str, bytes or bytearray, not list`。
- 根因：`filament_settings_id` 在工程文件里是**数组型键**（存成 `["Bambu PLA Basic @BBL P2S"]`
  这样的 JSON 文本），我们却把 Python list 直接塞进了 settings；写盘时
  `_typed_list()` 拿 list 去 `json.loads()` 就炸了。
- 修法：`filament_write.plan()` 改成 `json.dumps([name] * slots)` 按原形态写回；
  `threemf._typed_list()` 增加兜底（收到 list 直接返回，不再 json.loads）。
- 回归测试：`tests/test_choices.py::TestFilamentNewModeRoundTrip`（保存 → 重开 → 断言仍是数组）；
  另外跑了 3×5×2 = 30 种「耗材页 × 熨烫 × 自动」组合的保存矩阵，全部 0 失败。

**修掉三个「文件能存、但一到切片就报错」的 bug（v1.2 补丁）**

这三个都是拿真件丢进 Bambu Studio CLI 才暴露的：`save_as()` 成功、Studio 打开也不报错，
但一按切片就 `process not compatible with printer` / `Param values in 3mf/config error`，
一个 gcode 都不吐。

1. **换了机型就切不了片**：工程里有一句 `print_compatible_printers`（3mf 把工艺预设的
   「兼容机型」抄了一份进去）。只改 `printer_model` 不改它，Studio 仍按旧机型判不兼容。
   修法：换机型时把它写成**当前这一台**（`["Bambu Lab A1 0.4 nozzle"]`）——写整个兼容列表
   反而失败（实测）。
2. **只换喷嘴也切不了片**：同机型只改喷嘴时同样要改 `print_compatible_printers`；
   且 `0.20mm Standard` 这个工艺预设在新喷嘴上往往不存在，会挑一个「同机器 + 层高最接近」的
   （0.6 → `0.30mm Standard @BBL P2S 0.6 nozzle`）。新增 `core/preset_names.py` 扫本机预设清单
   做这件事（0.2 秒，结果缓存）。
3. **螺旋（花瓶）模式切不了片**：它在 Studio 里不是一个孤立开关，而是「单壁 + 无填充 +
   无顶面 + 无支撑」的一整套。只打开 `spiral_mode`，切片器直接报参数错误。
   修法：选螺旋就自动配套「墙层数 1 + 关支撑」（填充/顶面层由切片器按模式强制）。
   顺带一个安全修正：换耗材预设时**绝不跨材质**（找不到同名就把原名留着，不会把你的 PLA
   换成 ABS）。

**11 组功能切片矩阵（真件 = 鱼缸温度计支架，本机 Studio 02.03.00.70）**

| 组 | 写入 | 切片 | 一致 | 被改写 |
|---|---|---|---|---|
| 默认 | 44 | ✅ | 44 | 0 |
| 支撑·好拆 | 46 | ✅ | 46 | 0 |
| 支撑·极好拆 | 46 | ✅ | 46 | 0 |
| 喷嘴 0.6 | 55 | ✅ | 55 | 0 |
| 低温板 | 45 | ✅ | 45 | 0 |
| 工程板 | 45 | ✅ | 45 | 0 |
| 熨烫 top | 51 | ✅ | 51 | 0 |
| 特殊模式（螺旋 + 逐件） | 45 | ✅ | 45 | 0 |
| 冷天 + 新建耗材 | 46 | ✅ | 46 | 0 |
| 换机型 A1 | 44 | ✅ | 44 | 0 |
| 精细模式 | 59 | ✅ | 57 | 0 |

11/11 全部切出 gcode，**写入的键没有一项被切片器改写**。精细模式那 2 项
（`counterbore_hole_bridging`、`enable_order_independent_overlap_carving`）是切片器的内部开关，
本来就不写进 gcode 配置，现在界面上会标成「切片器内部开关（不进 gcode，正常）」而不是报错。

**切片器实测核对：参数不只是「写进文件」，而是真的进了 gcode。**

| 项 | 原工程 | 优化后（本机 Bambu Studio 02.03.00.70 实测） |
|---|---|---|
| 层高 / 墙数 | 0.2 / 2 | 0.23 / 3 |
| 外壁 / 内壁 / 首层速度 | 200 / 300 / 50 | 137 / 174 / 40 |
| 热床温度（gcode 里 M140 实际值） | 60 | 78 |
| 首层板温 | 60 | 83 |
| 风扇上下限（实际 PWM 峰值） | 40 / 80%（201） | 20 / 50%（127） |
| 支撑 | 关 | 开（183 条支撑路径） |
| 预计时间 | 1h 3m 43s | 1h 4m 7s（+0.6%） |

新增能力：

1. **「用本机 Studio 切片核对」按钮**（写入核对页签）与命令行 `python -m core.cli verify 文件.3mf`：
   调 `bambu-studio.exe --slice` 无界面切一片，从 gcode 里把层高、墙数、内外壁速度、首层速度、
   风扇上下限、热床温度、支撑开关读回来，逐项和表格对照；不一致的标红。
2. **支撑速度改成「只慢不快」**：原来 `support_speed` 按机型上限算，实测被抬到 206（原值 150）、
   接触面 142（原值 80）——树状支撑的细枝快了会晃、接触面快了更难拆。现在算出来比工程原值快就退回原值。
3. **板子列表只留 Studio 真有的五种**（原 1.2.4 内容）：「光滑 PEI」归进高温板，换机型按官方
   `not_support_bed_type` 过滤（H2C/H3C/P3C 没有低温板，A2L/X2D 也没有低温板）。

4. **「导入进去不对」的真根因：本机 Studio 根本没有那块板**（本机实测 Studio `02.03.00.02`
   的板型只有四个：`Cool Plate`、`Engineering Plate`、`Smooth PEI Plate / High Temp Plate`、
   `Textured PEI Plate`，整个 profiles 目录里 `Supertack` 出现 0 次）。工程与我们的输出都写着
   `curr_bed_type = Supertack Plate`，导入后 Studio 找不到这块板 → 板子退回默认、板温读的是它
   不读的 `supertack_plate_temp` 键。
   现在（`core/studio_env.py`）：读本机 Studio 的版本、认识的板型、机型清单，
   - 下拉只列**本机认识**且这台机器支持的板；
   - 工程用的板本机不认识时，自动换成能用的板（纹理 PEI → 光面/高温 → 工程板 → 低温板），
     **同时把 `curr_bed_type` 一起改掉**（只改温度不改板名，Studio 照样按旧板解释），
     板温以原来的值为基准，不套新板基线；
   - 保存后在「写入核对」页签追加兼容性几行：本机 Studio 版本 / 工程文件版本 / 板子是否认识 / 机型是否存在；
   - CLI `optimize` 走同一套判断并打印提示，`python -m core.cli verify` 同样可用。

5. **「每一项改动都生效」变成可验证的**（`slice_check.parse_config` / `compare_all`）：
   Bambu Studio 会把**切片时实际采用的整套参数**以 `; key = value` 写在 gcode 的
   `CONFIG_BLOCK` 里（实测 471 项）。现在保存后点「用本机 Studio 切片核对」，除了原来那
   9 项特征值，还会把**写进文件的每一个键**与这份配置块逐键对照，结论分三种：
   生效 / **被切片器改成别的值**（这才是真正「没生效」）/ 不参与切片（这类键不进 gcode 配置）。
   实测（鱼缸温度计支架 + 室温 12°C）：写入 44 项 → 采用一致 44 项、被改写 0 项、不进 gcode 0 项。

验证：`python -m pytest tests -q` → 363 passed, 2 skipped, 224 subtests
（新增 `tests/test_slice_check.py` 21 条、`tests/test_studio_env.py` 12 条）。

## v1.2.4（内部迭代，已并入上面的 1.2）

**板子只提供 Bambu Studio 切片器里真有的那些。**

| 现象 | 真根因 | 现在 |
|---|---|---|
| 板子列表里有「光滑 PEI 板」，写进去 Studio 不认 | 工程文件里只有五个板温键（`supertack_/textured_/hot_/eng_/cool_plate_temp`），「光滑 PEI」在 Studio 里和「高温板」是同一格（官方 machine 预设写作 `Smooth PEI Plate / High Temp Plate`，共用 `hot_plate_temp`） | 下拉固定五项：超粘板 Supertack / 纹理 PEI 板 / 高温板（含光滑 PEI）/ 工程板 / 低温板；「光滑 PEI」退成别名，工程里若写着它也自动归到高温板 |
| 选了 H2C/H3C/P3C 还能选低温板 | 没读官方 machine 预设的 `not_support_bed_type` | 换机型时下拉按官方限制重建：H2C/H3C/P3C 没有低温板与高温/光滑 PEI，A2L/X2D 没有低温板；原来选的板被排除时自动退回「跟随工程」并在日志说明 |
| 光滑 PEI 的板温按纹理板算 | `Smooth PEI Plate → textured_plate_temp` 的映射错了 | 归到 `hot_plate_temp`，与高温板一致 |

验证：`python -m pytest tests -q` → 322 passed, 2 skipped, 224 subtests
（新增 `TestOnlyStudioPlateTypes` 5 条、`TestBedOptionsFollowMachine` 3 条）。

# Bambu Smart Tuner 更新说明

## v1.2.3（2026-11-26）

三个用户实测反馈，全部落在界面上。

### 1. 室温输入有 bug（已修）
| 现象 | 真根因 | 现在 |
|---|---|---|
| 填了室温没反应 / 填 0 像没填 | 用 `QSpinBox` 的「特殊值 = 不指定」，0 既表示不指定又是合法室温；而且填过之后回不到不指定 | 换成普通输入框：空着＝不动，敲 8 就是 8°C，敲完 0.5 秒自动重算，回车立刻算 |
| 22～25°C 填了毫无提示 | `room_note` 只在「推导值有变化」时才写，常规室温 delta=0 就什么都不显示 | 只要填了就给一句话：常规区间也说「热床 70°C / 风扇按标定值走，不需要修正」 |
| 30°C 还提示「冷天容易翘边」 | 文案写死 | 分三种：天冷加温（防翘边）/ 天热减温（防粘死难取件）/ 常规区间不用动 |
| 室温 5°C 板温跳到 85°C | 加温没有上限 | 加温最多 +12°C；各板另有物理上限（低温板 45°C、PEI 系列 85°C、高温/工程板 90°C） |

### 2. 风扇强弱：默认自动，也能手动
- 默认档就是「自动」＝按耗材基线，冷天自动再降 10 个百分点。
- 下拉可选「比标定低 20% / 低 10% / 不加不减 / 高 10% / 高 20%」；
  选了具体档位就照你给的来，**不再叠加**自动修正（以前是叠加，等于偷偷又降一档）。
- 引擎侧 `fan_trim` 默认值由 `0` 改成 `None`（=自动），CLI 同步。

### 3. 方案功能删掉
- 用户反馈：「选模式就相当于方案了」。一屏里的模式单选 + 机型/耗材/喷嘴/板子/室温/
  风扇/支撑本身就是一套方案，再叠一层「存为方案」只是多学一个概念。
- 删除：界面那一行（下拉 + 存为方案 + 删除）、`core/user_presets.py`、
  `%APPDATA%\BambuSmartTuner\presets.json` 读写、相关测试与文档。
- 接缝勾选框因此独占一行，不再和方案挤在一起。

### 验证
- `python -m pytest tests -q`：**314 passed / 2 skipped**（含 UI 端到端 19 条）。
- 室温实测：填 8°C → 文件里 `supertack_plate_temp=82`（+12 上限）、首层 87；
  填 22°C → 70/75 不变，结论卡写「常规区间」；填 30°C → 68/73，写「天热粘死」。
- 风扇实测：室温 12°C 自动档 → min 10% / max 40%；手动 0 档 → 20% / 50%；+10 → 30% / 60%。

---

当前版本：**v1.2.2**（2026-11-26）
这一个 zip 就是最新版，旧的 v1.2 / v1.2.1 / v1.2.1b 已下线，不用再找。

---

## 一、v1.2 系列到底改了什么

### v1.2（第一版）：把「设了不生效」这条根挖掉

用户反馈的三个现象，后面查明是三个不同的根因：

| 现象 | 真正的根因 | 修法 |
|---|---|---|
| 参数有时生效、有时不生效 | 热床/风扇这些键属于**耗材页**，但写入时只在「工艺槽」里声明过差异 → Bambu Studio 按耗材预设盖回默认值 | 三槽分别声明：工艺槽 / 耗材槽 / 机器槽（`core/preset_diff.py`） |
| 选了机型后生成的 3mf 不对应 | 从不重写机器页（`printer_model` / `printable_area` / `machine_max_*`），Studio 按机器页认机器 | 新增 `core/machine_sync.py`，保存时同步机器页 |
| 手动选机型后参数又变回默认 | 同上，机器页没跟着变 | 同上 |

同时按反馈新增：

* **结论卡**（界面上一句话讲清「这样调整之后会变成什么样」），不用再对着一堆参数值猜；
* **热床与风速按「耗材 × 打印板 × 室温」推导**（天冷翘边就靠这个）；
* **参数方案**（内置 3 套 + 自己存），存在 `%APPDATA%\BambuSmartTuner\presets.json`；
* **支撑好拆档**（标准 / 好拆 / 极好拆），只改 Z 面间隙与接触面，不动「要不要开支撑」；
* **圆柱件斜接缝**，输出命名 `*_optimized_v2_*.3mf`，**永不覆盖**原工程与上一版。

### v1.2.1：修 v1.2 自己带出来的毛病

* 换喷嘴不同步机器页（机型号没换、喷嘴从 0.4 改成 0.6 时，机器页还写着 0.4）——已修；
* 打印板默认写死 Supertack（现在默认「跟随工程」，下拉显示中文名）；
* 新增控件压在旧控件上（打印板那一行和「原始值」叠字）——重排成：打印板/室温/风扇/支撑好拆 一行，接缝/方案 一行；
* 明细表太挤 → 拆成四个页签：参数对比 / 逐件明细 / 推导复核 / 真机同步；
* 首层温度方向搞反了（首层该更热，原来写的是 −5°C）——改成 +5°C；
* **「方案」关掉不还原** → 现在会回到你套用之前的设置；
* **「盒子降速严重」** 三条根因：薄壁误判、形状层与几何层对同一键重复扣分、体积流量上限静默压低内壁/填充速度——都已修，结论卡里会写明「被体积流量上限压着」。

### v1.2.2（当前版）：让不同模型真的拿到不同参数

新增三个几何量：

| 新量 | 怎么量 | 决定什么 |
|---|---|---|
| 最长悬垂边 | 所有朝下（悬垂）三角面的最长投影边 | ≥20 mm 且悬垂占比 ≥3% → 桥接速度压到 ≤30 mm/s |
| 悬垂高度分布 | 悬垂面积里落在上部 40% 高度的比例 | ≥60% → 支撑接触面顶层 +1 |
| 站得稳不稳 | 细高比 ≥3 且脚底面积 <2500 mm² | 裙边加宽 ≥6 mm、outer_only、首层 ≤40 mm/s |

并补上一个一直没接上的地方：**自动档的支撑开关终于按几何判断**。
以前 `support_plan.decide()` 写好了却没人调用，「支撑根据模型调」只调了密度和形态，
开关一直不动——有悬垂的件照样一张支撑都不长。现在：

* 需要支撑 → 自动写 `enable_support=1`，并提示你去 Studio 核一眼落点；
* 不需要 → 不擅自关掉你工程里本来开着的支撑；
* 你选「强制关闭」→ 几何判断不许再打开。

---

## 二、验证情况

* 单元测试：`318 passed, 2 skipped`（含 offscreen 跑的界面流程测试 20 条）；
* 四个不同件跑出来的参数确实不同（扁平板 / 小齿轮 / 圆柱花瓶 / 悬垂塔）：
  只有悬垂塔拿到 `enable_support=1`、`bridge_speed=30`、`support_interface_top_layers=3`、`initial_layer_speed=40`；
* 保存后自动切到「写入核对」页：逐键列出「表格里的值 / 文件里的值 / 结果」，实测 36 项全部一致。

---

## 三、怎么用

1. 解压后双击 `BambuSmartTuner.exe`；
2. 载入 3mf → 确认识别出的机型/耗材/喷嘴（可手动改）；
3. 按需填：打印板、室温（天冷一定要填）、风扇强弱、支撑好拆；
4. 点「开始优化」，看上面的结论卡；
5. 点「存为新 3mf」，然后看「写入核对」页确认都写进去了；
6. 用 Bambu Studio 打开新文件切片——**不要**再手动改面板上的值（改了就等于覆盖）。

规则库在 `rules/BambuRules.json`，改完重启程序生效。

---

## 四、已知边界（不藏着）

* 不是 AI、不训练模型：这层是几何测量 + 规则表，覆盖 18 机型 / 5 耗材 / 6 模式；
* 悬垂「下面有没有东西托」是用高度比例近似，不是逐层布尔求交；
* 多对象工程按「最保守」合并成一套参数，逐件不同层高要等后续版本；
* 工程里你手改过的打印板、判定角、回抽等参数会被保留（preserve），不会被覆盖；
* 一份工程只按第一种耗材推导，多耗材请分别导一次。
