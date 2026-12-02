# CrossSectionScanner

Hand-held cave cross section scanner. A touchscreen ESP32 board takes one turn of an RPLIDAR C1, saves it in flash, lets the user draw round it and links with SexyTopo over Bluetooth. PLAN.md is the project record (hardware, decisions and their reasons, stages).

## Layout

- `firmware/` PlatformIO firmware, stand-alone (the computer is only a debug link)
  - `src/` scanner code, `main.cpp` holds the screen layout and the serial commands
  - `lib/cyd_display/` display, touch and calibration for the E32R35T
- `tools/` computer scripts, `board_link.py` (debug link, list and fetch scans), `xscan_link.py` (SexyTopo link reference), `to_sexytopo.py`, calibration simulation and fit (`calib_sim.py`, `calib_stage2.py`)
- `tests/` computer tests for firmware code (C++), tools (Python) and a board test sketch (`touch_map`)
- `docs/` wiring (`WIRING.md`), SexyTopo link protocol (`LINK.md`), datasheets
- `hardware/` printed case in FreeCAD (`case/build_case.py` builds `scanner_case.FCStd` and the STLs), CERN-OHL-S-2.0
- `samples/` real data sets kept to test against
- `scans/` scans and files made for the user (gitignored)

## Board

LCDwiki E32R35T 3.5" ST7796 320x480, build env `e32r35t`. Lidar on RX IO19 and TX IO21, wiring in `docs/WIRING.md`.

## Build and flash

```
cd firmware
~/.platformio/penv/bin/pio run -e e32r35t              # build
~/.platformio/penv/bin/pio run -e e32r35t -t upload    # flash over USB-C (CH340)
```

Serial runs at 460800. Use PlatformIO's esptool, the system `esptool` lacks its stub files. Touch calibration runs at start-up when none is stored, or when the screen is held at power-on.

## Tests

- Firmware link, `sh tests/firmware_link/run.sh` (needs a `pio run` first for ArduinoJson)
- Colours, view fit and sketch, the `g++` line at the top of each `tests/<name>/test_<name>.cpp`

## Case build

Always finish with the GUI build, a headless-only build saves no GuiDocument.xml and the FCStd opens cluttered.

```
QT_LOGGING_RULES="default.warning=false" CASE_BUILD_QUIT=1 QT_QPA_PLATFORM=offscreen freecad hardware/case/build_case.py
```

The logging rule is needed. Without it FreeCAD 1.1 can deadlock offscreen, because its notification pop-up logs Qt's raise() warning back into itself.

## Project rules

- Screen layout has no fixed pixel figures. Sizes come from the screen width and height, or from millimetres through the panel DPI (`cyd::mmToPx`).
- Board specific values (pins, panel, size, colour settings) live only in `cyd_display.h` and `lidar.h`.
- Test scans never go in git, nor does local test data in commit messages. `samples/` holds only the data sets chosen for it.
- `hardware/` is CERN-OHL-S-2.0, everything else GPL-3.0.
- Work on `main`. Make a branch only for a good reason, and merge and delete it when that is done.
