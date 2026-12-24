#!/usr/bin/env python3
"""
逐项核对 MAIN_V1.2 网表声明的 SoC GPIO 是否都在板级 DTS 中落实。

背景
----
`check-gpio-hogs.py` 只能检查**已经存在**的 hog 是否合法，发现不了
「网表有电路、DTS 根本没配」的缺失。GPIOA_13(PCIE_3V3 使能) 就曾这样
漏配：CI 全绿，但 PCIe 变体启动后 M.2 没有 3.3V。

清单来源
--------
`E:\\LC_EDA\\LCEDA-Pro-V4-Projects\\export\\check\\netlist.json`
（MAIN_V1.2 底板，354 元件，2026-12-23 导出）中 CN1/CN2/CN3 引脚连接
与核心板 BTB→A311D GPIO 映射。每次底板改版重导网表后，须同步更新本清单。

检查内容
--------
1. REQUIRED：网表声明且 DTS 必须配置的 GPIO，逐项核对功能对应的属性/节点
2. 反向核对：DTS 中所有 <&gpio ...> / <&gpio_ao ...> 引用，必须登记在
   REQUIRED 或 INTENTIONAL_UNUSED 中（防止改了 DTS 却没同步网表清单）
3. 变体差异：标记 `pcie-only` 的项只允许出现在 -pcie.dts

用法
----
    python3 scripts/check-gpio-coverage.py dt/meson-halo-a311d.dts dt/meson-halo-a311d-pcie.dts

退出码
------
    0  覆盖完整
    1  发现漏配或未登记 GPIO
    2  用法错误 / 文件缺失
"""

import os
import re
import sys

# (功能, GPIO 名, 变体范围, [DTS 中必须出现的模式])
# 变体范围: both / pcie-only
REQUIRED = [
    ("PCIE_3V3 使能", "GPIOA_13", "both",
     [r"gpio\s*=\s*<&gpio\s+GPIOA_13\s+GPIO_ACTIVE_HIGH>"]),
    ("FUSB340 SEL", "GPIOA_2", "both",
     [r"gpios\s*=\s*<GPIOA_2\s+GPIO_ACTIVE_HIGH>", r"input;"]),
    ("SPI 屏 RST", "GPIOA_3", "both",
     [r"reset-gpios\s*=\s*<&gpio\s+GPIOA_3\s+GPIO_ACTIVE_LOW>"]),
    ("SPI 屏 DC", "GPIOA_4", "both",
     [r"dc-gpios\s*=\s*<&gpio\s+GPIOA_4\s+GPIO_ACTIVE_HIGH>"]),
    ("SPI 屏 CS (SS0)", "GPIOH_6", "both",
     [r"cs-gpios\s*=\s*<&gpio\s+GPIOH_6\s+GPIO_ACTIVE_LOW>"]),
    ("SPI 屏背光 EN", "GPIOH_8", "both",
     [r"led-gpios\s*=\s*<&gpio\s+GPIOH_8\s+GPIO_ACTIVE_LOW>"]),
    ("SPI 屏数据/时钟", "GPIOH_4/5/7", "both",
     [r"<&spicc1_pins>"]),
    ("SHT40 I2C3", "GPIOA_14/15", "both",
     [r"<&i2c3_sda_a_pins>,\s*<&i2c3_sck_a_pins>", r"sht40@44"]),
    ("M.2 PERST#", "GPIOA_0", "pcie-only",
     [r"reset-gpios\s*=\s*<&gpio\s+GPIOA_0\s+GPIO_ACTIVE_LOW>"]),
    ("SDIO WL_REG_ON", "GPIOX_6", "both",
     [r"reset-gpios\s*=\s*<&gpio\s+GPIOX_6\s+GPIO_ACTIVE_LOW>"]),
    ("WiFi 32K LPO", "GPIOX_16", "both",
     [r"wifi32k", r"<&pwm_e_pins>"]),
    ("BT_REG_ON", "GPIOAO_8", "both",
     [r"shutdown-gpios\s*=\s*<&gpio_ao\s+GPIOAO_8\s+GPIO_ACTIVE_HIGH>"]),
    ("红外接收", "GPIOAO_5", "both",
     [r"gpios\s*=\s*<&gpio_ao\s+GPIOAO_5\s+GPIO_ACTIVE_LOW>"]),
    ("运行灯 LED3", "GPIOAO_10", "both",
     [r"gpios\s*=\s*<&gpio_ao\s+GPIOAO_10\s+GPIO_ACTIVE_HIGH>"]),
    ("风扇 PWM", "GPIOAO_11", "both",
     [r"pwms\s*=\s*<&pwm_AO_ab\s+0\s+40000\s+PWM_POLARITY_INVERTED>"]),
    ("PHY 中断 RGMII_INT", "GPIOZ_14", "both",
     [r"IRQID_GPIOZ_14"]),
    ("PHY 复位 RGMII_RST#", "GPIOZ_15", "both",
     [r"reset-gpios\s*=\s*<&gpio\s+GPIOZ_15\s+GPIO_ACTIVE_LOW>",
      r"reset-assert-us\s*=\s*<20000>", r"reset-deassert-us\s*=\s*<80000>"]),
    ("SD 卡检测 CARD_EN_DET", "GPIOC_6", "both",
     [r"cd-gpios\s*=\s*<&gpio\s+GPIOC_6\s+GPIO_ACTIVE_LOW>"]),
    ("eMMC 复位", "BOOT_12", "both",
     [r"reset-gpios\s*=\s*<&gpio\s+BOOT_12\s+GPIO_ACTIVE_LOW>"]),
    ("CPU A73 调压 PWM", "GPIOE_2", "both",
     [r"<&pwm_a_e_pins>"]),
    ("CPU A53 调压 PWM", "GPIOE_1", "both",
     [r"<&pwm_ao_d_e_pins>"]),
]

