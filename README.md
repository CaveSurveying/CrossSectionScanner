# CrossSectionScanner

A hand-held lidar scanner for cave cross sections.

At a station the scanner measures the passage wall with a linear 360° lidar. You draw the outline round the scan with a stylus. The scan is sent to [SexyTopo](https://github.com/richsmith/sexytopo).

![The case model, with the lidar at the front, the screen on top and the handle at the rear](docs/images/case.png)


A cross section drawn by eye is slow and not accurate. The lidar measures hundreds of points in less than one second. Most of the passage is captured. The rest is normally easy to draw. 

## In Use

- Measures approximately 400 points in one turn, from 0.05 m to 12 m.
- Shows the scan on a 3.5 inch touch screen.
- The outline is drawn on the scan.
- Approximately 130 scans in its memory. The scanner can operate independently.
- Sends each scan to SexyTopo by Bluetooth LE. SexyTopo shows the points behind the cross section of the station. Can also be edited in sexytopo, edits are returned to the unit
- Keeps the raw data. You can process the scans again later.

## Hardware

- Controller and screen. LCDwiki E32R35T (ESP32, 3.5 inch resistive touch screen).
- Lidar. Slamtec RPLIDAR C1.
- Power. One or two 18650 cells. The board charges the cells through USB-C.
- Case. Printed in PETG or ASA. The lidar is at the front, the screen is on top and the handle is at the rear.

![The open case with the lid removed. You can see the cells, the straps, the boost converter and the board frame](docs/images/inside.png)

The case model is in FreeCAD. A script makes the model and the STL files. Refer to `hardware/case/build_case.py`.

## SexyTopo

The scanner connects to [SexyTopo](https://github.com/richsmith/sexytopo), the cave survey app for Android. SexyTopo sends its station names to the scanner. You select the station on the scanner. The scanner sends the scan back with the station name.

The SexyTopo changes are not yet in a release. The code is on the [Sexytopo fork](https://github.com/AndrewAkinson/sexytopo/tree/SectionScanner).

## Status

This project is in development.

- Done. Scan, store, draw and send to SexyTopo.
- Next. A compass and tilt sensor (IMU). The scanner then records the direction and tilt of each scan.
- Next. Battery power, the push button and tests in a cave.

## Build

Build and load the firmware with PlatformIO.

```
cd firmware
pio run -e e32r35t -t upload
```

Make the case with FreeCAD.

```
freecad hardware/case/build_case.py
```

## Documents

- `PLAN.md` records the design and the reasons for each decision.
- `docs/WIRING.md` gives the wiring.
- `docs/LINK.md` gives the Bluetooth link to SexyTopo.

## Licence

- Hardware (`hardware/`). CERN-OHL-S-2.0.
- All other files. GPL-3.0.
