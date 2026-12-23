# MAIN_V1.0 — A311D GPIO ↔ 外设对应（DTS 适配用）

> ⚠ **历史文档（MAIN_V1.0，415 元件）**：当前板本为 **MAIN_V1.2（354 元件）**，
> 以 `dt/*.dts`、`README.md` 与 `scripts/check-gpio-coverage.py` 中的网表清单为准。
> 下表仅作 V1.0 变更对照，不得直接照抄到现行 DTS。
> SoC：Amlogic A311D
> 数据来源：MAIN_V1.0 全工程网表实测（415 元件，`netlist-dump/nl_parsed_full.json`）
> 用途：写/改 device tree 时查 GPIO 归属与外设连接

## DTS 使用要点
- **AO 域**（`GPIOAO_*`）→ phandle 用 `&gpio_ao`
- **EE 域**（其余 `GPIOA/GPIOC/GPIOH/GPIOX/...`）→ phandle 用 `&gpio`
- pin 名沿用 Amlogic 方案，直接写 `GPIOA_0` / `GPIOH_8` / `GPIOX_19` / `GPIOAO_11`
- 标准写法：`gpios = <&gpio GPIOX_19 GPIO_ACTIVE_HIGH>;`（有效电平按外设定）
- 本表只给**硬件连接**；`GPIO_ACTIVE_*`、`input-enable` / `output-high` / `bias-pull-up` 等按外设需求在节点里填
- `GPIOA_5` 在底板网表中未出现，但**主人 2026-11-10 确认**：`BT_WAKE_HOST_3V3` → CN2-42 → GPIOA_5
  （AP6256 pin7 `BT_HOST_WAKE` 经 U33/1N5819 二极管到该脚，模块→HOST 方向）。
  即该脚在**核心板侧**布线，底板网表看不到。可按需用作 `host-wakeup-gpios`（先确认二极管极性）。
- ⚠ V1.0 的 `GPIOAO_10/5/11` 网络名已改为 `SYS_LED_B`/`IR_IN`/`FAN_PWM`（CN3-37/75/79），
  SoC 引脚不变，DTS 继续按 GPIOAO_10/5/11 写。

---

## 一、EE 域 — `&gpio`

### GPIOA 组（→ 核心板 BTB）
| A311D GPIO | DTS 引用 | 底板连接 | 备注 |
|------------|----------|----------|------|
| GPIOA_0  | `&gpio GPIOA_0`  | CN2-30, R77(4.7k 上拉), R81(0Ω)→U23.50 | PHY strap；厂商 BSP 用作 PCIe PERST# |
| GPIOA_1  | `&gpio GPIOA_1`  | CN2-32, R78(4.7k 上拉), R80(0Ω)→U23.54 | PHY strap；厂商 BSP 用作 PCIe PEWAKE |
| GPIOA_2  | `&gpio GPIOA_2`  | CN2-36, R74 上拉+R76 下拉分压, R75(0Ω)→U22.6 | **FUSB340 SEL/PCIE_EN**（strap） |
| GPIOA_3  | `&gpio GPIOA_3`  | CN2-38, FPC2.3 | 屏 RST |
| GPIOA_4  | `&gpio GPIOA_4`  | CN2-40, FPC2.4 | 屏 RS/DC |
| GPIOA_6  | `&gpio GPIOA_6`  | CN2-44 | 引出 |
| GPIOA_7  | `&gpio GPIOA_7`  | CN2-46 | 引出 |
| GPIOA_8  | `&gpio GPIOA_8`  | CN2-48 | 引出 |
| GPIOA_9  | `&gpio GPIOA_9`  | CN2-50 | 引出 |
| GPIOA_10 | `&gpio GPIOA_10` | CN2-52 | 引出 |
| GPIOA_11 | `&gpio GPIOA_11` | CN2-54 | 引出 |
| GPIOA_12 | `&gpio GPIOA_12` | CN2-56 | 引出 |
| **GPIOA_13**（V1.2） | `&gpio GPIOA_13 GPIO_ACTIVE_HIGH` | CN2-58, R94(10k 下拉, 贴)/R4(10k 上拉, BOM=no), Q10(NPN)→Q9(P-MOS) | **PCIE_3V3 电源使能**：PCIe 变体 `regulator-pcie-3v3` 拉高；USB3.0 变体 disabled，靠 R94 默认关断 |

