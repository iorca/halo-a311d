# halo-a311d

Amlogic A311D —— **Halo 底板** + **荣品 PRO-A311D 核心板**，mainline 内核与设备树，基于 armbian/build 构建。

[![dtb-check](https://github.com/iorca/halo-a311d/actions/workflows/dtb-check.yml/badge.svg)](https://github.com/iorca/halo-a311d/actions/workflows/dtb-check.yml)
[![kernel-build](https://github.com/iorca/halo-a311d/actions/workflows/kernel.yml/badge.svg)](https://github.com/iorca/halo-a311d/actions/workflows/kernel.yml)

两条 CI 都跑在 GitHub 官方 runner，无需自托管：
- **dtb-check**（`ubuntu-24.04`）：只编 dtb，约 20~30 秒，DTS 语法快检
- **kernel-build**（`ubuntu-24.04-arm`）：armbian 完整构建，50~55 分钟（target=build）

---

## 状态速览（CI 实证，非推断）

| target | 分支 | 结果 | 证据 |
|---|---|---|---|
| `kernel` | main | ✅ | run `39462193272`，产物 `halo-a311d-kernel` 71 MB，两个 dtb 齐全 |
| `uboot` | gxlimg | ✅ | run `39457685081`，`linux-u-boot-halo-a311d-current`（主线 u-boot v2026.04 重打包进厂商 FIP）|
| `firmware` | 两分支 | ✅ | run `39456750049`，164 MB |
| `build` | gxlimg | ✅ | run `39547492248`，Runtime 54:37，**1.68 GiB 镜像**，`boot.scr` 已含冷切换逻辑 |
| `rootfs` | — | — | 未单独跑；`build` 已含 rootfs 环节 |

⚠ 上表是 CI 实证（编得出来 + 文件都在）。真机进展见文末「刷写与启动顺序」：
2026-11-09 清除 eMMC 三处 FIP 后，**Armbian 从 TF 卡成功启动**
（`root@halo-a311d`，根在 `/dev/mmcblk0p1`）。厂商 Android 已移除、DDR 正常。
**以太网 1Gbps 已跑通**（`end0`、`Link is Up - 1Gbps/Full`、`crc_error=0`、
DHCP 拿到 `192.168.5.120`、ping 8.8.8.8 通）。
⚠ 上述 1Gbps 以太网为 **V0.3 旧底板**（3.3V 域、`rgmii`+2ns）实测结论；
**MAIN_V1.2 新底板（1.8V 域、`rgmii-id`）尚未上板**，待验 6 项见文末「已知限制」。
冷切换 `gpio read 66` 已真机实测闭环（`althea: SEL(gpio 66 = GPIOA_2) = 0` → USB3.0 dtb）。

### Release 发布：只认「可刷写镜像」

判据是**产物性质** —— 五个 target 里只有 `build` 会产出可刷写镜像（压缩后 `.img.xz`），
也只有它刷得进机器。所以 Release 只在 `TARGET_KIND == build` 时发布，
`kernel`/`uboot`/`rootfs`/`firmware` 出的都是 deb 或归档，不发布。

两种发版方式，**任选其一**：

**方式 A — 推 tag**（语义更正式，会新建 tag）
```bash
git checkout gxlimg-full-mainline-uboot
git tag -a v2026.10.21-mainline -m "发布说明"
git push origin v2026.10.21-mainline
```

**方式 B — 手动 dispatch**（不新建 tag，省一步）
在 Actions 页面 `kernel-build` → `Run workflow`：
- `target` 选 **build**
- `release` 选 `noble`
- `tag` 可留空（自动生成 `build-<日期>-<sha8>`），也可手填如 `v2026.10.21-mainline`

> 推 tag 时 `TARGET_KIND` 被强制为 `build`（`.github/workflows/kernel.yml:95`），
> 两种方式最终都会跑完整镜像并发布 `.img.xz` + 两个 dtb + deb。
> 镜像由 armbian 在构建时直接压缩（`COMPRESS_OUTPUTIMAGE=xz`，裸 `.img` 自动删除），
> 不是事后压一遍；`Collect artifacts` 会硬校验「必须有 `.img.xz`、不许有裸 `.img`」，
> 压缩没生效直接判红。
>
> 真兜底是脚本里的 `IMAGES` 空值检查：找不到镜像直接 `exit 1`，
> 不会发出一个「只有 dtb、没有可刷镜像」的 Release。

---

## 分支策略

| 分支 | u-boot 来源 | 说明 |
|---|---|---|
| `main` | LibreELEC khadas-vim3 FIP 散件 + **主线 u-boot v2026.04**（`uboot_g12_postprocess`）| 稳定路线 |
| `gxlimg-full-mainline-uboot` | `fip-blob/` 本板厂商完整 FIP + **gxlimg 重打包主线 u-boot** | 主线 u-boot 路线 |

> 两条线的 `bl33` 都是 armbian 编出的主线 u-boot v2026.04，
> 差别只在 FIP 的其余组件来源（LibreELEC VIM3 散件 vs 本板厂商 blob）。
> 证据：`meson64_common.inc:127` 的 `mv u-boot.bin bl33.bin`；
> `extensions/gxlimg.sh` 的 `gxlimg_repack_fip_with_new_uboot()`。

### 哪些文件两条线必须一致

| 分类 | 内容 |
|---|---|
| **必须逐字节一致** | `dt/**`、`patch/**`、`.github/workflows/**`、`scripts/**`（除 `deploy-to-build.sh`）|
| **受控差异** | `scripts/deploy-to-build.sh` —— gxlimg 版必须是 main 版的**超集**（gxlimg 多了 fip-blob 注入段）|
| **允许不同**（只提示）| `config/boards/halo-a311d.conf`（hook 不同）、`boot/boot-meson64.cmd`、`docs/**`、`README.md` |
| **只属于 gxlimg** | `fip-blob/**`（main 用 LibreELEC 方案，不需要厂商 blob）|

**同步时别整文件跨分支拷** —— 会互相覆盖独有段。
`scripts/deploy-to-build.sh` 尤其危险：gxlimg 版比 main 版多一整段。

### 同步纪律（重要）

**两条线共享 95% 的内容，绝大多数改动必须同时出现在两条分支上。**

最容易出的错：cherry-pick 到一条线之后**忘了切回另一条**，改动就只落在一条线上。
而两条线的 `.github/workflows/` 与 `scripts/check-*.py` 内容**完全相同** →
提交错分支**不会**让任何检查变红 → 板级 DTS 静默漂移，两条线产物行为不一致。

为此有四道保险：

1. **本地 git hook**（`scripts/hooks/`）—— 最早拦截，在本地就发生：
   ```bash
   cp scripts/hooks/pre-commit .git/hooks/pre-commit
   cp scripts/hooks/pre-push   .git/hooks/pre-push
   chmod +x .git/hooks/pre-commit .git/hooks/pre-push
   ```
   - `pre-commit`：**必须显式声明目标分支**，且声明要与当前分支一致，否则拒绝提交。
     ```bash
     TARGET_BRANCH=main git commit -m "..."
     ```
     > 为什么强制：2026-10-27 一天之内因为「看漏了 `git branch --show-current`
     > 的输出」犯了三次。把它写进命令 = 把意图写下来，让机器替你核对。
   - `pre-push`：推送前用 `scripts/check-branch-sync.py` 比对**推送之后**的
     两条线，不同步就拒绝推送（推 tag 放行）。
2. **CI 第 1 道检查**（`scripts/check-branch-sync.py`）
   直接比对两个远端分支的树，任何漏同步立刻报红。
   `dtb-check.yml` 在**两条分支**上都会触发（`push.branches` 含两者）。
3. **本地一条命令同步**（`scripts/sync-to-both-lines.sh`）
   ```bash
   ./scripts/sync-to-both-lines.sh          # 同步 HEAD 到两条线并推送
   ./scripts/sync-to-both-lines.sh <sha>    # 指定 commit
   ```
   它会切分支 → cherry-pick → 推送 → 跑同步检查 → 打印最终状态。
   **不会** `reset --hard`：本地与远端分叉时直接停下并打印两个 sha，
   把"要不要丢东西"的决定权留给人。
4. **手动核对**
   ```bash
   git ls-remote origin refs/heads/main refs/heads/gxlimg-full-mainline-uboot
   python3 scripts/check-branch-sync.py --repo . \
       --ref-a origin/main --ref-b origin/gxlimg-full-mainline-uboot
   ```

> ⚠ **判断"是否已推送"不要用 `git log --branches --not --remotes`** ——
> 本仓库的 fetch refspec 历史上只配了 `main`，其他分支从没有过
> remote-tracking ref，会把早已推送的提交全列成"未推送"（假象）。
> 用 `git ls-remote origin refs/heads/<branch>`。

---

## 快速开始

```bash
git clone --depth 1 https://github.com/armbian/build.git
./scripts/deploy-to-build.sh ../build      # 注入本仓库板级文件
cd ../build
./compile.sh kernel BOARD=halo-a311d BRANCH=edge   # edge-7.3 分支；main 分支仍是 current
```

产物：`output/debs/linux-{image,dtb,headers}-edge-meson64_*.deb`

CI 里手动触发（workflow_dispatch）的 `target` 只有这五个 —— armbian **没有 `image` 这个
target**（传错会 `Unknown argument image` + exit 43）：

| target | 说明 |
|---|---|
| `kernel`（默认） | 只编内核 deb |
| `build` | 内核 + rootfs + **完整镜像**（推 tag 时强制走这个）|
| `uboot` | 只编 u-boot |
| `rootfs` | 只编 rootfs（需 `release`）|
| `firmware` | 只编固件包 |

`workflow_dispatch` 还有一个 `desktop` 选项（仅 `build` / `rootfs` 出镜像时有意义）：
留空 = 服务器版 minimal（默认）；选 `xfce` / `gnome` / `kde-plasma` / `mate` / `cinnamon`
则出桌面镜像（`BUILD_DESKTOP=yes` + `BUILD_MINIMAL=no` + `DESKTOP_ENVIRONMENT=<所选>` +
`HAS_VIDEO_OUTPUT=yes` + `DESKTOP_TIER=minimal` —— 五变量联动预设，armbian 官方 CLI
方式，不走 dialog；少任何一个都会撞上交互 dialog 在 CI 里死掉）。
⚠ 桌面镜像体积远大于 minimal（tier=minimal 约 500 MB 起），artifact 上传可能超限 ——
需要下载时走 Release 发布（`tag` 填非空即发）。

---

## 仓库结构

```
dt/meson-halo-a311d.dts          USB3.0 设备树（默认）
dt/meson-halo-a311d-pcie.dts     PCIe 设备树
config/boards/halo-a311d.conf    armbian 板级配置（两分支不同）
config/sources/families/meson-g12b.conf
                 覆盖 uboot_custom_postprocess，把本板接进 FIP 组装
fip-blob/halo-a311d/             厂商完整 FIP（gxlimg 分支用；main 不需要）
boot/boot-meson64.cmd            ⭐ armbian boot.cmd 的 fork，含冷切换逻辑
boot/althaea-mode.hush            冷切换脚本（可读参考，u-boot 不会自动 source）
scripts/deploy-to-build.sh        注入到 userpatches（两分支不同）
scripts/customize-image.sh        chroot 内执行，把 overlay 文件放进镜像
.github/workflows/dtb-check.yml   CI：dtb 语法快检
.github/workflows/kernel.yml      CI：ARM64 armbian 构建
docs/                             文档、厂商 DTS、VIM3 参考、电源树
```

---

## 板级配置

| 项 | 值 |
|---|---|
| BOARD | `halo-a311d` |
| BOARDFAMILY | `meson-g12b` |
| BOOTCONFIG | `khadas-vim3_defconfig`（同 SoC 复用）|
| SERIALCON | `ttyAML0`（UART_AO）|
| BOOT_FDT_FILE | `amlogic/meson-halo-a311d.dtb` |

**两个必须理解的 armbian 机制**

1. **`/userpatches` 被官方 `.gitignore` 排除** —— armbian 约定它是本地覆盖、不进版本库。
   所以板级文件由本仓库保管，CI 检出 armbian 后用 `deploy-to-build.sh` 注入。

2. **板级 dts 目录名必须严格等于 `KERNELPATCHDIR`**，否则 dts 被静默忽略：
   ```bash
   # config/sources/common.conf:126
   KERNELPATCHDIR="archive/${KERNEL_PATCH_ARCHIVE_BASE}-${KERNEL_MAJOR_MINOR}"
   ```
   `meson64_common.inc` 的 `case $BRANCH`（pin 基线 58eeb79）：`current→6.18` `edge→7.3` `oldlts→6.12`
   → **BRANCH=edge 必须注入 `userpatches/kernel/archive/meson64-7.3/dt/`**
   → 写死的症状是「编译 success、deb 也产出，但包里没有本板 dtb」，极难查。

---

## PCIe / USB3.0 冷切换

A311D 的 PCIe 与 USB3 共用同一个 combo PHY（`usb3_pcie_phy`）：

```dts
/* meson-g12-common.dtsi:164  */ &pcie { phys = <&usb3_pcie_phy PHY_TYPE_PCIE>; };
/* meson-g12-common.dtsi:2510 */ &usb  { phys = <&usb3_pcie_phy PHY_TYPE_USB3>; };
```

PHY 归属**编译期定死**（`#phy-cells = <1>`），运行期只改 SEL 只能换物理通路，
SoC 内部仍按 dtb 写死的那一侧枚举 → 失效。所以必须**冷切换：重启时选对应 dtb**。

### 硬件：R84 下拉，SEL 默认低电平（USB3.0）

```
GPIOA_2 ── R83(0Ω, 贴) ──→ PCIE_EN (U24.6 FUSB340 SEL)
                             ├── R82(4.7k) ──→ VCC3.3V 上拉（BOM=no，不贴）
                             └── R84(4.7k) ──→ GND 下拉（BOM=yes，贴）
```

上电默认 SEL = LOW → USB3.0；与旧板一致，U-Boot 读 `gpio read 66` 选 dtb。

**SEL 由电阻决定，SoC 不许驱动** —— 两个 dts 变体都在 `&gpio`（periphs bank）下
定义了 `fusb340-sel-hog` hog，状态属性显式写 `input`：

```dts
&gpio {
    fusb340-sel-hog {
        gpio-hog;                              /* 必需（bool） */
        gpios = <GPIOA_2 GPIO_ACTIVE_HIGH>;    /* 必需 */
        input;                                 /* 必须三选一：input/output-low/output-high */
        line-name = "FUSB340_SEL";
    };
};
```

SoC 一强驱（写 `output-*`）就把 strap 电平盖掉，读出来永远是自己的输出值。

⚠⚠ **两个容易踩的坑**（本仓库都踩过）：

1. **hog 必须是 gpio-controller 的子节点**。放在根节点下内核根本不会扫它
   （`drivers/gpio/gpiolib-of.c: of_gpiochip_scan_gpios()` 只遍历
   `dev_of_node(&chip->gpiodev->dev)` 的子节点）。
2. **状态属性必须显式写一个**。`input` / `output-low` / `output-high` 三选一，
   一个都不写时内核会打印
   `"no hogging state specified, bailing out"` 并**跳过该 hog** ——
   **不是"自动变成 input"**。

⚠ 另外注意：input hog 会让该线被内核标记为 REQUESTED，
**userspace 不能再 export 读写它**（不能 `echo` 到 `/sys/class/gpio/...`）。

### 软件链路（不是 extlinux）

```
boot/boot-meson64.cmd
  └→ userpatches/bootscripts/boot-meson64.cmd   （armbian 优先用这份覆盖自己的）
       └→ 镜像构建时由上游 partitioning.sh 编译成 /boot/boot.scr
            ├─ load armbianEnv.txt + env import -t
            ├─ 注入块：gpio read → setenv fdtfile
            └─ load ... dtb/${fdtfile}
```

**boot.scr 是谁编的**（上游 `lib/functions/image/partitioning.sh:511-527`）：

```bash
if [[ -f "${SDCARD}/boot/boot.cmd" ]]; then
    BOOTSCRIPT_OUTPUT=boot.scr        # 未设时的默认值
    mkimage -C none -A arm -T script -d "${SDCARD}/boot/boot.cmd" "${SDCARD}/boot/boot.scr"
fi
```

上游 `lib/functions/main/rootfs-image.sh:97-98` 的顺序是
`prepare_partitions`（编 boot.scr）→ `create_image_from_sdcard_rootfs`（rsync /boot 进镜像），
**先编后拷，顺序正确**。

> ⚠ 另有一条**设备侧**路径：`armbian-bsp-cli` 的 postinst
> （`lib/functions/bsp/armbian-bsp-cli-deb.sh`）也会用 mkimage 生成 boot.scr，
> 但只在 `BOOTSCRIPT_FORCE_UPDATE == yes || ! -f /boot/boot.cmd` 时才跑 ——
> 那是设备上首次装/升级 bsp-cli 用的，与镜像构建路径相互独立。

### ⚠ GPIO 必须写数字 66，符号名无效

```bash
gpio read althea_sel 66
```

`GPIOA_2` / `A_2` / `FUSB340_SEL` **三种都解析不了**，只会打印 `GPIO: 'x' not found`
然后静默兜底 USB3.0、PCIe 永远选不上。原因（u-boot 2026.04 源码）：

- `drivers/pinctrl/meson/pinctrl-meson.c:334` → `bank_name = priv->data->name` = `"periphs-banks"`
- `drivers/gpio/gpio-uclass.c:176` 用**前缀匹配**，`"GPIOA_2"` vs `"periphs-banks"` 不匹配
- 标签查找（`gpio-uclass.c:128`）只匹配已 request 的脚；`gpio-line-names` 需 `CONFIG_DM_GPIO_LOOKUP_LINE_NAME`

**GPIO 编号规则（A311D / G12B，U-Boot 全局号）**：
`gpio_renumber()`（`gpio-uclass.c`）按各 bank 的 `gpio_count` 累加分配 `gpio_base`。
本板 U-Boot 2026.04 中 **aobus 先 probe**，占去全局 0–14（GPIOAO_0~11 + GPIOE_0~2，
共 15 个脚），因此 periphs bank 的 `gpio_base = 15`：

| periphs bank | 全局号范围 |
|---|---|
| Z | 15–30 |
| H | 31–39 |
| BOOT | 40–55 |
| C | 56–63 |
| **A** | **64–79** |
| X | 80–99 |

⇒ **GPIOA_2 = 15（aobus base）+ 49（A 组起点）+ 2 = 66**。

⚠ **51 已作废**：那是只算 periphs 内偏移（49+2=51）、漏掉 aobus base=15 的旧推导，
用它读错脚 → 可能选到 `-pcie.dtb` 导致 USB 全静默。默认 66 已写入
`boot/boot-meson64.cmd:162`，需要覆盖时在 `/boot/armbianEnv.txt` 写
`althea_sel_num=66`；**任何地方都不要再写 51**。

依赖 `CONFIG_CMD_GPIO` + `CONFIG_CMD_GPIO_READ`（已在 board conf 的
`post_config_uboot_target__extra_configs_for_halo_a311d()` 里打开）。
`gpio read` 是 **U-Boot 命令**，不是 Linux 命令；平时不用手敲，开机串口看：
```
gpio: pin 66 (gpio 66) value is 0
althea: SEL(gpio 66 = GPIOA_2) = 0
althea: SEL=LOW -> USB3.0
althea: fdtfile=amlogic/meson-halo-a311d.dtb
```

详见 [docs/冷切换使用说明.md](docs/冷切换使用说明.md)。

---

## DTS 编写要点与踩过的坑

### 1. 必须显式 include dt-bindings 头

```c
#include <dt-bindings/gpio/meson-g12a-gpio.h>
#include <dt-bindings/gpio/gpio.h>
#include <dt-bindings/leds/common.h>
#include <dt-bindings/input/linux-event-codes.h>
#include <dt-bindings/interrupt-controller/irq.h>
```

缺了会怎样：`GPIOAO_10` 未定义 → 预处理把 `>` 当比较运算符 → 报错指向 `GPIOAO_10` 那一列，
完全看不出真实原因。（VIM3 靠 `meson-khadas-vim3.dtsi` 间接引入，板级文件没这层依赖。）

### 2. LED 的 trigger 属性必须写 `linux,default-trigger`

⚠⚠ **本条曾写反过**（原文写的是"不能写 `linux,default-trigger`"），已更正。

`linux,` 前缀**不是** binding 文档的写法而已 —— 它就是内核实际读的属性名：

```dts
run_led {
    label = "run";
    gpios = <&gpio_ao GPIOAO_10 GPIO_ACTIVE_HIGH>;
    linux,default-trigger = "heartbeat";   /* ✅ 必须带 linux, 前缀 */
    default-state = "on";                  /* ✅ 不是 "state" */
};
```

源码依据（v6.18）：

| 属性 | 谁读 | 行号 |
|---|---|---|
| `linux,default-trigger` | `drivers/leds/led-class.c` | 504 |
| `default-state` | `drivers/leds/led-core.c` → `led_init_default_state_get()` | 607 |
| plain `default-trigger` | **无人读** | — |
| plain `state` | **无人读** | — |

- `drivers/leds/leds-of.c` 已在 6.18 **删除**（`https://github.com/torvalds/linux` 全树
  搜索 `drivers/leds/leds-of.c` 返回 404），gpio-leds 走的是 LED core 的
  `fwnode_property_read_string(init_data->fwnode, "linux,default-trigger", ...)`。
- 写成 plain `default-trigger` → 属性被**静默忽略** → 灯常亮不闪，且**编译期无任何报错**。
- 写 `state = "on"` 同样无效（真正读的是 `default-state`）。

> dtc 不报错 ≠ 内核会读。属性名写错属于"编译通过、运行不生效"，
> CI 的语法检查抓不到，只能靠对着内核源码核对。

### 3. 不要 include `<dt-bindings/regulator/fixed-regulator.h>`

该文件在内核中不存在。cpp 遇 fatal error 会中断，**后续全部报成假语法错**，行号对不上。

### 4. SPI 用 `&spicc1`，SS0 要单独列进 pinctrl

```dts
&spicc1 {
    pinctrl-0 = <&spicc1_pins>, <&spicc1_ss0_pins>;   /* 两个都要 */
    num-cs = <1>;
    cs-gpios = <&gpio GPIOH_6 GPIO_ACTIVE_LOW>;
};
```

mainline 只有 `spicc0`/`spicc1`/`spifc`，**没有 `spi_A`/`spi_B`**。
厂商命名对应：`SPI_B` → `spi1`(pinctrl group) / `spicc1`(控制器)；`I2C_EE_M3` → `i2c3`。

### 5. 本地编译命令

```bash
cpp -nostdinc -I <kernel>/arch/arm64/boot/dts/amlogic -I <kernel>/include \
    -undef -D__DTS__ -x assembler-with-cpp <file>.dts -o /tmp/out.dts
dtc -I dts -O dtb -o /tmp/out.dtb /tmp/out.dts
```

- 必须 `-I <kernel>/include`（dt-bindings 在这里，不在 `scripts/dtc/`）
- ⚠ `include/dt-bindings/input/linux-event-codes.h` 是指向 `../../uapi/...` 的**符号链接**
  → sparse checkout 必须同时拉 `include/uapi`，否则断链

---

## 关键引脚（网表实测）

| 功能 | 引脚 | 极性 / 备注 |
|---|---|---|
| 运行灯 LED3（蓝灯） | GPIOAO_10 | `ACTIVE_HIGH`（Q6 NMOS 低边 + R29=0Ω/R30=100Ω/R28=4.7kΩ）|
| 红外接收 | GPIOAO_5 | `ACTIVE_LOW`（U39 IRM-V838M3）|
| SPI 屏 MOSI/MISO | GPIOH_4 / GPIOH_5 | 硬件 SPI1 |
| SPI 屏 CS (SS0) | **GPIOH_6** | `ACTIVE_LOW` |
| SPI 屏 SCLK | **GPIOH_7** | ⚠ 与 CS 别弄反 |
| 屏 RST / RS | GPIOA_3 / GPIOA_4 | 普通 GPIO |
| 屏背光 EN | GPIOH_8 | `ACTIVE_LOW`（Q12 MMBT3906 PNP 高边）|
| FUSB340 SEL | GPIOA_2 | LOW=USB3.0 / HIGH=PCIe（R84 下拉，默认 LOW）|
| PCIe PERST# | GPIOA_0 | `ACTIVE_LOW`（R85 4.7k 上拉 PCIE_3V3）|
| PCIe PEWAKE | GPIOA_1 | R86 4.7k 上拉 + R88=0Ω 串接（R89=0Ω 属 GPIOA_0 PERST#）|
| PCIe CLKREQ# | GPIOC_7 | `ACTIVE_LOW`（R87 4.7k 下拉，R90=0Ω 串接）|
| **U41 SHT40**（温湿度，装在 SoC 背面）| GPIOA_14/A15 | `&i2c3` ✅ 已启用，**地址 0x44**（实贴国产替代料；网表料号描述 0x46 为原装料，不适用）|
| 散热风扇 PWM | GPIOAO_11 | `&pwm_AO_ab` 0(A)，见下方 PWM 分配 |

⚠ **U45 (第二颗 SHT40) 硬件已删除**：新底板网表中不存在该器件，`&i2c_AO` 已 disabled。
U41 所在的 `TOUCH_I2C_SCL/SDA` 直连 CN2-64/62 → GPIOA_15/A14。
→ 这颗器件收不到 ACK，驱动永远探测不到它，写节点只是误导。

⚠ 同理，**`rtc@51` (hym8563) 也已移除**：本板网表里没有任何 RTC 芯片，
该节点是从厂商 BSP 抄来的，本板无对应硬件。

`&i2c_AO` 控制器本身保留（AO 域 I2C 引出到 CN3-69/71），但**不挂任何设备节点**。

### PWM 分配

Amlogic PWM 控制器**两两配对**（AB / CD / EF），每个控制器 2 个通道；
`pwms = <&pwm_AO_cd 1 1250 0>` 里的 `1` = D 通道。

| 用途 | 控制器+通道 | 引脚 | pinctrl group | 位置 |
|---|---|---|---|---|
| VDDCPU_A（A73 大核供电）| `&pwm_ab` **0**(A) | GPIOE_2 | `pwm_a_e_pins` | **核心板** |
| VDDCPU_B（A53 小核供电）| `&pwm_AO_cd` **1**(D) | GPIOE_1 | `pwm_ao_d_e_pins` | **核心板** |
| 32.768kHz（AP6256 WiFi 时钟）| `&pwm_ef` **0**(E) | GPIOX_16 | `pwm_e_pins` | 核心板 |
| **散热风扇** | `&pwm_AO_ab` **0**(A) | **GPIOAO_11** | `pwm_ao_a_pins` | 底板 |

⚠ **两个必须知道的约束**：

1. **`GPIOE_1` / `GPIOE_2` 是核心板（SoM）上的引脚**，底板网表/引脚表里
   查不到是**正常的** —— 网表只覆盖底板。
   查这类脚要拿核心板原理图。

2. **同一个 PWM 控制器无法给两个通道配不同引脚**。
   `drivers/pwm/pwm-meson.c` 不读 pinctrl，引脚复用由 pinctrl 驱动按控制器节点的
   `pinctrl-0` 统一应用，而它只能有一组。
   → 这就是风扇**没有**用原标注的 GPIOAO_6（`pwm_ao_c_6`，属 `pwm_AO_cd` 的 C 通道）
   的原因：`pwm_AO_cd` 的 D 通道已被 VDDCPU_B 占用。

### CPU OPP 表

本板**完全使用上游 mainline** 的 `meson-g12b-a311d.dtsi`，无任何覆写：

| 集群 | 核 | 档数 | 频率范围 | 顶档电压 |
|---|---|---|---|---|
| A73 大核 | cpu@100–103（4 核）| 11 | 1.000 – **2.208 GHz** | 1011 mV |
| A53 小核 | cpu@0/1（2 核）| 7 | 1.000 – **1.800 GHz** | 1001 mV |

供电余量：两个 regulator 的上限都是 1050 mV，顶档 1011 mV → 余量 39 mV。

> **厂商 BSP 里另有一张更激进的表**（`docs/vendor_dts/g12b_a311d_w400_drm_buildroot.dts:733-862`）：
> 13 + 15 档、0.5 MHz 起、A73 顶到 **2.4 GHz**，且有 500/667 MHz 低频档。
> **本板没有采用**，因为厂商顶档 **1040 mV**，距本板 regulator 上限
> （1050 mV）只剩 **10 mV** 余量。要换的话得先解决这个余量问题。

---

## 以太网

PHY = **U19 = YT8531H-CA**（裕太微 Motorcomm，新底板网表实测；Pin-to-Pin 兼容 RTL8211F）。

**RGMII IO 电压域 = 1.8V（`ETH_VDDIO`）**：由 **U19(YT8531H-CA) 内部 LDO 产生**，
从 U19.28 输出 `ETH_VDDIO`，供 RGMII/MDIO/strap 上拉，并经 CN3.34 送核心板作 MAC 侧
RGMII IO 电压参考（核心板 `VDDIO_X`=CN3.58 经 R3(0Ω, 贴) 接 `VDDIO_AO18`=1.8V，
同属 1.8V 域）。R115/R117(0Ω) 均 **BOM=no**，避免底板 3.3V 倒灌进 PHY 内部 1.8V LDO。
旧板 U23.28 接的是 `A_3V3`(3.3V)，**电压域已变，旧板延时结论不适用**。

`reg = <1>`（R79/PHYAD0 上拉 =1、R80/PHYAD1 下拉 =0、R81/PHYAD2 下拉 =0），
`phy-mode = "rgmii-id"`，**PHY 提供双向延时、MAC 侧不加延时**：

```dts
&ethmac {
    pinctrl-0 = <&eth_pins>, <&eth_rgmii_pins>;
    pinctrl-names = "default";
    status = "okay";
    phy-mode = "rgmii-id";
    phy-handle = <&external_phy>;
};

&ext_mdio {
    external_phy: ethernet-phy@1 {
        reg = <1>;
        max-speed = <1000>;
        motorcomm,led1-config = <0x2600>;  /* 黄灯：Act 闪烁 */
        motorcomm,led2-config = <0x0070>;  /* 绿灯：任意速率 Link 常亮 */
    };
};
```

驱动：mainline `CONFIG_MOTORCOMM_PHY`（`drivers/net/phy/motorcomm.c`），
MDIO 按 `PHY_ID_YT8531 = 0x4f51e91b` 用 `PHY_ID_MATCH_EXACT` 匹配，无需 `compatible`。
实测 `dmesg` 打印 `YT8531 Gigabit Ethernet`，
`/sys/bus/mdio_bus/devices/mdio_mux-0.0:01/phy_id = 0x4f51e91b`。

armbian `config/kernel/linux-meson64-edge.config` 是 `CONFIG_MOTORCOMM_PHY=m`。**模块形式够用**：phylib 在 MDIO 枚举到 PHY 时
按 ID 自动 `request_module()` 加载 `motorcomm.ko`，不需要 `modules-load.d`。

### ⚠⚠ RGMII 延时：PHY 双向延时，MAC 不加（新底板 1.8V 域）

新底板硬件 strap（按 `Add into BOM` 实测）：
- `R72`(4.7kΩ, 贴) 把 `PHY0_RXD0/RXDLY` 上拉到 `ETH_VDDIO`，`R76`(下拉) **不贴** → **RXDLY = 1**
- `R78`(4.7kΩ, 贴) 把 `PHY0_RXD1/TXDLY` 上拉到 `ETH_VDDIO`，`R68`(下拉) **不贴** → **TXDLY = 1**
- `R62` = 22Ω `RGMII_RX_CLK` 串联电阻（不是 strap）；`R70` = `PLLOFF` 下拉（不贴）

PHY 已由 strap 开启 TX/RX 双向延时，故 DTS 用 `phy-mode = "rgmii-id"`，
**不写 `amlogic,tx-delay-ns`、不写 `rx-internal-delay-ps`**（MAC 侧不再加延时，
避免与 PHY 叠加成双重 TX 延时）。

⚠ 旧板（3.3V 域、R70/R62 不贴）的 `phy-mode="rgmii"` + `amlogic,tx-delay-ns=<2>`
及「两端都不加延时」结论**不适用于新底板**，切勿按旧记录改回去。新板链路待真机验证。

### PHY LED（RJ45 两侧两盏灯）

**当前硬件接线正确，无需改板或飞线**；软件配置 `EXT_0xA00D = 0x2600`、`EXT_0xA00E = 0x0070` 不变。

YT8531 Datasheet Table 23~26（`LED_GENERAL_CFG` / `LED0~2_CFG`）**无软件极性位**，
极性规则写在 Motorcomm 官方参考设计 **YT8531(D)(P) Reference Design V1.3** 图纸注释中：
`"if the LED pin is pulled high, it will be an active low output. And if the LED pin is pulled low, it will be an active high output."`
即 **上拉 = 低有效，下拉 = 高有效**（上拉接 DVDD33）。

| 灯色 | 接线 | Strapping | 原厂规定极性 | 判定 |
|---|---|---|---|---|
| 黄灯 | `U19.33→R22(510Ω)→RJ1.14(Y+)`，`RJ1.13(Y-)=GND` | `R74` 4.7k 下拉 | 高有效 | 匹配（共阴，高电平亮） |
| 绿灯 | `U19.34→R32(510Ω)→RJ1.12(G-)`，`RJ1.11(G+)=VCC3.3V` | `R73` 4.7k 上拉 | 低有效 | 匹配（共阳，低电平亮） |

原厂参考设计限流示例 330Ω，本板 `R22`/`R32` 用 510Ω 更保守，安全。
⚠ 硬件红线：切勿改 `R73`/`R74` 上下拉方向，否则 `CFG_LDO[1:0]` 偏离 `2'b10`，`ETH_VDDIO` 电压域会错。

YT8531 的三个 LED 引脚与 `CFG_*` 复用（strap 只在上电瞬间采样，之后转为 LED 输出，
行为完全由 `LEDx_CFG` 寄存器 `EXT_0xA00C/0xA00D/0xA00E` 决定）：

| PHY 引脚 | 新底板接法 | 出厂默认（datasheet Table 7） |
|---|---|---|
| .32 = LED0/CFG_EXT | R69(4.7k) → GND，**没接灯** | 常亮 = **10M** link |
| .33 = LED1/CFG_LDO0 | R22(510Ω) → RJ1.14 → **黄灯** | 常亮 = **100M** link |
| .34 = LED2/CFG_LDO1 | R32(510Ω) → RJ1.12 → **绿灯** | 常亮 = **1000M** link |

CFG strap：`R73`(4.7k) 上拉 `LED2/CFG_LDO1` 到 3.3V、`R74`(4.7k) 下拉 `LED1/CFG_LDO0`
到 GND、`R75`（LED2 下拉）不贴、`R69` 下拉 `CFG_EXT` 到 GND。

新底板目标：**绿灯任意速率 Link 常亮、黄灯 Act 闪烁**。
按 `EXT_0xA00E (LED2_CFG) = 0x0070`（绿灯，bit4/5/6 = 10M/100M/1000M link_on）、
`EXT_0xA00D (LED1_CFG) = 0x2600`（黄灯，bit13/10/9 = act_blk_ind / txact / rxact）：

```dts
&ext_mdio {
    external_phy: ethernet-phy@1 {
        reg = <1>;
        max-speed = <1000>;
        reset-gpios = <&gpio GPIOZ_15 GPIO_ACTIVE_LOW>;
        reset-assert-us = <20000>;
        reset-deassert-us = <80000>;
        motorcomm,led1-config = <0x2600>;  /* LED1_CFG / 0xA00D：黄灯 Act 闪烁 */
        motorcomm,led2-config = <0x0070>;  /* LED2_CFG / 0xA00E：绿灯 Link 常亮 */
    };
};
```

位定义（datasheet Table 24/25/26，同 LED0 语义）：
bit13 `act_blk_ind` 有流量就闪、bit12/11 `fdx/hdx_on_en` 双工常亮、
bit10/9 `txact/rxact_blk_en` 活动闪烁、bit6/5/4 `gt/ht/bt_on_en` 速率常亮。
**这些位是"描述性"的** —— PHY 自己判断当前速率与收发活动，写一次即可，
不需要内核再参与。

⚠ **需要内核侧支持**：`led_hw_*` 回调上游 commit `a8abe8e210c1`（2025-10-26）才加，
6.18 没有、7.3 已自带。7.3 仍缺「按 DT 属性写 LEDx_CFG」的 `yt8531_led_config_init()`，
本仓库用 `patch/apply/meson64-7.3/0001-net-phy-motorcomm-YT8531-LED-config-DT.patch`
最小适配补上（只移植该函数，不重复已上游的回调）。6.18 线仍用
`patch/apply/meson64-6.18/0001-net-phy-motorcomm-backport-YT8531-LED-support.patch` 全套回补。

⚠ **为什么不用 upstream 的 LED classdev + netdev trigger**：
`of_phy_leds()` 在 `phy_probe()` 里跑，此时 `phydev->attached_dev` 还是 NULL，
而 `netdev_trig_activate()` 靠 `hw_control_get_device()` 拿到 netdev 才切到
硬件控制模式 —— 拿不到就整个跳过硬件路径，退回软件闪烁，而 `motorcomm`
没有 `led_brightness_set` 回调 → 什么都不会发生。
所以改成在 `config_init()` 里直接写寄存器（`phy_init_hw()` 里
`soft_reset` 先于 `config_init`，写进去的值不会被复位清掉 —— 同一机制下
RGMII 延时 `0xA003` 的写入已被 1Gbps 真机验证稳定 40s+）。

⚠ `motorcomm,led<N>-config` 是本仓库自定义属性（`motorcomm` 是上游已注册的
vendor prefix，`vendor-prefixes.yaml:1055`）。PHY 节点**故意不写 `compatible`**：
写了会匹配 `motorcomm,yt8xxx.yaml`（`unevaluatedProperties: false`），
未声明的属性会被 dt-schema 判 error；不写则只匹配 `ethernet-phy.yaml`
（顶层 `additionalProperties: true`），自定义属性放行。

---

## CI 说明

### dtb-check（`ubuntu-24.04`）

共 **11 道检查**（`dtb-check.yml`），每道都做过双向验证 ——
在正确代码上通过 + 在**真实坏产物**上报红：

| # | 检查 | 脚本 | 拦什么 |
|---|---|---|---|
| 1 | **两条发行线同步** | `check-branch-sync.py` | 改动只提交到一条分支 → 板级 DTS 静默漂移 |
| 2 | 两变体只差 FUSB340 那侧 | `check-variant-diff.py` | 变体间意外漂移（一边改了另一边忘改）|
| 3 | 恰好 include 一份 SoC dtsi | 内联 | 多份 SoC dtsi 被合并 → OPP 表污染 |
| 4 | `&label` 无悬空、label 不含 `-` | `check-dts-refs.py` | 删节点漏改引用；cpp 把 label 里的 `-` 当减号 |
| 5 | dtc 编译 | 内联 | dtc 退出码 + 产物非空 + **未过滤**的 stderr |
| 6 | 每个 CPU 的 OPP 表与上游一致 | `check-opp-tables.py` | CPU 指向错误的 OPP 表 |
| 7 | 每个 gpio-hog 都是内核认可的形式 | `check-gpio-hogs.py` | 内核完全不认的 hog 写法 |
| 8 | DTB 符合内核 device-tree schema | `check-dtschema.py` | 属性名写错 / 必填属性缺失 |
| 9 | armbian 的 CPU OPP patch 仍被禁用 | `check-opp-patch-disable.py` | 禁用机制静默失效 → 产物 OPP 表被污染 |
| 10 | 网表声明的 GPIO 均已配置 | `check-gpio-coverage.py` | 网表有电路但 DTS 漏配（如 GPIOA_13/PCIE_3V3）；DTS 出现未登记 GPIO |
| 11 | 上传 DTB 产物 | — | 便于下载后做二进制级复核 |

**护栏的设计原则**：期望值一律取自**上游**，不采信被测板级 DTS 自己的声明
（否则「板级把 CPU 指到错误的表」这类错误永远发现不了 —— 自洽但都是错的）。

流程：`Verify toolchain` → **两条线同步检查** → `Sparse-clone dts` → 其余检查 → 上传 DTB。

> ⚠ **`dtb-check.yml` 在两条分支上都会触发**（`push.branches` 含
> `main` 与 `gxlimg-full-mainline-uboot`）。
> 同步检查只在**被改的那条线**上跑才有意义 —— 以前只挂 main，
> gxlimg 改了 `dt/` 而 main 没同步就没人会发现。

> ⚠ **`paths` 过滤必须覆盖 `scripts/` 与 `patch/`。**
> 原来只有 `dt/**` 和 `.github/workflows/**` → 改这两个目录下的文件
> **不触发任何检查**（2026-10-22 的 `44d73fa` 就这样在零检查的情况下推上 main）。

#### 第 9 道：为什么 dtb-check 单独抓不到 OPP 污染

armbian/build 的 `patch/kernel/archive/meson64-*/` 下有
`board-odroidn2plus-Add-missing-CPU-opp.patch`，给上游
`meson-g12b-a311d.dtsi` 追加 4 个高频 OPP 档（顶 2.4GHz/1040mV）。
本板 regulator 上限 1050 mV → 顶档余量仅 **10 mV**。

它落在 patch 目录的 **common 层**，对**所有** meson64 板无条件生效
（同一 deb 里的 khadas-vim3.dtb 也是 9/13 档 —— 证据）。

**第 6 道抓不到它**：那一道编译的是「板级 DTS + **未打 patch 的**上游 dtsi」
→ 永远只有 7/11 档。armbian 的 patch 只存在于 armbian 的内核树里，
dtb-check 根本没碰过它 → 2026-10-21 的 Release 产物实测 9/13 档，
而 dtb-check 全程绿灯。

解法是两层：
- **第 9 道**（本 workflow）比对上游 armbian 的 patch 目录与我们的禁用文件，
  堵住三条静默失效的入口：上游改名 / 上游新增改 OPP 表的 patch /
  我们的 0 字节文件被误填内容。
- **产物级检查**（在 `kernel-build` 里，见下）比对的是**真的编出来的 dtb**，
  期望值取自**未打 patch 的上游**。这才是唯一能看见污染的那一层。

> ⚠ 第 7 道用的 dt-validate 会把**原始诊断**（`*.schema.txt` / `*.schema.json`）
> 一并上传为 artifact —— 便于独立复核「豁免根节点自研 compatible」这个判断
> 有没有掩盖别的问题。

### kernel-build（`ubuntu-24.04-arm`）

> `schedule`（每周一 06:00 UTC）只对默认分支 `main` 生效；
> `gxlimg-full-mainline-uboot` 需手动 `workflow_dispatch` 定期重建。

```
1. Install deps          只装 armbian 主机侧工具，交叉编译器交给 armbian toolchain
2. Cache armbian sources cache/sources
3. Clone armbian/build   幂等（cache 恢复后目录非空也能处理）
4. Inject board files    deploy-to-build.sh + 存在性校验
5. Build kernel          ./compile.sh <target> BOARD=halo-a311d BRANCH=edge
6. Collect artifacts     ⭐ 按 target 硬校验必需产物，缺了 exit 1
7. Verify DTB OPP        ⭐ 拿真的编出来的 dtb 比对**未打 patch 的上游**；不符则 exit 1
8. Upload artifacts      产物与 DTB
9. Publish Release       ⭐ 仅 target=build（唯一产出可刷镜像的 target）；缺镜像则 exit 1
```

**第 7 步为什么必须存在**：dtb-check 编译的是「板级 DTS + 未打 patch 的上游
dtsi」，看不见 armbian 的 patch 污染（详见上文「第 9 道」）。
只有拿**真的编出来的 dtb** 去比，才能发现产物 OPP 表被多加了档。
期望值取自 `gregkh/linux` 的 `linux-7.3.y` 分支（与 armbian 构建时
KERNELSOURCE 指的 kernel.org stable/linux.git 同源）。

> ⚠ **Release 的 tag 必须指向本次构建的 commit。**
> `gh release create` 在 tag 不存在时会让 GitHub 用**默认分支 HEAD** 建 tag
> → 本仓库默认分支是 main，mainline 线的 tag 就会指向 main 的 commit
> （10.22 实测两条线的 tag 全指向 main）。现在 workflow 自己用 API 管 tag，
> 期望 commit 取 `$GITHUB_SHA`。

> 步骤 7 在 `kernel`/`uboot`/`rootfs`/`firmware` 时会 skipped —— 那几个 target
> 不产 `.img`，发的 Release 也没意义，不是失败。

另有 `cron '0 6 * * 1'` 每周一增量重建。

> **别被绿灯骗了。** CI 里凡是「检查产物/条件是否存在」的地方都必须配 `exit 1`；
> 只写 `::error::` 等于没检查（它只生成注解，不影响退出码）。这条踩过两次。

**耗时是最快的健康信号**：

| 耗时 | 含义 |
|---|---|
| ~1~2 min | dts 没进内核（KERNELPATCHDIR 路径错），或本就是 firmware 这种只打包的 target |
| ~50 min | 内核真在编译 |

---

## 刷写与启动顺序（真机实测，必读）

板上有两个存储：**底板 TF 卡座 CARD1**（`&sd_emmc_b`，4bit）和**核心板 eMMC**
（`&sd_emmc_c`，8bit），两者都已 `status = "okay"`。但**能识别 ≠ 能启动**。

刷写前先确认设备名，别刷错盘：
```bash
lsblk
dmesg | grep -i mmc
```

```bash
# Release 附件带 tag 前缀，形如 <tag>-Armbian_...img.xz
ls -lh *Armbian_*.img.xz

# 流式解压刷到 TF 卡座（CARD1）
xz -dc *Armbian_*.img.xz | dd of=/dev/sdX bs=4M conv=fsync status=progress
# 流式解压刷到 eMMC
xz -dc *Armbian_*.img.xz | dd of=/dev/mmcblkX bs=4M conv=fsync status=progress
```
> 镜像由 CI 压成 `.img.xz` 发布（armbian `COMPRESS_OUTPUTIMAGE=xz`），
> 不必先解出 1.68 GiB 的裸 `.img`；balenaEtcher 也可直接选 `.img.xz` 刷。
> ⚠ **历史 Release（含 `v2026.10.24-libreelec-*`）仍是裸 `.img`**，
> 那些用原来的 `dd if=Armbian_*.img of=/dev/sdX ...` 刷即可，别套 `xz -dc`。

### G12B BootROM 顺序（U-Boot 官方 boot-flow.html，非推断）

默认 POC=1/1/1：**NAND/eMMC → SDCard → USB Device**。
eMMC 依次查 **user area → boot0 → boot1**，三处任一有有效 FIP 就从 eMMC 起，
**永远不会 fallback 到 SD**。SD 与 eMMC 都期望 FIP 在 **sector 1（512B 偏移）**。

顺序是 BootROM 硬编码，软件改不了。**要让 TF 卡成为第一顺位，只能让 eMMC 不可启动：
三处 FIP 全擦。** 擦空后每次上电都跳过 eMMC 直读 TF 卡，TF 卡就是唯一启动介质，
换卡即换系统。

判断起的是谁，看串口首行和后续：
```
POC:F;RCY:0;EMMC:0;READ:0          ← BootROM 命中 eMMC
eMMC boot @ 0
Load FIP HDR from eMMC ... part: 0
U-Boot 2015.01 (Sep 16 2022)        ← 厂商 Android u-boot
Linux version 4.9.113 (rpdzkj@90)   ← 厂商 Android 内核
root=/dev/mmcblk0p18                ← 根挂在 eMMC 的 system 分区
```
这是**刷 cainiao FIP 之前**的日志特征：看到这几行 = 起的是厂商 Android，
TF 卡镜像根本没被读，跟镜像好坏、烧录对错都无关。
现在 eMMC 里已是主线 U-Boot，首行仍是 `POC:F;EMMC:0;READ:0` +
`Load FIP HDR from eMMC`，但版本变成 `U-Boot 2026.01_armbian ... cainiao-cniot-core`。
（若同时出现 `mmcblk1: sd:... / mmcblk1: p1`，说明 TF 卡烧录成功、硬件正常。）

### 真机进展（2026-11-09）

| 事实 | 证据 |
|---|---|
| 厂商 Android 已移除 | 已把 cainiao 的 `fip-with-mainline-uboot.burn.img` 刷进 eMMC，串口跑的是 `U-Boot 2026.01_armbian ... cainiao-cniot-core` + `BL31 v1.3`，不再是 `U-Boot 2015.01` |
| DDR 正常 | `2D training succeed` / `DDR size: 2048MB` / cs0,cs1 DataBus test pass |
| **TF 卡仍起不来** | 菜鸟 U-Boot 只枚举 `mmc@ffe03000: 0, mmc@ffe07000: 1`，**缺 `ffe05000` = `&sd_emmc_b` = CARD1 卡座**（菜鸟板子无 SD 卡槽，其 dtb 里该节点 disabled）；`MMC Device 2 not found` 是证据 |
| `Card did not respond to voltage select! : -110` | **U-Boot 阶段**戳 SDIO 控制器报的，不是 BootROM 报的，别当「BootROM 读不了 SD」 |
| 以太网 `PHY auto negotiation TIMEOUT` | 菜鸟 dtb 的 RTL8211F 对不上本板 YT8531H-CA；本板 dts 已配对 |
| 本板 U-Boot 的 SD 检测**无需修改** | U-Boot 内嵌 dtb 是 VIM3 的（`BOOTCONFIG=khadas-vim3_defconfig`）：`&sd_emmc_b` okay、pinctrl 与本板 `&sd_emmc_b` 同组；`cd-gpios = <&gpio GPIOC_6 GPIO_ACTIVE_LOW>` 与本板 `CARD_EN_DET → CN2.49 → GPIOC_6`、4.7k 上拉、插卡短地（低有效）逐项一致 |
| ✅ **Armbian 从 TF 卡启动成功**（12:25） | `root@halo-a311d:~#`；`df -h` 显示 `/dev/mmcblk0p1` 30G 挂在 `/`；`fdisk -l` 里 `/dev/mmcblk1`（eMMC 28.83 GiB，带 boot0/boot1 各 4 MiB）**已无分区表**。⚠ Linux 编号与 U-Boot 相反：**`mmcblk0` = TF 卡、`mmcblk1` = eMMC** |

### ✅ 主方案（2026-11-09 真机跑通）：清 eMMC 三处 FIP，让 TF 卡接管

⚠ **不可逆，但不是砖**：三处擦空后若 TF 卡 FIP 起不来，BootROM 落到 USB Device
（实测 USB Burning Tool 能列出 `HUB2-4`），用 cainiao 的 `.burn.img` 可刷回。
厂商 Android 将彻底起不来 —— 本方案就是要这个结果。

TF 卡插**板载 CARD1**（不是 OTG 读卡器），上电在 `Hit any key to stop autoboot`
打断，进 U-Boot 命令行。**下面每一行单独发送、不带任何注释、等回显再发下一条**
（实测整块粘贴带中文注释会串行，导致某条命令静默不执行）：

```bash
mmc list
mmc dev 1 0
mmc erase 0 2000
mmc dev 1 1
mmc erase 0 2000
mmc dev 1 2
mmc erase 0 2000
mmc dev 1 0
mmc partconf 1 1 0 0
reset
```

⚠ **两个真机踩过的坑**：
1. **U-Boot 的数字按十六进制解析**。`mmc erase 0 8192` 实测输出
   `count 33170`（= 0x8192），实际擦 16.2 MiB 而非 4 MiB。boot 分区只有
   `Boot Capacity: 4 MiB ENH`，照搬会超范围 → 用 **`0 2000`**（0x2000 = 8192
   blocks = 4 MiB，也是 `Erase Group Size 512 KiB` 的整数倍）。
2. **用 `mmc dev 1 <part>` 明确切硬件分区**（`0`=user / `1`=boot0 / `2`=boot1），
   每步回显 `mmc1(part N) is current device` 可核对；**不要依赖 `mmc partconf`
   的副作用** —— 它只写 eMMC 的 PARTITION_CONFIG 寄存器，日志无法证明后续
   `erase` 落在哪个分区。最后 `partconf 1 1 0 0` 是复位 `BOOT_PARTITION_ENABLE`，不能省。

USB Burning Tool 会把 FIP **同时写进 user area 和 boot area** → 三处都有菜鸟 FIP，
**只擦一处没用**：实测只擦 user area 后 BootROM 从 `part: 0` 回退到 `part: 1`，
又从 boot0 起回菜鸟 U-Boot。三处全擦才会落到 SD。

在能跑的 Linux 里操作（root）的等价写法：
```bash
dd if=/dev/zero of=/dev/mmcblkX bs=1MiB count=4
echo 0 > /sys/block/mmcblkXboot0/force_ro
echo 0 > /sys/block/mmcblkXboot1/force_ro
dd if=/dev/zero of=/dev/mmcblkXboot0 bs=1MiB count=4
dd if=/dev/zero of=/dev/mmcblkXboot1 bs=1MiB count=4
```
`/dev/mmcblkX` 先 `lsblk` 核实。

⚠ **别用老命令**：`mmc dev 1 1 ; mmc erase 0 0x400` 那套是 Khadas VIM3 Nerves /
厂商 U-Boot 2015 的语法，在菜鸟 U-Boot 2026.01 上不适用，范围也不全。

### 三条已实测无效的路

（以下为刷 cainiao FIP 之前的实测，当时 eMMC 里还是厂商 Android u-boot。）

| 做法 | 结果 | 原因 |
|---|---|---|
| 直接插 TF 卡上电 | 起厂商 Android | BootROM 优先 eMMC，不 fallback 到 SD |
| 按住 SW2(EMMC_KEY) 上电 | `POC:F→D`、多出 `USB:0`，仍 `EMMC:0;READ:0` | 拉低 BOOT_5 只是把 **USB** 提到首位（强制 USB 烧录模式），不是切 SD |
| 读卡器 + TF 卡插 OTG 口 | 仍起厂商 Android | BootROM 的 USB 启动是 **USB Device 专有协议**（`1b8e:c003`，需 PC 主动推固件），不是 USB Host 读 Mass Storage |

**USB_Burning_Tool 报「解析烧录固件失败」是格式问题，不是镜像坏**：该工具只吃
Amlogic 打包固件（带 aml 分区描述/burn 配置），我们的 `.img` 是标准 MBR 磁盘镜像。
但工具能列出设备（`HUB2-4`）→ **USB Device 模式是通的**，可走 pyamlboot。

### 备选：只把主线 U-Boot FIP 刷进 eMMC（救援 / 只替换 bootloader 时用）

**这条路线不达成本板目标**（FIP 仍在 eMMC，BootROM 第一顺位不变），
只在「设备需要恢复出一个能用的 U-Boot」或「不想清空 eMMC」时用。
把 eMMC 里的 FIP 换成**主线 U-Boot FIP**：主线 U-Boot 自带以太网、
USB、eMMC 驱动，起来后自己会按 `boot_targets` 扫描找
`boot.scr`、extlinux、TFTP → U 盘、网络启动可用。

Amlogic USB Burning Tool 的 `.img` 是**专有固件格式，不是 disk image**，
所以直接喂我们的 `Armbian_*.img` 会报「解析烧录固件失败」。
把整套系统镜像重打包成线刷包不划算；只打包 FIP 就够：

```bash
# 1) 从 Release 的 linux-u-boot-*.deb 取出 u-boot.bin —— 它就是完整 FIP
dpkg-deb -x linux-u-boot-halo-a311d-current_*.deb uboot-deb
#    实际路径在 /usr/lib/linux-u-boot-halo-a311d-current_*/u-boot.bin

# 2) 打成最小线刷包（只含 FIP/DDR.USB，不含系统分区）
#    工具任选：7Ji/ampack（ampack pack <dir> <out.img>，自动识别分区文件）、
#             hzyitc/AmlImg、Amlogic 闭源 aml_image_v2_packer
#    格式可解包参考仓库 retro98boy/amlogic-devices 的 Release：
#            fip-with-mainline-uboot.bin / fip-with-mainline-uboot.burn.img
```

参考：[retro98boy/amlogic-devices / cainiao-cniot-core](https://github.com/retro98boy/amlogic-devices/blob/main/devices/cainiao-cniot-core/README.md)
（同 A311D、同款 BootROM 行为；**菜鸟板子自身无 SD 卡槽**，本板 CARD1 有 ——
这正是菜鸟 U-Boot 里 `&sd_emmc_b` 被 disabled 的原因）。

**也可用 dd 直接写**（在能跑的 Linux 里，root）：
```bash
dd if=fip-with-mainline-uboot.bin of=/dev/mmcblkX bs=512 seek=1
# 建议同时写 boot area：A311D 在 user area 找不到 FIP 后会查 boot0/boot1
echo 0 > /sys/block/mmcblkXboot0/force_ro
echo 0 > /sys/block/mmcblkXboot1/force_ro
dd if=fip-with-mainline-uboot.bin of=/dev/mmcblkXboot0 bs=512 seek=1
dd if=fip-with-mainline-uboot.bin of=/dev/mmcblkXboot1 bs=512 seek=1
```
⚠ 会覆盖 eMMC 上的 FIP，**不可逆**，恢复需 USB Burning Tool 重刷。
`/dev/mmcblkX` 先用 `lsblk` 核实，别写错盘。

仓库里现成的 FIP 原料：`fip-blob/halo-a311d/fip-vendor-mainline-uboot.bin`
（1,522,032 B，`@AML` 头，`gxlimg -e` 实测可完整解包）。

### 备选：USB 启动（不动 eMMC）

按住 SW2 上电使 POC 走 USB 首位，PC 端用 `pyamlboot` 的 `boot-g12.py`
（postmarketOS wiki 明确列 A311D 支持）或 Amlogic 的工具把 FIP 推进内存执行。
零风险，但要装工具、配 USB 线，且需要另做准备可用于 USB 加载的 FIP。

### FIP 位置（说明镜像本身没问题）

armbian `config/sources/families/include/meson64_common.inc:232`：
```bash
dd if=u-boot.bin of=$DEV bs=1 count=442 conv=fsync
dd if=u-boot.bin of=$DEV bs=512 skip=1 seek=1 conv=fsync
```
FIP 落在 **sector 1（512B 偏移）**，正是 U-Boot 文档要求的 SD/eMMC 位置。

---

## 已知限制

| 项 | 说明 |
|---|---|
| **MAIN_V1.2 新底板待真机实测（6 项）** | ① 风扇转向确认（DTS 已按 Q11 反相设 `PWM_POLARITY_INVERTED`）② BT `hci0`（GPIOAO_8）③ 1.8V RGMII 1G 链路 + PHY LED 灯色（`0x2600`/`0x0070`）④ SHT40 0x44 枚举（U41 国产替代料）⑤ WiFi SDIO 25MHz/提速（等长+包地+M.2）⑥ `pcie_3v3` 上电时序 + NVMe 一次枚举。已闭环勿再列：冷切换 `gpio read 66`、SD 卡 CD `GPIOC_6`、旧板 1G/BT/WiFi/SHT40。见「刷写与启动顺序」|
| `gpio read` 编号 | 真机正确值为 **66**（旧值 51 已作废）；`armbianEnv.txt` 可用 `althea_sel_num` 覆盖，不需重编 |
| 音频 | **完全不使用音频功能**。DTS 里 TDM/PDM/声卡相关节点（`&tdmif_a`、`&tdmin_a`、`&tdmout_a`、`&toddr_a~c` 等）全部不使能 |
| **散热风扇极性（已按电路反相，待上板确认转向）** | `FAN_PWM`(GPIOAO_11) → R127(100Ω) → Q11(2N7002 NMOS) → R125(100k 上拉) → R126(22Ω) → `PWM_OUT` → **CN7**(HC-1.25-3PWT)。周期 25 kHz（`40000` ns）；Q11 低边反相，DTS 已用 `pwms = <&pwm_AO_ab 0 40000 PWM_POLARITY_INVERTED>`：pwm-fan probe 默认 `MAX_PWM` → 物理 0% → Q11 截止 → 上拉 → 满速，`pwm1=0` 停转；若上板实测相反，去掉该 flag |
| **风扇温度联动未做** | SHT40（U41，实贴国产替代料、地址 0x44，装在 SoC 背面）已在 `&i2c3` 上启用，但**没接进 thermal-zones** —— 设阈值需要实测温度。待新底板实测温度后做 |
| 降频保护用默认值 | `cpu-thermal` 的 85/95/110°C 三档 + cooling-map 65%/72% 都是上游默认值，未按本板散热能力调整 |
| `clock-latency-ns` 缺失 | 上游 18 个 OPP 档里只有两个 1.0 GHz 各带 `= <50000>`，其余 16 档缺省 → 内核按全表最大值 50 µs 算。补齐需要**实测**电压切换时间 |
| U45 SHT40 | **硬件已删除**。网表上其 I2C 线单端悬空（无 SoC 端、无上拉），本就读不到，DTS 里也已移除 |

---

## 文档

> `docs/` 只保留仍适用的资料；MAIN_V1.2 现行配置以本 README、`dt/*.dts` 与
> `scripts/check-gpio-coverage.py`（网表 GPIO 清单）为准。
> V0.3/V1.0 历史文档已于 2026-12-24 删除，需要时从 git 历史（该日期之前的提交）查。

| 文件 | 内容 |
|---|---|
| [docs/YT8531H-CA_LED与寄存器配置指南.html](docs/YT8531H-CA_LED与寄存器配置指南.html) | YT8531H-CA 可复用技术路径：画板 strapping 与 LED 极性决策、LED 位域/预设、复位时序、phytool 实操 |
| [docs/冷切换使用说明.md](docs/冷切换使用说明.md) | PCIe/USB3.0 冷切换：跳线、boot.cmd 链路、gpio 编号推导、排错 |
| [docs/串口连接方法.md](docs/串口连接方法.md) | 调试串口 COM22（CH343，115200 8N1）连接与收发注意事项 |
| `docs/vendor_dts/` | 厂商 DTS 原文（`pro-a311d.dts` 等）|
| `docs/vim3/` | VIM3 参考 DTS |
