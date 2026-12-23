# MAIN_V1.0 变更说明（相对 V0.3）

> ⚠ **历史文档（MAIN_V1.0，415 元件）**：当前板本为 **MAIN_V1.2（354 元件）**，
> 以 `dt/*.dts`、`README.md` 与 `scripts/check-gpio-coverage.py` 中的网表清单为准。
> 下表仅作 V1.0 变更对照，不得直接照抄到现行 DTS。
> 依据：立创 EDA Pro `RP_A311D` 工程 MAIN_V1.0 原理图网表实测（415 元件 / 335 网络 /
> 11 页），与仓库 `netlist-dump/nl_parsed_v0.3_495c.json`（V0.3，495 元件 / 391 网络 /
> 13 页）逐组件比对。导出方法见 `netlist-dump/netlist_v1.0_raw.json`。
> 提交：`2cbd304`（2026-12-08）。

## 1. 硬件变化（V0.3 → V1.0）

### 删除

| 项 | 说明 |
|---|---|
| U43 / U44（HT8101DRDZ） | 两颗 D 类音频功放整颗砍掉，音频输出功能不存在 |
| HDMI-A 座（旧 HDMI1） | hdmi 页只剩电平转换链（Q5/Q6/Q7 MS3134）+ ESD（U12~U15 RCLAMP0522P）+ U16 1N5819，TMDS 走 FPC 出板 |
| U36 / U37（ESD73034D / RCLAMP0522P 旧位号） | USB/HDMI ESD 旧位号，职能由 U30/U31 接替 |
| U42（第一颗 SHT40） | 换位号到 U35（debug 页），总线/地址不变，见 §2 |
| U45（第二颗 SHT40） | V0.3 时信号线就单端悬空，V1.0 连器件一并删除 |
| RTC | V0.3 起就没有 RTC 芯片，V1.0 确认无 |
| FPC3（30P 触控座） | 屏接口换成 FPC2（8P 翻盖座） |
| FPC5、H1~H8 安装孔 | 移除 |
| L7~L11（磁珠/电感） | 移除 |
| SW5 | 换位号 SW1 |
| C187~C213 组、D9/D10（旧 ESD 位号） | 清理 |

### 新增

| 项 | 说明 |
|---|---|
| FPC1（8P 抽屉座） | 散热风扇接口：PWM_OUT ×2 + VCC5V ×3 + GND ×2 |
| D5（HPESDNC2FD5VBS） | USB ESD，与 D3（hdmi 页）同料号 |
| SW1（TSA020B3440A02） | 按键 |
| R20~R25 | CSI/DSI 差分对串阻组（100Ω×6 + 10kΩ + 0Ω） |
| C127 / C128 / C180 / C181 | 去耦补件 |

### 保留且未变

- **WiFi/BT 前端**：U34 AP6256（44pin，Manufacturer Part 字段为空，注意集合比对会漏）、
  U33 1N5819、X3 37.4MHz 晶振 —— sdio 链路不动。
- **电源树**：U1 NB680GD（PD 前端）、U2/U3/U4 LDO、Q1~Q7 —— power 页主体未动。
- **FUSB340**（U22）：SEL/PCIE_EN 仍接 GPIOA_2（R75），冷切换机制不变。

## 2. 引脚映射核验结论（设备树相关）

| 功能 | V0.3 结论 | V1.0 实测 | 设备树动作 |
|---|---|---|---|
| 运行灯 LED4 | GPIOAO_10 | 不变。链路改为 GPIOAO_10 → CN3-37 → R102(0Ω) → `SYS_LED_B` → R103(100Ω) → Q8 → LED4 | 不动 |
| 红外接收 | GPIOAO_5 | 不变。U32 输出 → R109(100Ω) → CN3-75 `IR_IN` | 不动 |
| 散热风扇 PWM | GPIOAO_11 | 不变。CN3-79 `FAN_PWM` → R132(100Ω) → Q13(2N7002) 低边 → R131(22Ω) → FPC1 | 注释更新（驱动电路已贴） |
| SHT40 | U42 @ `TOUCH_I2C` / i2c3 / 0x44 | **换位号 U35**（debug 页），总线 i2c3、地址 0x44（ADDR 接地）不变；上拉 R128/R129 4.7kΩ | 节点 label 改名，引脚不动 |
| 屏接口 | FPC3，GPIOH_4~7 | **FPC2（8P）无 MISO 脚**：MOSI=GPIOH_4、SCLK=GPIOH_7、CS=GPIOH_6 保留；GPIOH_5 仅引出 CN2-12 | 屏只写不读，节点不动 |
| 背光 | Q15 PNP + R165 | **Q14 MMBT3906 PNP + R135(1kΩ)**，GPIOH_8 不变 | 注释更新 |
| 第二颗 SHT40 / RTC | 已移除 | 器件已删 | 无需处理 |

⚠ 易错点：V1.0 把 CN3-37/75/79 的网络名改成了 `SYS_LED_B` / `IR_IN` / `FAN_PWM`，
和旧文档里的 `SYS_LED` / `IR_IN`（旧名）撞脸。SoC 侧引脚没变，别被新名字带偏去改 DTS。

## 3. 仓库改动清单（提交 2cbd304）

- `netlist-dump/nl_parsed_full.json` ← V1.0 网表（415 元件 / 335 网络）
- `netlist-dump/netlist_v1.0_raw.json` ← 原始导出留痕
- `netlist-dump/nl_parsed_v0.3_495c.json` ← 旧版归档（原 nl_parsed_old.json）
- `dt/meson-halo-a311d.dts` / `-pcie.dts`：model 串、注释同步；`sht40_ee` → `sht40_u35`
- `README.md`：引脚表、已知限制、FAQ 按 V1.0 修正

## 4. 文档同步时额外发现（2026-12-08）

1. **PHY 位号漂移**：V1.0 以太网 PHY = **U17**（V0.3 是 U23；U23 让给 M.2 连接器
   APCI0107-P001A）。README 与 DTS 注释已修正。GPIOA_0/1、GPIOC_7 的 0Ω strap
   电阻在 V1.0 落点是 U23 的 M.2 连接器引脚（50/54/52），不再是 PHY。
2. **USB Hub 位号**：SL6341D = U24（V0.3 为 U31）；M.2 = U23（V0.3 为 U29）。
3. **CS/SCLK 旧文档写反**：V0.3 的 DTS适配要求 §1/§7 写 CS=GPIOH_7/SCLK=GPIOH_6，
   与厂商 w400 显示 DTS（`cs-gpios = GPIOH_6`）及现 DTS 相反。V1.0 已按厂商 DTS 更正：
   **CS=GPIOH_6（FPC2.8）、SCLK=GPIOH_7（FPC2.6）**。
4. **MT9700 语境变化**：V1.0 的 MT9700 = U25/U26/U27 三颗功率分配开关
   （VBUS_1/VBUS_2/5V_OTG），EN 全部上拉常开；V0.3 文档里「GPIOAO_11 控制 MT9700 EN」
   的讨论作废——该脚 V1.0 复用为风扇 PWM。

## 5. 遗留项

1. **风扇 thermal-zones 联动未做** —— 电路已通，阈值需上机实测温度后定。
2. **FPC2 屏座无 MISO** —— 若屏模组需要读回（如触摸坐标走 SPI），硬件上不成立，
   需确认模组是否纯写屏。
3. **音频完全移除** —— DTS 的 TDM/PDM 节点继续保持不使能，与 V0.3 一致。
4. `docs/MAIN_V0.3_核验报告.md` 是 V0.3 时期的历史记录，保留未动。
