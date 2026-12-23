# MAIN_V1.0 — A311D GPIO 与外设对应关系表

> ⚠ **历史文档（MAIN_V1.0，415 元件）**：当前板本为 **MAIN_V1.2（354 元件）**，
> 以 `dt/*.dts`、`README.md` 与 `scripts/check-gpio-coverage.py` 中的网表清单为准。
> 下表仅作 V1.0 变更对照，不得直接照抄到现行 DTS。
> 数据来源：MAIN_V1.0 全工程网表实测（415 元件 / 335 网络 / 11 页，
> `netlist-dump/nl_parsed_full.json`）。连接器引脚记法 `CN2-62` = CN2 连接器第 62 脚。
> SoC：Amlogic A311D（核心板经 BTB 连接器接入，本表「CN 侧」即 BTB 引脚）。
> 说明：网络名 = A311D GPIO 引脚名；网络另一端 = 底板侧连接元件。

## 分类约定
- **CN1/CN2/CN3** = 核心板 BTB 连接器（连 A311D 核心板）
- **FPC1/FPC2** = 软排线连接器（连子板：风扇/屏等）
- **Uxx** = 底板板载 IC（挂在 GPIO 上的外设）
- **Rxx** = 电阻（上拉 / 串联 / 0Ω）

---

## 1. GPIOA 组（→ 核心板 BTB）

| A311D GPIO | 底板连接 | 备注 |
|------------|----------|------|
| GPIOA_0  | CN2-30, R77.1(4.7k 上拉 A_3V3), R81(0Ω)→U23.50 | PHY strap |
| GPIOA_1  | CN2-32, R78(4.7k 上拉), R80(0Ω)→U23.54 | PHY strap |
| GPIOA_2  | CN2-36, R74(4.7k 上拉)+R76(4.7k 下拉) 分压, R75(0Ω)→U22.6 `PCIE_EN` | **FUSB340 SEL/PCIE_EN**（strap） |
| GPIOA_3  | CN2-38, FPC2.3 | 屏 RST |
| GPIOA_4  | CN2-40, FPC2.4 | 屏 RS/DC |
| GPIOA_6  | CN2-44 | 引出 |
| GPIOA_7  | CN2-46 | 引出 |
| GPIOA_8  | CN2-48 | 引出 |
| GPIOA_9  | CN2-50 | 引出 |
| GPIOA_10 | CN2-52 | 引出 |
| GPIOA_11 | CN2-54 | 引出 |
| GPIOA_12 | CN2-56 | 引出 |
| **GPIOA_13**（V1.2） | CN2-58, R94(10k 下拉 GND, 贴) / R4(10k 上拉 VCC3.3V, BOM=no), Q10.1(DTC143ZM **NPN**) → Q9(WPM1481-6-HXY P-MOS) | **PCIE_3V3 电源使能**（高有效 → Q10 拉低 Q9 栅极 → 3.3V 送 M.2；DTS `regulator-pcie-3v3`） |

> GPIOA_5 在底板网表中未出现：`BT_WAKE_HOST_3V3`(CN2-42) 走 U33(1N5819) 二极管
> （AP6256 pin7 `BT_HOST_WAKE`），属核心板侧布线。

## 2. GPIOC 组

| A311D GPIO | 底板连接 | 备注 |
|------------|----------|------|
| GPIOC_7 | CN2-28, R79(4.7k 下拉 GND), R82(0Ω)→U23.52 | PHY strap；厂商 BSP 用作 PCIe CLKREQ# |

## 3. GPIOH 组（→ 核心板 BTB + FPC）

| A311D GPIO | 底板连接 | 备注 |
|------------|----------|------|
| GPIOH_4 | CN2-10, FPC2.5 | 屏 MOSI（SPI1） |
| GPIOH_5 | CN2-12 | ⚠ V1.0 FPC2 座**无此脚连接**，仅引出 |
| GPIOH_6 | CN2-14, FPC2.8 | 屏 CS (SS0) |
| GPIOH_7 | CN2-16, FPC2.6 | 屏 SCLK |
| GPIOH_8 | CN2-18, R12.2, R135.1 | 屏背光 EN（Q14 PNP 高边，R135 1kΩ） |

## 4. GPIOAO 组（→ 核心板 BTB / 底板 IC）

| A311D GPIO | 底板连接 | 备注 |
|------------|----------|------|
| GPIOAO_6 | CN3-45 | 引出 |

> ⚠ V1.0 网络名变更：`GPIOAO_10` / `GPIOAO_5` / `GPIOAO_11` 三个旧网络名
> 已改名为 `SYS_LED_B`(CN3-37) / `IR_IN`(CN3-75) / `FAN_PWM`(CN3-79)，
> SoC 侧引脚不变，底板侧各加了驱动电路（LED4 经 Q8、IR 经 U32、风扇经 Q13+FPC1）。

## 5. GPIOX 组（→ AP6256 WiFi/BT 模块）

| A311D GPIO | 底板连接 | 备注 |
|------------|----------|------|
| GPIOX_6 | CN3-40, U34.12 | AP6256 `WL_REG_ON`（DTS sdio_pwrseq reset） |
| GPIOX_7 | CN3-42, U34.13 | AP6256 功能脚 |
| GPIOX_19 | CN3-38, U34.6 | AP6256 功能脚 |

---

## 汇总（按底板连接类型归并）

| 连接类型 | 位号 | 对应 GPIO |
|----------|------|-----------|
| 核心板 BTB（CN2/CN3） | CN2-10~56, CN2-28/30/32/36/38/40, CN3-38/40/42/45 | GPIOH_4~8, GPIOC_7, GPIOA_0~12, GPIOX_6/7/19, GPIOAO_6 |
| 软排线（FPC2 屏座） | FPC2.3/4/5/6/8 | GPIOA_3/4, GPIOH_4/6/7 |
| 板载 IC（U34 AP6256） | U34.6/12/13 | GPIOX_19/6/7 |

## 待补项
- 各 GPIO 的实际**功能方向**（输入/输出、中断、复用功能）——网表只给连接，不给功能。
- GPIOAO_10/5/11 的底板驱动电路细节见 `MAIN_V1.0_变更说明.md` §2。
