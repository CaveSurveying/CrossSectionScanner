# Lidar wiring

RPLIDAR C1 (C1M1-R2) to the LCDwiki E32R35T 3.5" board. Written from the Slamtec C1 datasheet v1.1 (in this folder) and the E32R35T schematic (lcdwiki.com/3.5inch_ESP32-32E_Display), checked working 2026-12-01.

Two board plugs, P2 for power and the SPI plug (P3) for data. The lidar's TX uses the SD card's MISO pin, so **leave the SD slot empty**. Scans are stored in the board's own flash.

## Lidar lead

XH2.54 5-pin socket on the lidar lead, 4 pins used, in this order.

| Colour | Signal | Direction | Level |
|---|---|---|---|
| Red | VCC | power in | 5 V (4.8 to 5.2 V), 230 mA running, up to 800 mA at start-up |
| Yellow | TX | lidar out | 3.3 V |
| Green | RX | lidar in | 3.3 V |
| Black | GND | | |

## Board connectors used

Both are 4-pin 1.25 mm pitch.

| Connector | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
|---|---|---|---|---|
| P2 serial | 5 V (USB 5 V through Q5) | GND | TXD0 | RXD0 |
| P3 SPI | MOSI IO23 | MISO IO19 | CLK IO18 | CS IO21 |

## Wiring

| Lidar wire | Board connector | Pin | Board signal |
|---|---|---|---|
| Red (5 V) | P2 serial | 1 | 5 V |
| Black (GND) | P2 serial | 2 | GND |
| Yellow (lidar TX) | P3 SPI | 2 | IO19, board receives |
| Green (lidar RX) | P3 SPI | 4 | IO21, board sends |

Leave P2 pins 3 and 4 and P3 pins 1 and 3 empty. IO27 is the backlight on this board, so it can't be used.

## Checks before plugging in

1. Find pin 1 on each board connector from the silkscreen and check every signal name against the table above.
2. With the board powered from USB-C and nothing plugged in, measure P2 pin 1 to pin 2. It should read about 5 V.
3. Red goes only to P2 pin 1. Nothing else should see 5 V.
4. Yellow and green must not be swapped. Lidar TX (yellow) goes to the board's receive pin IO19 (P3 pin 2).
5. No SD card in the slot.

## Notes

- P2 pin 1 is the USB-C's 5 V, through a P-MOSFET (Q5) held on, so it carries 5 V only when the USB-C is powered. A battery on the board's battery socket runs the board but not the lidar (see the power section of PLAN.md).
- The SPI plug has no GND pin. The lidar's ground goes to P2 pin 2.
- P2's TXD0 and RXD0 are wired to the board's CH340C (USB serial), left free.
- The firmware for this wiring is built with the `e32r35t` environment (`firmware/platformio.ini`).
