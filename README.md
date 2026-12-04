# Keqing Night Clock（刻晴夜间时钟）

> **EN** · Restores the Genshin Keqing-edition clock-widget digits in ColorOS **dark mode** — systemless Magisk/Kitsune module for OnePlus Ace 3 Keqing Edition (PJE110), plus an experimental **no-root** runtime-overlay variant (untested, may not work on your firmware).
>
> **中文** · 修复一加 Ace 3 刻晴定制版在**深色模式下时钟小部件数字丢失**的问题——root 方案为 systemless 模块（已实测有效）；另提供**无 root** 运行时 overlay 测试版（未实机验证，你的固件上不一定生效）。

[English](#english) | [中文说明](#中文说明)

---

<a id="english"></a>
## English

**Keqing Night Clock** restores the Genshin Impact Keqing edition's themed clock-widget digits when **dark mode** is active on the OnePlus Ace 3 Keqing Edition (PJE110, ColorOS 14).

![Clock widget in dark mode — Keqing digits preserved](docs/clock_crop.jpg)

<details>
<summary>Full home-screen screenshot</summary>

![Full home screen in dark mode with Keqing clock digits](docs/screenshot_dark_mode.jpg)

</details>

### The problem

The stock preinstalled theme overlay `/vendor/overlay/PUIThemeKeqingClock.apk` ships the 11 custom digit bitmaps (`ic_clock_widget_num_0..9`, colon, refresh icon) **only for the default (day) configuration** — there is no `uiMode=night` variant in its compiled resource table. When dark mode kicks in, the widget re-resolves resources for the night configuration, finds no themed digits, and falls back to the plain text-clock layout. OPPO never fixed this; the support thread went nowhere.

### The fix

This project repackages the stock overlay with **surgical `resources.arsc` edits**:

1. **Package rename** — `com.coloros.alarmclock.PUIThemeKeqingClock` → `com.coloros.alarmclock.PuiThemeKeqingNight` (same byte length, in-place UTF-16 pool edit). A new package name avoids the signature-mismatch rejection that PackageManager would otherwise raise against a re-signed system overlay.
2. **Night config injection** — a duplicate `ResTable_type` chunk for the overlay's drawable type is appended to `resources.arsc` with an extended 36-byte `ResTable_config` (`uiMode = NIGHT_YES 0x02`, density 480 preserved). All 4316 entries are nulled except the 12 Keqing digit bitmaps, keeping the chunk small.
3. **Fresh signing** — the APK is signed v1+v2 with a project key (it is a *new* package, so there is nothing to conflict with).

The signed overlay is wrapped in a **Magisk/Kitsune module** that file-bind-mounts it over the stock path at boot — **no partition is ever written**. Disable the module and the phone is 100% stock again.

### Tested device / 测试设备

| Item | Value |
|---|---|
| Device | OnePlus Ace 3 Genshin Keqing Custom Edition（一加 Ace 3 原神刻晴定制版） |
| Model | PJE110 |
| OS | ColorOS 14.0.0.810 (CN01) |
| Kernel | 5.15.123-android13-8 |
| Root | Kitsune (Magisk fork), Zygisk enabled |
| Verified | 2026-12 — dark mode shows Keqing digits after module install + reboot |

Other devices with the same `PuiTheme` clock overlay may work but are untested.

### Install / 使用方法

**Rooted route (recommended) / root 路线（推荐）：**

1. **Requirements**: unlocked bootloader, root via Magisk / KernelSU / Kitsune
2. Download `keqing_night_clock_v1.0.0.zip` from [Releases](https://github.com/SadEggs/keqing-night-clock/releases/latest)
3. In the root manager: **Modules → Install from storage** → pick the zip
4. **Reboot**
5. Enable dark mode — the desktop clock widget now keeps the Keqing digits

**No-root route (experimental) / 无 root 路线（实验性）：**

> ⚠️ **TEST BUILD — may not work on your firmware.** Verified only on PJE110 + ColorOS 14.0.0.810 via the *root* module. The runtime variant depends on ColorOS's OverlayManagerService policy and the target app's `<overlayable>` whitelist; if the platform rejects user overlays, the enable command fails harmlessly. Real-device results needed — feedback welcome!
>
> ⚠️ **测试版——不一定有效果。** 仅 root 模块在 PJE110 + ColorOS 14.0.0.810 上实机验证过。运行时变体依赖 ColorOS OverlayManagerService 策略和目标应用的 `<overlayable>` 白名单；若系统拒绝用户 overlay，enable 命令会无害地失败。急需实机反馈！

Requires only USB debugging (adb). The same night-enabled overlay is packaged as a
**runtime RRO** — a normal installable APK that the system OverlayManager applies
over the clock app at runtime. Nothing is mounted; the APK sits in `/data/app`
like any sideloaded app.

1. Download `overlay_night_runtime_signed.apk` from [Releases](https://github.com/SadEggs/keqing-night-clock/releases/latest)
2. Connect the phone to a PC with adb, then:

```bash
adb install overlay_night_runtime_signed.apk
adb shell cmd overlay enable --user current com.coloros.alarmclock.PuiThemeKeqingNight
```

3. Toggle dark mode off/on once.

**Uninstall (no-root route):**

```bash
adb shell cmd overlay disable --user current com.coloros.alarmclock.PuiThemeKeqingNight
adb uninstall com.coloros.alarmclock.PuiThemeKeqingNight
```

**No-root caveats / 无 root 路线的限制：**

- Whether the platform accepts a user-installed overlay depends on ColorOS's
  OverlayManagerService policy and on whether the target clock app declares an
  `<overlayable>` resource whitelist. If it rejects, the enable command fails with
  `SecurityException` / `OverlayNotSignedProperly` — harmless, just uninstall.
- The overlay stays a normal user app: uninstalling removes all traces.
- Runtime RROs do not survive in some ROMs' boot flows if the app is force-stopped;
  simply re-run the enable command in that case.

**Uninstall / 卸载 (root route)**

Remove the module in the root manager and reboot. Nothing persists (module uses file-level bind mount only; zero partition writes).

### Troubleshooting / 排错

**Root route / root 路线：**

```bash
adb shell cat /data/local/tmp/keqing_night.log
```

- `mounted OK` — module active; if digits still wrong, toggle dark mode once
- `mount FAILED` — kernel lacks file bind-mount support; report an issue
- Log file missing — module service did not run; check module enabled state

**No-root route / 无 root 路线：**

```bash
adb shell cmd overlay list --user current | grep PuiThemeKeqingNight
```

- Shows `[x]` — overlay enabled; toggle dark mode once if digits unchanged
- Shows `[ ]` — overlay installed but disabled; run the enable command again
- Package missing — install failed; check `adb install` output
- Enable command throws `SecurityException` — ColorOS restricts user overlays on
  this target; the no-root route is unavailable on your firmware, use the root
  module instead

### How it works (technical)

See [`scripts/build_night_overlay.py`](scripts/build_night_overlay.py) for the full `resources.arsc` surgery: chunk-level clone, config extension to 36 bytes, entry masking, package/table size fixups, and a post-build verifier that asserts the night chunk exists and the package rename took.

CI builds everything automatically on push: [`.github/workflows/build.yml`](.github/workflows/build.yml)

### Disclaimer

- **AI-generated**: the entire analysis, binary format surgery, and build pipeline were produced by an AI assistant (GLM-5.3-Flash via DeepSeek) and reviewed/verified on a real device by SadEggs. Firmware layouts are firmware-specific — use at your own risk.
- This touches **no partition**, but it does mount a file over a vendor path. Worst case: the overlay fails to load and the widget looks default; unmount by disabling the module.

---

<a id="中文说明"></a>
## 中文说明

**刻晴夜间时钟**：在一加 Ace 3 原神刻晴定制版（PJE110，ColorOS 14）上，让桌面数字时钟小部件在**深色模式下继续显示刻晴主题定制数字**。

![深色模式下的时钟小部件——刻晴数字正常显示](docs/clock_crop.jpg)

### 问题

出厂预装的主题 overlay `/vendor/overlay/PUIThemeKeqingClock.apk` 只在**白天配置**里注册了 11 张定制数字位图（`ic_clock_widget_num_0..9`、冒号、刷新图标）——编译后的资源表里**没有夜间（uiMode=night）变体**。深色模式一开，小部件按夜间配置重新解析资源，找不到主题数字，就回退到系统默认的文字时钟布局。OPPO 一直没修，客服反馈石沉大海。

### 修复原理

本项目对原厂 overlay 的 `resources.arsc` 做**外科手术**：

1. **包名重写** —— `com.coloros.alarmclock.PUIThemeKeqingClock` → `com.coloros.alarmclock.PuiThemeKeqingNight`（等长字节原地替换）。新包名避免了 PackageManager 对重签名系统 overlay 的签名冲突拒绝。
2. **夜间配置注入** —— 在 `resources.arsc` 里克隆一份 drawable 类型的 `ResTable_type` 块，把配置扩展为 36 字节（`uiMode = NIGHT_YES 0x02`，保留 480dpi）。4316 个条目中只保留 12 个刻晴数字位图，其余全部置空，控制体积。
3. **全新签名** —— 用项目自生成密钥做 v1+v2 签名（新包名 = 无签名冲突）。

签名后的 overlay 被打包成 **Magisk/Kitsune 模块**，开机时以文件级 bind-mount 覆盖原厂路径——**不写入任何分区**。停用模块，手机 100% 回到原厂状态。

### 测试设备

| 项目 | 参数 |
|---|---|
| 机型 | 一加 Ace 3 原神刻晴定制版 |
| 型号 | PJE110 |
| 系统 | ColorOS 14.0.0.810 (CN01) |
| 内核 | 5.15.123-android13-8 |
| Root 环境 | Kitsune（Magisk fork），Zygisk 开启 |
| 验证结果 | 2026-12 实机验证：装模块 + 重启后，深色模式时钟小部件显示刻晴数字 ✅ |

使用相同 `PuiTheme` 时钟 overlay 的其他机型理论上通用，未测试。

### 安装步骤 / 使用方法

**root 路线（推荐）：**

1. **前提**：已解 BL，已 root（Magisk / KernelSU / Kitsune 任一）
2. 从 [Releases](https://github.com/SadEggs/keqing-night-clock/releases/latest) 下载 `keqing_night_clock_v1.0.0.zip`
3. 打开 root 管理器 → **模块** → **本地安装** → 选择 zip
4. **重启手机**
5. 开启深色模式 → 桌面时钟小部件保持刻晴定制数字 🎉

**无 root 路线（实验性）：**

> ⚠️ **测试版——不一定有效果。** 仅 root 模块在 PJE110 + ColorOS 14.0.0.810 上实机验证过。运行时变体依赖 ColorOS OverlayManagerService 策略和目标应用的 `<overlayable>` 白名单；若系统拒绝用户 overlay，enable 命令会无害地失败。急需实机反馈！

只需 USB 调试（adb），不需要 root。同一个夜间 overlay 被打包成**运行时 RRO**——一个普通的可安装 APK，由系统 OverlayManagerService 在运行时把它应用到时钟 App 上。不做任何挂载，APK 就像普通侧载应用一样待在 `/data/app` 里。

1. 从 [Releases](https://github.com/SadEggs/keqing-night-clock/releases/latest) 下载 `overlay_night_runtime_signed.apk`
2. 手机连电脑（adb），执行：

```bash
adb install overlay_night_runtime_signed.apk
adb shell cmd overlay enable --user current com.coloros.alarmclock.PuiThemeKeqingNight
```

3. 深色模式开关切换一次。

**无 root 卸载：**

```bash
adb shell cmd overlay disable --user current com.coloros.alarmclock.PuiThemeKeqingNight
adb uninstall com.coloros.alarmclock.PuiThemeKeqingNight
```

**无 root 路线说明：**

- 系统是否接受用户安装的 overlay，取决于 ColorOS 的 OverlayManagerService 策略以及时钟 App 是否声明了 `<overlayable>` 资源白名单。如果被拒绝，enable 命令会报 `SecurityException`——无害，直接卸载即可。
- overlay 就是个普通用户应用：卸载即完全清除，不留痕迹。
- 某些 ROM 的启动流程中运行时 overlay 可能失效（如 App 被强停）；重新执行一次 enable 命令即可。

**root 路线卸载：**

在 root 管理器里删除模块并重启即可。无任何残留（模块只做文件级 bind-mount，零分区写入）。

### 常见问题排查

**root 路线：**

```bash
adb shell cat /data/local/tmp/keqing_night.log
```

- 显示 `mounted OK` — 模块已生效；若数字仍不对，切换一次深色模式
- 显示 `mount FAILED` — 内核不支持文件级 bind-mount，请提 issue
- 日志文件不存在 — 模块 service 未运行，检查模块是否启用

**无 root 路线：**

```bash
adb shell cmd overlay list --user current | grep PuiThemeKeqingNight
```

- 显示 `[x]` — overlay 已启用；数字没变就切换一次深色模式
- 显示 `[ ]` — 已安装但未启用；重新执行 enable 命令
- 找不到包 — 安装失败，看 `adb install` 输出
- enable 命令报 `SecurityException` — 你的固件限制用户 overlay，无 root 路线不可用，请用 root 模块

### 技术细节

完整 `resources.arsc` 手术过程见 [`scripts/build_night_overlay.py`](scripts/build_night_overlay.py)：块级克隆、配置扩展到 36 字节、条目掩码、包/表尺寸修复，以及构建后自动校验（夜间块存在性 + 包名重命名断言）。

CI 会在每次 push 时自动构建：[`.github/workflows/build.yml`](.github/workflows/build.yml)

### 免责声明

- **AI 生成**：全部分析、二进制格式手术、构建流水线由 AI 助手（GLM-5.3-Flash via DeepSeek）生成，由 SadEggs 在实机上复核验证。固件布局因版本而异，使用风险自担。
- 本方案**不触碰分区**，但会在 vendor 路径上挂载文件。最坏情况：overlay 加载失败、小部件显示默认样式；停用模块即卸载还原。

## License / 许可证

MIT License — see [LICENSE](LICENSE)

## Credits / 署名

- Author / 作者：**SadEggs**
- AI build pipeline / AI 构建流水线：GLM-5.3-Flash (DeepSeek harness) — all analysis, arsc surgery and CI authored by the AI, reviewed by SadEggs
- Root framework compatibility: Magisk / KernelSU / Kitsune