### GPIOC 组（→ 核心板 BTB）
| A311D GPIO | DTS 引用 | 底板连接 | 备注 |
|------------|----------|----------|------|
| GPIOC_7  | `&gpio GPIOC_7`  | CN2-28, R79(4.7k 下拉), R82(0Ω)→U23.52 | PHY strap；厂商 BSP 用作 PCIe CLKREQ# |

### GPIOH 组（→ 核心板 BTB + FPC）
| A311D GPIO | DTS 引用 | 底板连接 | 备注 |
|------------|----------|----------|------|
| GPIOH_4  | `&gpio GPIOH_4`  | CN2-10, FPC2.5 | 屏 MOSI（SPI1） |
| GPIOH_5  | `&gpio GPIOH_5`  | CN2-12 | ⚠ 仅引出，FPC2 无连接 |
| GPIOH_6  | `&gpio GPIOH_6`  | CN2-14, FPC2.8 | 屏 CS (SS0) |
| GPIOH_7  | `&gpio GPIOH_7`  | CN2-16, FPC2.6 | 屏 SCLK |
| GPIOH_8  | `&gpio GPIOH_8`  | CN2-18, R12, R135.1 | 屏背光 EN（Q14 PNP 高边） |

### GPIOX 组（→ AP6256 WiFi/BT）
| A311D GPIO | DTS 引用 | 底板连接 | 备注 |
|------------|----------|----------|------|
| GPIOX_6  | `&gpio GPIOX_6`  | CN3-40, U34.12 | AP6256 `WL_REG_ON`（sdio_pwrseq reset） |
| GPIOX_7  | `&gpio GPIOX_7`  | CN3-42, U34.13 | AP6256 功能脚 |
| GPIOX_19 | `&gpio GPIOX_19` | CN3-38, U34.6  | AP6256 功能脚 |

---

## 二、AO 域 — `&gpio_ao`

### GPIOAO 组（→ 核心板 BTB / 底板 IC）
| A311D GPIO | DTS 引用 | 底板连接 | 备注 |
|------------|----------|----------|------|
| GPIOAO_6  | `&gpio_ao GPIOAO_6`  | CN3-45 | 引出 |
| GPIOAO_10 | `&gpio_ao GPIOAO_10` | `SYS_LED_B`(CN3-37) → R29(0Ω)/R30(100Ω) → Q6(NMOS) → LED3(蓝灯) | 运行灯，`ACTIVE_HIGH` |
| GPIOAO_5  | `&gpio_ao GPIOAO_5`  | `IR_IN`(CN3-75) → R114(100Ω) → U39 IR 接收 | `ACTIVE_LOW` |
| GPIOAO_11 | `&gpio_ao GPIOAO_11` | `FAN_PWM`(CN3-79) → R127(100Ω) → Q11(2N7002) → R125/R126 → CN7 | 风扇 PWM，`&pwm_AO_ab` 0(A) |

> AO 域 GPIO 在系统休眠时仍保持，适合做唤醒/电源相关管教；若这些脚用于 PMIC/电源使能，优先放 ao 域节点。

---

## 三、按底板连接类型归并（DTS 写节点时参考）

| 连接类型 | 位号 | 对应 GPIO（DTS） |
|----------|------|------------------|
| 核心板 BTB（CN2/CN3） | CN2-10~56, CN2-28/30/32/36/38/40, CN3-37/38/40/42/45/75/79 | `&gpio` GPIOH_4~8 / GPIOC_7 / GPIOA_0~12 / GPIOX_6/7/19；`&gpio_ao` GPIOAO_5/6/10/11 |
| 软排线（FPC2 屏座） | FPC2.3/4/5/6/8 | `&gpio` GPIOA_3/4、GPIOH_4/6/7 |
| 板载 IC（U34 AP6256） | U34.6/12/13 | `&gpio` GPIOX_19/6/7 |

---

## 四、待确认
- 各 GPIO 的实际**功能方向**（输入/输出、中断、复用功能）——网表只给连接，不给功能，需对照原理图标注或询问。
- GPIOA_0/1、GPIOC_7 同时接 PHY strap（U23）与厂商 BSP 的 PCIe 功能，两者如何共存需对照核心板原理图确认。