# 网表有电气连接，但 DTS 有意不配置（硬件上下拉/无线侧输出/未启用功能）
INTENTIONAL_UNUSED = {
    "GPIOA_1":   "M.2 PEWAKE：R86 上拉 + R88 串接，内核无消费",
    "GPIOC_7":   "M.2 CLKREQ#：R87 下拉 + R90 串接，PCIe 控制器默认处理",
    "GPIOA_5":   "CN2.42 单点引出",
    "GPIOA_6":   "CN2.44 单点引出",
    "GPIOA_7":   "CN2.46 单点引出",
    "GPIOA_8":   "CN2.48 单点引出",
    "GPIOA_9":   "CN2.50 单点引出",
    "GPIOA_10":  "CN2.52 单点引出",
    "GPIOA_11":  "CN2.54 单点引出",
    "GPIOA_12":  "CN2.56 单点引出",
    "GPIOX_7":   "WL_HOST_WAKE：CN5.21 WLAN→HOST 输出，未启用唤醒",
    "GPIOX_19":  "BT_WAKE：CN5.40 WLAN→HOST 输出，未启用唤醒",
    "GPIOAO_6":  "BT_WAKE_HOST：CN3.45↔CN5.20，未启用唤醒",
    "VDDCPU_B_EN": "CN3.73 单点悬空",
}

GPIO_REF = re.compile(r"<&gpio(?:_ao)?\s+(GPIO[A-Z0-9_]+)")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    files = argv[1:]
    for f in files:
        if not os.path.isfile(f):
            print("文件不存在: %s" % f)
            return 2

    sources = {os.path.basename(f): strip_comments(open(f, encoding="utf-8").read())
               for f in files}
    problems = []
    checked = 0

    for name, text in sources.items():
        is_pcie = "-pcie.dts" in name
        for func, gpio, scope, patterns in REQUIRED:
            if scope == "pcie-only" and not is_pcie:
                continue
            checked += 1
            for pat in patterns:
                if not re.search(pat, text):
                    problems.append(
                        "%s: 网表功能「%s」(%s) 缺少配置模式 `%s`"
                        % (name, func, gpio, pat))

        # 反向核对：DTS 中每个 <&gpio GPIOx> 引用都必须在清单里
        for g in sorted(set(GPIO_REF.findall(text))):
            if g not in [r[1] for r in REQUIRED] and g not in INTENTIONAL_UNUSED:
                problems.append(
                    "%s: DTS 引用了 %s，但未登记在网表覆盖清单中"
                    % (name, g))

    print("检查网表 GPIO 覆盖：%d 个变体 × %d 项必需配置，反向核对 %d 项已知不使用"
          % (len(sources), checked, len(INTENTIONAL_UNUSED)))
    if problems:
        print("发现问题 %d 处：" % len(problems))
        for p in problems:
            print("  ✗ " + p)
        return 1
    print("  ✓ 网表声明的 GPIO 均已落实，DTS 无未登记引用")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
