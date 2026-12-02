# CrossSectionScanner plan

Started 2026-11-19. Plan stage only, no code yet.

## Aim

A hand-held device that takes a single cave passage cross section with a 2D lidar when a button on the touchscreen is pressed. The user then draws the passage outline round the scan on the screen. Later an IMU tells the user when the scan plane is truly vertical (or horizontal) and its orientation is recorded with the scan.

The device should talk to SexyTopo and other cave surveying software. For now this is only something to keep in mind when making decisions (data formats, radio, storage).

## Hardware

### Display and controller

LCDwiki E32R35T (lcdwiki.com/3.5inch_ESP32-32E_Display, schematic read 2026-12-02). Bought 2026-11-22. The project started on a 2.8" "Cheap Yellow Display" whose touch layer was faulty (raw y crushed towards one end, found with the touch map test on 2026-11-19), with a 2.4" LCDwiki E32R24P as a stand-in until the E32R35T came. Both were dropped from the project on 2026-12-02.

- ESP32-WROOM-32E, dual core 240 MHz, 520 KB RAM, 4 MB flash, no PSRAM. Bluetooth Classic and BLE, Wi-Fi.
- 3.5" 480x320 TN panel (not IPS, so colours shift more off angle), ST7796 on 4-wire SPI (IO15 CS, IO2 DC, IO14 CLK, IO13 MOSI, IO12 MISO, IO27 backlight)
- XPT2046 resistive touch on the same SPI bus (CS IO33, interrupt IO36). Resistive is kept on purpose, as it is good with a stylus and works with gloves, wet fingers and through a film. E32N35T is the same board with no touch.
- One USB-C to a CH340C (USB serial, with automatic download). The schematic shows no test pads for the USB lines.
- 2-pin battery socket with a TP4054 charger from the USB-C's 5 V (about 290 mA). Without USB the board runs from the battery through Q3. Battery voltage on IO34.
- P2 serial plug, pin 1 the USB-C's 5 V through Q5 (a P-MOSFET held on), pin 2 GND, pins 3 and 4 TXD0 and RXD0 (wired to the CH340C)
- P3 SPI plug, MOSI IO23, MISO IO19 (shared with the SD slot), CLK IO18, CS IO21, used for the lidar's serial (docs/WIRING.md)
- I2C plug, SCL IO25, SDA IO32, for the GY-85
- IO35 and IO39 input only, free, e.g. for a physical button. RGB LED on IO22, IO16, IO17. Speaker amplifier, micro SD slot (left empty).
- Firmware ported 2026-12-01 (env e32r35t). Lidar on the SPI plug, board receives on IO19 (yellow) and sends on IO21 (green). Layout sizes come from the screen width and from millimetres through the panel DPI, no fixed pixel figures. Calibrated, lidar found and scanning on the board the same day.
- Colours (2026-12-02). Red and blue were swapped, the panel is RGB, not BGR. Blue still looked pale and orange yellow beside SexyTopo. LCDwiki's own gamma, power and VCOM settings and a software colour curve (gamma 1.6) made no visible difference, but tilting the board did. It is the TN panel's viewing angle, better from the other side, so the picture is turned 180° (USB at the top, user's choice while the case is still being designed). Touch calibration is stored for each rotation, so turning it calibrates afresh.
- Lidar lead (Slamtec C1 datasheet v1.1), XH2.54 5-pin socket, red VCC 5 V (4.8 to 5.2 V, 230 mA running, 800 mA at start-up), yellow TX (lidar out, 3.3 V), green RX (lidar in), black GND.

### Lidar

Slamtec RPLIDAR C1, label C1M1-R2 (photo in this folder). Kit includes a USB adapter board (CP2102N, shows as /dev/ttyUSB1 here, the board is the CH340 on /dev/ttyUSB0). Checked 2026-11-19 over USB, GET_INFO gives model 0x41, firmware 1.02, hardware 18, serial matching the label, GET_HEALTH good. The USB board also lets a desktop script grab scans for testing before the ESP32 code exists. Figures from the Slamtec datasheet (v1.0/v1.1).

- DTOF, range 0.05 to 12 m, accuracy about ±30 mm
- 5 kHz sample rate, 8 to 12 Hz scan (10 Hz typical), so about 500 points per revolution at 0.72°
- 5 V supply, about 230 mA, motor and ranging from the same supply
- TTL UART 460800 baud 8N1, 3.3 V logic so it can go straight to the ESP32
- Slamtec RPLIDAR serial protocol (commands such as SCAN, STOP, GET_INFO, GET_HEALTH), Slamtec's open source SDK documents it
- IP54 housing, rated for 40,000 lux ambient light

To find out by testing

- whether the ESP32 keeps up with 460800 baud while drawing (UART2 with a large receive buffer should)
- behaviour on wet, dark or shiny rock and in mist
- motor start-up current and how long it takes to settle after a STOP and restart

### IMU (later)

GY-85, chosen 2026-11-22 (the user has one). Raw sensors on I2C, no fusion on board. ADXL345 accelerometer (tilt, about 0.25 degree resolution), ITG-3205 gyro, and an HMC5883L compass, though many boards have a QMC5883L clone instead (different address and registers, read the chip marking, L883 is HMC, DA 5883 is QMC). No clock stretching, so it works on the ESP32's I2C.

- The device is held still for a scan, so tilt comes from the accelerometer and heading from the tilt-compensated compass. The gyro is only for smoothing if needed.
- Calibration in the finished case, as survey instruments (DistoX) do, from readings in many orientations. It solves two things at once. Sensor calibration (compass hard and soft iron from the motor magnet, screws and battery cans, accelerometer offsets and scale) and alignment (how the board sits against the lidar's 0 degrees and scan plane), which is needed with any IMU. Fixed and repeatable, only changed by recalibrating.
- Interference that changes (motor current, the spinning lidar magnet, battery current, backlight) can't be calibrated out. Mount the GY-85 as far from the motor and battery as the case allows, read the compass with the lidar motor stopped just before the scan, and first log the compass with the motor on and off and the backlight up and down to see how big it is.
- A few degrees of heading is enough for a section. SexyTopo can work the direction out from the legs anyway. Tilt matters more, to know the scan plane is vertical.
- Others considered. BNO085, on-chip fusion and self-calibration, but its I2C clock stretching doesn't work well with the ESP32 (UART or SPI would), and its calibration can't be seen or controlled and adapts in use. BNO055, similar I2C trouble. ICM-20948, raw sensors like the GY-85.

#### Calibration method (agreed 2026-11-28)

- Two stages, so nothing magnetic depends on a room. Rooms (steel in floors, wiring, radiators) distort the field, so the compass is never calibrated indoors.
- Stage 1, sensors, outdoors away from cars, buildings and steel (a field, or the cave entrance). The device is turned through every orientation and held still at about 50 of them, with the motor stopped as for a scan. Accelerometer offsets and scale come from gravity always being 1 g. Compass hard and soft iron come from the field strength being constant, and the compass's alignment to the accelerometer from the dip (the angle between the field and gravity) being constant. No reference and no fixture.
- Stage 2, lidar alignment, using only the accelerometer and the lidar, so room magnetics don't matter. On a flat floor the device is held still at many tilts and rolls, each pose giving a scan and an accelerometer reading. The floor (and the ceiling if in range) is a straight line in the scan, and it must be at right angles to gravity. Enough varied poses give the three angles between the accelerometer and the lidar (scan plane and 0°) as the lidar is actually mounted, including the 90° cable-left turn. Poses with the scan plane well off vertical are needed to fix the tilt. Poses facing opposite ways let the floor's own slope be fitted and removed.
- The scan plane's heading then comes from the chain lidar to accelerometer (stage 2) and accelerometer to compass (stage 1).
- Checks afterwards, outdoors. Held still and rolled about the lidar axis, the axis tilt and heading should not change. The spread of each fit is shown as a quality figure, as the DistoX does.
- All calibration readings are kept, so the fit can be redone off the device.
- No datum faces or cradle are needed on the case. Resting the case on flat faces parallel to the lidar axis was considered and dropped, as it is only as good as the print and the lidar's seat on its plate (about a degree).
- Simulated 2026-11-28 (tools/calib_sim.py, the fit in tools/calib_stage2.py, so the device's fit can follow it). Errors put in are the lidar range (10 mm), a floor sloping 0.5°, accelerometer bias, scale and noise left from stage 1 (2 mg, 0.2%, 1 mg), mounting up to a few degrees, and the hand moving between the turn and the accelerometer reading. 95th percentile results are below.
  - Guided poses beat random ones by about three times. The screen asks for the scan plane alternately about 45° either side of vertical, the roll stepped round, and each pose taken again turned round (which removes the floor's slope).
  - 24 guided poses at 45°, held still, give 0.07° plane tilt and 0.05° roll. With the hand moving 0.3° it is 0.3° tilt and 0.2° roll, so hand movement dominates. Reading the accelerometer during the same turn as the scan (not before or after), or resting the device, keeps it small.
  - 15° tilts are too small (0.6° to 1.4°). 60° often leaves too little floor in a 3 m room, so about 45° is best.
  - The floor slope, lidar noise and accelerometer errors left are each 0.1° or less.
- Not simulated, to check on the bench. Whether the lidar's beam is truly at right angles to its spin axis (a cone would bend the floor line), range bias at grazing angles on the floor, and picking the floor out from walls and furniture in a real scan.
- Nothing in this changes the case. A box or table to rest the device on helps but is not needed.

### Power and case (later)

- The board charges the cell from USB-C through its TP4054 (about 290 mA, R27 3.3 kΩ), switches to the battery when USB is removed, and reads the battery voltage on IO34. On battery the board runs from the cell through its 3.3 V regulator, and P2's 5 V (USB only) is off, so the lidar needs a 5 V boost converter from the battery (at least 1 A for the 800 mA start-up). Route for the finished device is one cell, board charging over USB-C, boost to the lidar, battery level on screen. Check battery lead polarity against the board before plugging in.
- waterproof, mudproof case with a clear window for the lidar, condensation is a known lidar problem in caves
- a physical button as well as the screen button is worth considering for muddy hands
- Decided 2026-11-24. Start with one 18650 (2800 mAh), the box sized for two in parallel later. Parallel only, never series (the board's battery socket and TP4054 are for one cell). Not protected cells, the user considers their protection circuits a fire risk. The 3.5" E32R35T is 55.5 × 101.5 mm, 5.8 mm deep at the screen (LCDwiki), more behind for the ESP32 module and plugs, so measure before buying a box.
- Push button, wanted 2026-11-24. Long press turns the unit on and off, short press scans when on. Needs a soft power circuit (or deep sleep with the boost converter switched off) and a free GPIO, still to design.

### Printed case

Agreed 2026-11-27 from sketches, printed on the XYZprinting da Vinci Pro (200 mm build assumed). Any PCB is done in KiCad, the case in FreeCAD. Everything in hardware/ is under the CERN-OHL-S-2.0 (hardware/LICENSE.txt), the rest of the repository under the GPL-3.0.

- In-line layout. The lidar is on the front end with its axis along the body, the screen is on top with the scan view at the lidar end, and the handle is at the back. A pistol grip was considered and dropped.
- Keeping the IMU clear of the motor, cells and current matters far more than balance. The IMU stands upright on short standoffs from the inside of the tail end wall (it works in any orientation, the calibration finds the alignment), about 199 mm from the motor and 82 mm from the cells (2026-12-02 model).
- The outside is two parts plus the lidar plate, to keep joins few. The main part (screen side) carries everything (lidar plate, IMU, button, USB-C, cells and board). The lid underneath is bare, so opening it moves nothing and needs no recalibration. Since 2026-11-28 the handle is a closed tube in the main part (stiff in twist, no screws near the IMU), and the lid covers only the head. A tongue on the lid's back end goes into a slot in the handle's solid front end, and the lid is screwed to four bosses in the head.
- Inside, the board is screwed through its four holes and the frame's pillars into inserts in bosses on the top wall, so one screw stack holds the board and frame. Two straps screwed to side-wall bosses push the cells up into the frame's cradles. Cells are tabbed and soldered into a pack, charged in place, never swapped. Bosses that hang from the side walls have their ends cut at 45° towards the wall, so they print without supports.
- The handle shares the head's height (44 mm) but is narrower (36 against 65 with the 3.5" board) and, since 2026-12-02, 60 mm long (was 70, user's choice to make room for the button). Its floor rises at 45° to the sides inside, so it prints without a bridge.
- Button on the head's left side wall, below the screen, in a 27 mm bay between the handle and the cells (user 2026-12-02, it was on the handle top). It is the RJS 19 mm stainless vandal switch the user has (RJS1N1S-19-F-BS-67J, docs/RJS1N1S-19_switch.pdf, momentary 1NO, IP67, 24 mm deep). It sits low so its body passes under the board frame. The head has 11 mm more behind the board (rearBay) and the handle 10 mm less to make room for it. No guard ring, as the switch is flat. 316 stainless is nearly non-magnetic, which matters at 60 mm from the IMU. The board's own USB-C faces the front wall (2026-12-02, the board turned with the picture) and takes a right-angle plug in a 12 mm space in front of the board. The main part is 190 of 195 mm. A 28 mm bay in front of the cells holds the USB-C screw-cap socket on the right, joined to the board's plug just above by a short lead, and the boost converter low on the left, under the gland's lock nut. This keeps the socket and boost about 150 mm from the IMU. The cost is that the cells are 83 mm from it. The lidar plate goes in before the socket, which blocks the plate screws. The user wants the board's own USB port used. The schematic shows no pads for the USB lines and the user ruled out soldering to the board.
- The lidar is screwed to a plate with a cup round its base (below the optical head). The plate is fixed to the main part from inside before the board and cells go in. The lidar cable leaves the side of the base beside the 0° mark, so the lidar is turned with the cable to the left and the firmware turns the scan 90°. The cable leaves the cup through a slot and makes a U in the open (about 11 mm radius) back into a brass PG7 gland (Pro Power PP002699, docs/ProPower_PP002699_PG7_cable_gland.pdf) in the head's left wall, as far forward as its lock nut allows. The hood (dropped 2026-11-28) and the side pod round the gland (dropped 2026-12-02, user: a U of cable is fine) are gone, so the head is a plain box 65 mm wide. The front-left lid boss sits just behind the gland nut. The 5-pin plug won't pass the gland, so it is fitted after the cable is through.
- Case sized for the 3.5" E32R35T since 2026-11-28 (LCDwiki drawing in docs/E32R35T_Size.pdf), with 4 mm left beside its plug edge for plugs and wires. Since 2026-12-02 its USB-C end is forward, its top end (antenna) to the rear and its plug edge on the left (by the lidar cable's gland), because the picture is turned 180° for the TN panel's good viewing side.
- Screen sealing, first go 2026-11-28. A thin film (about 0.2 mm) lies between the touch face and the top wall, in a 0.5 mm pocket the touch panel fits, so the screen presses it against the wall round the window. Resistive touch works through it. The window is the touch visible area and widens outwards at 45° so a stylus reaches the edges. Film material and how it is stuck down are still to look into.
- For calibration (agreed 2026-11-28) the path from the IMU to the lidar must stay rigid, and nothing magnetic near the IMU may move. The closed handle tube gives the stiffness. Two dowel pins (brass or stainless, 3 mm) locate the lidar plate, in bosses behind the front wall. The lid seats on a 2.5 mm land inside the main part's open edge and the plate on the front face, each with a 1.5 mm cord in a groove (in the lid, and in the plate's back round its screws and dowels), so both seat on hard faces. Near the IMU only non-magnetic fixings (brass inserts, brass or nylon screws), a non-magnetic lanyard fixing, and a plastic or brass USB cap. Fixed steel further away (the cell strap screws, the cell cans) is calibrated out, so the straps must hold the cells tight. PETG or ASA, not PLA, which creeps.
- Wire tracks, first go. A channel along the handle top for the IMU wires, a wire passage from the handle into the head above the lid's land, and a gap between the frame and the left wall for the board's plug wires. The frame ends at the board's USB end, so the plug clears it.
- hardware/case/build_case.py builds hardware/case/scanner_case.FCStd (sizes in its Params spreadsheet), the STLs in print orientation, and checks fit, clashes, the scan plane, the IMU distances and any fixing within 60 mm of the IMU (none now, the nearest is a board screw at 71 mm). Once the FCStd is edited by hand it is the source.
- To measure before printing: the room the board's plugs and wires need beside it and the right-angle USB plug's length and which way its cable leaves, the IMU holes, the lidar optical head diameter, the USB-C socket and boost module, the PG7 gland's length outside the wall and its lock nut, the switch's nut, and the lidar cable's exit height, boot size and length.

## How a scan works

1. User stands at (or a known offset from) a survey station and holds the device with the scan plane across the passage.
2. With the IMU, a level indicator on the screen shows tilt from vertical, and capture is allowed or flagged when within a set tolerance.
3. Press the on-screen button. One full revolution (or a few, averaged) is captured with the IMU reading at that moment.
4. The points are shown on the screen, scaled to fit, with the device's position marked and up shown as up.
5. The user draws round the scan with a stylus, closing the outline where the lidar could not see (behind boulders, deep water, beyond range).
6. The user accepts the scan, giving the station (picked from the list SexyTopo sent, or typed when used alone), vertical or horizontal, and for now whether they faced on or back along the survey. Saved in the board's flash, and sent to SexyTopo when connected.

## Data to record per section

- raw points (angle, distance, quality) as received
- time, station name, offset from the station if any
- vertical or horizontal, facing on or back (until the IMU gives heading)
- IMU orientation (tilt, roll, heading) and calibration state
- drawn outline as a polyline in the same coordinates as the points
- device and firmware version

Raw data is always kept, so processing can be redone later off the device.

## Link with SexyTopo

Outline agreed 2026-11-20. XScan is the working name for the scanner. It must work on its own, and the SexyTopo link is an addition. The SexyTopo side is an upstream change, worked on in the user's fork.

- Two way, over BLE (chosen 2026-11-23). NimBLE on the ESP32 is much lighter than Classic and BLE together on a board with no PSRAM, a scan is only a few KB, and SexyTopo's newer instruments already use BLE (Nordic BLE library). Each message carries a length and a checksum.
- SexyTopo holds only one instrument connection (SexyTopoActivity comms), so XScan needs a second connection beside the DistoX rather than a new InstrumentType.
- Off by default in SexyTopo, so nothing changes for others. A Cross-section scanner switch in the Instruments settings (preferences_instruments.xml, read through GeneralPreferences with default false, as pref_auto_reconnect). When off, there is no scanner section in the device screen, no scanner menu items, no connecting to a scanner and no points drawn behind sections. An existing <survey>.xscan.jsonl must survive saving with it off (still to check whether SexyTopo's save removes files it doesn't know).
- ScannerType in SexyTopo, beside InstrumentType, with its own name prefix and communicator class, so scanners are never taken for instruments, the instrument code is left alone, and other scanners can be added later. One entry (XScan) for now. The instrument list in the device screen leaves scanners out.
- XScan advertises a fixed BLE name prefix, XScan- followed by part of the board's serial, for ScannerType to recognise.
- SexyTopo to XScan. The survey name and its stations on connecting, then each new station as it is created (renames and deletions too). XScan keeps the last list in flash, so stations can still be picked when the link drops, and offers the newest station first. A rename changes the station on its scan, a deletion clears it and the scan stays on XScan.
- One scan per station, as SexyTopo allows one cross section per station, either vertical or horizontal (Sketch.getCrossSectionDetail, create greyed out once there is one).
- Accept on XScan. A scan is sent only once the user accepts it, giving the station, vertical or horizontal, and facing on or back. The station is picked from SexyTopo's list, and typed only when no survey has been received. If the station already has a scan, XScan asks whether to replace it, and the old scan loses its station but is kept. Only scans with a station are sent. Others stay on XScan (board_link.py --fetch still gets them). A typed station SexyTopo doesn't have gets an error, and the scan waits until its station is changed.
- XScan to SexyTopo. A section message with the scan name, station, orientation, facing, raw points, sketch, sketch revision and checksum.
- SexyTopo checks it (format version, checksum, station exists, sketch reads) and replies OK or an error with the reason. XScan shows each scan as new, accepted, sent, acknowledged or error. Anything not acknowledged is sent again on the next connection, and SexyTopo ignores one it already has (same scan name and revision).
- Storage in SexyTopo (changed 2026-11-23 to follow the exchange format). <survey>.xscan.jsonl beside the survey, one line per station with a scan, in the exchange format below. A new scan for a station replaces its line and the file is rewritten (it is small). The drawing goes into that station's cross section in plan.json, as to_sexytopo.py does now, with the revision rule under Sketches. The points are not added to the survey as legs. They are loaded only when the cross section is opened and drawn behind it, so hundreds of points don't slow the survey views. Splays made from them for export can come later.
- With no direction from the scanner, SexyTopo takes a vertical scan as lying in the plane it uses now for that station's cross section (CrossSectioner), turned round if the user faced back. A horizontal scan is a plan slice, but with no heading it can't be put north up, so the SexyTopo user rotates it until the IMU gives heading.
- Sketches. Drawn on XScan, and can be changed in SexyTopo. The user sends a changed sketch again from XScan, with a new revision number and the revision it was based on. SexyTopo replaces its copy only if it hasn't been edited there since that revision. If it has, SexyTopo keeps its own, replies conflict and asks its user whether to replace. Sketches are not sent back to XScan for now. Two-way sketch updates only if this proves not enough.
- File export from the board's flash (board_link.py --fetch) stays, for use without SexyTopo and for checking.
- Exchange format, discussed 2026-11-22. JSONL for SexyTopo and other drawing programs, one scan per line, so many scans can go in one file and be compressed. Each line has the scan name, time, station, orientation (heading, pitch and roll from the IMU, with direction and clino worked out from them), lidar details, the turn's samples and returns, and the points as [degrees, mm, quality] with no-returns left out. Anything not known is left out (not "-"), and the reading program works the direction out from the legs. Drawings stay in their own files, as they are edited and get revisions. The board keeps its own format, one file per scan, as LittleFS deletes the oldest scan when full and saves drawings again on each revision, which in one JSONL file would mean rewriting it all. The station and link state go in each scan's record. It is chosen for flash use and sending speed, and the receiving end (board_link.py now, SexyTopo later) writes the JSONL. board_link.py --fetch (or --jsonl alone) writes every board scan in scans/ to scans/xscan.jsonl as format XScan scan 1 (2026-11-23, tests/board_link/test_jsonl.py), with no station, facing or orientation until stage 4. Until then board_link.py --push SURVEY_DIR STATION=SCAN ... gives each scan its station by hand and writes <survey>.xscan.jsonl in a survey on the phone or emulator over adb, one line per station, after checking the stations are in the survey. Text for now as it is easy to debug. If flash or Bluetooth speed needs it at stage 6, binary points (the lidar's own 1/64 degree, 1/4 mm and quality, 5 bytes a point, about a third of the text) and compact drawing JSON (about 40% smaller).

### SexyTopo side

On the user's fork, branch SectionScanner from upstream main e16dc21a (2026-11-23). Test survey on the emulator's SD card, /storage/0000-0000/Test2Surveys/SectionScanner (a copy of IsoDate, 26 stations), with scans pushed by board_link.py --push.

Found in SexyTopo. Saver writes only the four survey files (SurveyFile.ALL_DATA_TYPES) and deletes nothing, so <survey>.xscan.jsonl survives saving with the setting on or off. Save As writes only those four, so scans are left behind, and lines are found by station name, so a rename loses its scan. A station's cross section can be in the plan or the elevation sketch (CrossSectionActivity), and the scan belongs to the station, so it is drawn in either. The cross section view is in metres from the station, x right, y down, as the scanner's drawings.

Link 2a, show a station's scan behind its cross section, reading only (agreed 2026-11-23).

1. Setting. Cross-section scanner switch in preferences_instruments.xml, pref_section_scanner, default off, read by GeneralPreferences.isSectionScannerOn(), translated into de, fr, es, it, pl, pt.
2. File type. SexyTopoConstants.SCANS_EXTENSION xscan.jsonl and SurveyFile.SCANS, left out of ALL_DATA_TYPES so save, autosave and load are unchanged.
3. Model. Immutable SectionScan in model/scan (scan name, station, facing, points as degrees, mm, quality, samples and returns left until needed), giving its points in the section's frame, x = -d sin θ, y = -d cos θ in metres (scan_view.cpp addPoint, y turned to down), x mirrored when facing back.
4. Reader. ScanJsonlTranslater reads the file into station name to scan. Unknown format or bad JSON lines are logged and skipped, unknown fields ignored, the last line for a station wins.
5. CrossSectionActivity reads the file when a section opens and the setting is on. No file, no points. A file that can't be read is logged and the section opens anyway.
6. CrossSectionView has its own onDraw, so SketchView is left alone. It draws the station's points as small grey dots of fixed screen size, and auto-fit uses them when there are no splays.
7. Horizontal sections are drawn unrotated until there is heading or a way to turn them by hand.
8. Table-driven unit tests, no mocks. The reader (full line, required fields only, unknown format, bad JSON, a station twice, blank lines, extra fields) and the point frame (0, 90, 180, 270 degrees, facing on and back).
9. Check on the emulator. b0004-001's drawing at station 5 with to_sexytopo.py, sections at 6 and 7 made in SexyTopo. Off changes nothing, on shows the points behind the sections, lined up with the drawing at 5.

Written 2026-11-23 (ScanJsonlTranslater, SectionScan, CrossSectionView.drawScan, 4 new tests, 1056 unit tests pass). Drawings from b0004-001 and b0002-003 added at stations 5 and 6 of the emulator survey, to be checked on the emulator.

Link 2b, keep scans with their stations. Load the file with the survey, hold each scan against its Station, and rewrite the file on save (and Save As) with the current names. Lines for stations that no longer exist are kept as they are, unless their scan now has a station.

Written 2026-11-23. Renames keep the Station object (SurveyUpdater.renameStation), so SurveyScans holds scans against it and they follow. Loader reads the file (or its autosave when restoring) after the survey files, and Saver writes it, and its autosave, after them, only if the survey has scans. Kept in step whether the setting is on or off (user 2026-11-23), the setting only shows or hides the points. Each scan keeps the line it was read from and only station is changed on writing, so lidar, board and anything else SexyTopo doesn't read survive. Lines with no matching station, that can't be read, or replaced by a later line for the same station are kept as they are and written first, so a station's own scan stays its last line. A line with no matching station is dropped once its scan is held against a station, so a moved scan is never written twice (SexyTopo efe84cf9, 2026-12-02). A deleted station's scan is written with the name it last had. 9 tests in ScanJsonlTranslaterTest and SectionScanTest, 1061 unit tests pass. Rename and Save As checked on the emulator 2026-11-23. Save As first wrote <survey>.xscan.jsonl.txt, as Android adds .txt to a new text/plain file with a name it doesn't know, so the scans file now uses application/octet-stream as the autosaves do. That workaround is now one constant, SexyTopoConstants.MIME_TYPE_NO_EXTENSION, used by the autosaves, the scans file and Survex export's .espec file (which had its own copy, SurvexConstants.ESPEC_MIME_TYPE, now removed).

Known limit while board_link.py --push is used. Pushing while the survey is open in SexyTopo is lost on its next save, and restoring an autosave uses the scans' autosave. Push with the survey closed, or reopen it after pushing. Goes away with the Bluetooth link, as SexyTopo is then the only writer.

Station renames, to be settled with the link (2026-11-23). SexyTopo is the authority on station names, so it updates the scanner rather than the other way round. The scan name is the lasting identity, as SexyTopo has no station ids. SexyTopo renames in its own file (2b), sends a rename while connected, and on connecting sends the scan name and current station of every scan it holds, so a rename made while apart reaches the scanner too. A scan accepted on the scanner but not yet sent when its station is renamed gets "no such station" and the user picks the station again.

### Link stages

Planned 2026-11-23, each with its own go-ahead. Named Link 2a to Link 5 so they aren't confused with the scanner's own stages 0 to 7 below. Link 2a and 2b SexyTopo showing and keeping scans (above), Link 3a the protocol spec, Link 3b SexyTopo's message handling in plain Java, Link 4 the Bluetooth connection in SexyTopo (ScannerType, second connection, conflict question to the user), Link 5 the firmware (NimBLE, accepting a scan with its station, send queue and scan states, which is the scanner's stage 4 and part of its stage 6).

Link 3a, protocol spec in docs/LINK.md.

- BLE service in the Nordic UART Service layout (user agreed 2026-11-23). One write characteristic SexyTopo to XScan and one notify characteristic XScan to SexyTopo, so either end can be tested with nRF Connect on a phone or bleak on the computer before the other exists. XScan is still recognised by its XScan- name.
- Framing (agreed). Each message is one JSON object after a text header line, XS1 <length> <crc32 hex>, then a newline and the JSON. The receiver joins BLE packets until it has length bytes and checks the CRC. MTU asked for at 517, so a 6 KB scan is about 12 packets.
- SexyTopo to XScan. hello (protocol and app version) on connecting. survey (survey name, stations oldest to newest, the scan name and current station of every scan SexyTopo holds) on connecting and when another survey is opened. station_added, station_renamed, station_deleted as they happen. reply (scan, revision, ok, error or conflict, reason) after each section.
- XScan to SexyTopo. hello (protocol, firmware, board serial). section (the scan as an exchange format line with station, vertical or horizontal and facing, the drawing in XScan sketch 1, its revision and the revision it was based on).
- Error reasons bad_checksum, unknown_format, no_station, bad_points, bad_sketch.
- tests/link, good and broken example frames that the Java and C++ tests must both read the same way.

Written 2026-11-23. docs/LINK.md (protocol 1), tools/xscan_link.py (frame and FrameReader, the reference for framing), tests/link/make_frames.py writing 22 example frames and cases.json (what each must give), test_frames.py reading each whole, a byte at a time, in 20-byte and in 514-byte packets (92 checks pass). Details settled in writing. The name is XScan- and the last 6 hex digits of the MAC. JSON up to 256 KB, header up to 32 bytes. A bad header drops bytes up to the next "XS1 ", a bad CRC or JSON with no type drops the frame and XScan's gets a reply error without a scan so it is sent again. A part frame is dropped after 10 s with nothing more. Unknown types and fields are ignored. section always gives orientation and facing, sketch left out with no drawing, revision 0 then.

Link 3b, SexyTopo message handling, no Android or Bluetooth.

1. ScannerFrames builds a message's bytes and joins incoming packets into messages, checking length and CRC.
2. ScannerMessages builds and reads each message type, reusing ScanJsonlTranslater for the scan line and SketchJsonTranslater for the drawing.
3. ScannerSession handles a received section. Check its format, that the station exists and that the points and drawing read. The same scan name and revision already held gets OK and no change. Otherwise the scan goes on the station in SurveyScans, replacing any earlier one, and the drawing goes into the station's cross section.
4. Drawing rules. With no section at the station SexyTopo makes one (user agreed 2026-11-23), a vertical one at CrossSectioner's angle, turned round if the scan faced back, placed beside the station on the plan as to_sexytopo.py does. With a section there, the drawing is replaced only if not edited in SexyTopo since the revision it was based on, otherwise the reply is conflict (asking the user whether to replace is Link 4).
5. Edited since. SexyTopo keeps the revision received and a hash of the drawing as received in its own JSONL line for the scan, and edited means the section's drawing no longer matches the hash, so plan.json's format is unchanged.
6. Table-driven tests, no mocks. Frames (whole, split across packets, two in one packet, bad CRC, too short), each message both ways, and session decisions (new scan, repeat, new revision, unknown station, drawing edited in SexyTopo, horizontal, faced back).

Written 2026-11-23 in SexyTopo's comms/scanner (ScannerFrames, ScannerMessages, ScannerSession). The shared frames are copied into app/src/test/resources/xscan-link with the commit they came from. SexyTopo's record of what it took is a sexytopo object (revision, sketch_hash, a SHA-256 of the drawing as SexyTopo writes it) added to its JSONL line for the scan. A scan sent with a new station moves there. A section with no drawing gets an empty section if the station has none, and leaves an existing drawing alone. A hand-made section with a drawing counts as edited, an empty one doesn't. If the orientation changes the section is replaced at the same place, otherwise only its drawing. A conflict's Outcome holds the change, so Link 4 can apply it if the user chooses the scanner's drawing. SketchJsonTranslater's sub-sketch reader, writer and isSketchEmpty made public for reuse. 24 tests in the scanner classes, 1076 unit tests pass.

Link 4, the Bluetooth connection in SexyTopo, planned 2026-11-23, 4a then 4b (user agreed).

Found in SexyTopo. The instrument is one static comms, and BleCommunicator is tied to DeviceActivity (it updates the instrument switch), so the scanner gets its own small connection class reusing ReconnectionPolicy and the Nordic library as DistoXBleManager does (which uses the same Nordic UART UUIDs, told apart by name). The Nordic library's writeCharacteristic(...).split() splits frames to the MTU. Station changes are only broadcast as SURVEY_UPDATED_EVENT, including another survey being opened (SurveyManager.setCurrentSurvey). The device screen uses Android's discovery, which finds BLE devices too, and remembers non-bonding devices by address in preferences. Readings are applied on the main thread, and sections must be too.

Link 4a, link logic, test scanner and device screen, no real Bluetooth.

1. ScannerType in comms/scanner, XSCAN by the XScan- name, and TEST for the developer test scanner. Scanners kept out of the instrument search and instruments out of the scanner's.
2. StationWatcher keeps a copy of the survey's stations and names, and on each survey update compares. Another survey object sends survey, a new Station station_added, the same Station with a new name station_renamed, a Station gone station_deleted. Comparing Station objects means a rename is never a delete and an add, and the rename and delete code needs no hooks.
3. ScannerLink, owned by SurveyManager for the life of the app, given a connection that sends and receives bytes. Runs LINK.md's start (hello, protocol check, survey), sends station changes, joins frames, passes sections to ScannerSession on the main thread, sends each reply, broadcasts the survey update and autosaves after a change, drops a part frame after 10 s.
4. Conflict (dialog agreed). ScannerLink broadcasts it and whichever SexyTopo screen is open asks whether to keep SexyTopo's drawing or use the scanner's. Using the scanner's applies the change held by the conflict and sends ok.
5. Test scanner, developer mode only, a pretend connection like the test instrument that sends the shared example sections and the survey's own scans, so the emulator runs everything but the radio.
6. Device screen. A Cross-section scanner section, shown only with the setting on, with the scanner's name, Find and Forget, a Connect switch and a status line (connected, firmware, last section). Link events in the device log.
7. Strings translated into de, fr, es, it, pl, pt.
8. Tests. StationWatcher (each change, two at once, another survey) and ScannerLink with a pretend connection (start, protocol mismatch, a section, a dropped frame, a part frame timing out, station changes while connected).

Link 4b, the Bluetooth connection.

1. ScannerBleManager on the Nordic BleManager. Checks the Nordic UART service, asks for MTU 517, turns on notifications, passes bytes to ScannerLink, writes frames with split().
2. Remembered by address with no bond, ReconnectionPolicy for reconnecting, with the existing auto-reconnect setting.
3. Tested on the phone with the board, as this computer has no Bluetooth and the emulator's is virtual. So Link 5 (at least NimBLE, hello, survey and sending a section) comes before 4b can be checked.

Link 4a written 2026-11-23, SexyTopo commit d141b5dd. ScannerLink (protocol over any ScannerConnection), StationWatcher, ScannerType, ScannerService (a singleton beside SurveyManager rather than owned by it, holding the link for the life of the app and listening for survey updates), TestScannerConnection (developer mode), ScannerConflictDialog (started and stopped by SexyTopoActivity, so every screen asks), and a scanner card in the device screen. The remembered scanner is kept by address, with "test" for the test scanner. Tried on the emulator with the test scanner. Hello and survey were sent, a section was taken and placed 3 m from the station with its points and drawing, and a section after an edit in SexyTopo raised the question, with "Use the scanner's" replacing the drawing. 1087 unit tests pass.

Link 4b written 2026-11-23, SexyTopo commit 5098b851. BleScannerConnection with the Nordic library (MTU 517, notifications into the link, writes split to the MTU, ReconnectionPolicy). The link ignores a disconnect from a connection already replaced. Not yet tried with a real scanner.

Link 5, the firmware side, written 2026-11-23 (user agreed to go on to it and flash).

- NimBLE-Arduino 1.4.3 (link_ble), advertising XScan- and the last 6 hex digits of the MAC, the name only as the service UUID doesn't also fit. Received bytes are held behind a mutex, as NimBLE calls back from its own task. Frames go out as notifications of MTU - 3 bytes, at most 512, from loop(), retried next time if the stack is out of buffers.
- link_frame (frames and the reader, as xscan_link.py), link_model (stations, each scan's station, orientation, facing, state and acknowledged revision) and exchange (a saved scan as an XScan scan 1 line, as board_link.py writes it) are plain C++, checked on the computer by tests/firmware_link/run.sh (the shared frames whole and a byte at a time, the model, and the exchange line against make_expected.py's from board_link.py).
- The link state is one file, /link.json, rather than in each scan's record as planned above, so the scan files are never rewritten. Scans overwritten or deleted are dropped from it.
- link (the board's side). Answers hello, keeps the survey's stations and station changes, sends accepted scans one at a time with based_on, and takes each reply (a reply for an older revision changes nothing, a reply with no scan sends again). A section with no reply in 30 s is sent again, and anything sent without a reply goes again on the next connection. A new drawing revision sends the scan again.
- On the screen, Stn opens a station picker over the view, newest first 8 at a time, with Vertical/Horizontal and Facing on/back toggles, Older and No station. A station that already has a scan needs a second tap, and the old scan loses it. The message line shows the scan's station, orientation, facing and state, and whether SexyTopo is linked. LINK over USB prints the state.
- Not yet done. Typing a station when no survey has been received, a protocol mismatch shown on the screen, and the scan states shown in the list of scans.
- Flash 77% used (NimBLE about 0.5 MB), RAM 26% before the heap. Flashed 2026-11-23 and checked over USB (boots, READY, LINK gives the empty state). Bluetooth not yet tried, as this computer has none.

Trying it on the phone (Link 4b and 5 together).

1. SexyTopo built from SectionScanner on the phone, with Cross-section scanner on in the Instruments settings, and a survey open.
2. Device screen, scanner card, Find. The log should show Found scanner XScan-xxxxxx. Then Connect to scanner. The log should show the scanner ready, and the board's message line SexyTopo linked.
3. On the board, a scan, Stn, a station. The board should show sent then acknowledged, and SexyTopo's log the scan taken, with the points and section at that station.
4. Draw on the board and Save. It should be sent again and replace the drawing. Edit the section in SexyTopo, then draw and save on the board again, and SexyTopo should ask which to keep.
5. Rename and delete a station in SexyTopo, and the board's picker and scan should follow.
6. If anything goes wrong, a serial monitor on USB (pio device monitor -b 460800) shows the LINK lines, and LINK prints the state.

Tried on the phone 2026-11-24 (TCL 50 Pro NXTPAPER, SexyTopo β). Found, connected, scan sent and acknowledged, drawing sent, rename followed, deleting a station left the scan with no station. One "Lidar scan failed" on the board, then working, probably a lead or power. Android froze SexyTopo two minutes after it went to the background, which drops the link.

Link 6, from that try (user asked 2026-11-24, written the same day).

1. Station picker. Tapping a station only picks it (filled), No station likewise, and Accept and Cancel take the place of the scan screen buttons, so orientation and facing can be set after the station. Accept with nothing changed just closes.
2. Where sections go. Horizontal sections always go on the elevation, vertical ones on the plan unless the new setting (Instruments, "Put the scanner's vertical sections on", Plan or Elevation, default Plan) says the elevation. A section turned horizontal moves off the plan. Sections already placed by hand stay where they are.
3. A scan moved to another station on the board left its old section in SexyTopo, so it appeared twice. Now the old section is removed too, unless edited in SexyTopo since it came from the board.
4. Undoing or deleting a section in SexyTopo. A scan counts as on its station only while the station has a section. StationWatcher sends scan_station (docs/LINK.md) when that changes, so the board takes the scan off its station, and a redo puts it back. Sketch undo and redo now broadcast a survey update so the link hears of them. The survey message on connecting leaves such scans out, and the board clears acknowledged scans it leaves out.

Link 7, keeping the link alive in the background. Dropped 2026-11-24 (user), so the scanner behaves as the instrument does.

Found. Neither link has anything of its own to stay alive. Both stay up while SexyTopo is on the table, sketch or 3D screen, which keep the screen on (FLAG_KEEP_SCREEN_ON), and both are lost once SexyTopo leaves the screen or the phone is locked, as Android freezes it (logged 08:51 on 2026-11-24, two minutes after Home). The device screen doesn't keep the screen on. The scanner already reconnects as the BLE instruments do, through ReconnectionPolicy and the Auto-reconnect setting (default off, 15 minutes). So in use, keep SexyTopo on the table or sketch screen, and turn Auto-reconnect on for either link to come back after a drop.

For Rich, if keeping links alive in the background is ever wanted underground. A foreground service of type connectedDevice, started when the user connects (Android 12 and later don't let a background app start one), with a quiet notification, covering the instrument and the scanner together.

Found while reading, not the scanner's. NewStationNotificationService (vibrate on new station) is a plain started service, which Android stops about a minute after the app leaves the screen (logged 08:50 on 2026-11-24, "Stopping service due to app idle"). It is only started by StartUpActivity, so after that vibrating on a new station stops until SexyTopo is restarted. A receiver held by the app, rather than a service, would do. Upstream bug, to report to Rich rather than fix here.

Link 8 plan, the same drawing both ways (agreed with the user 2026-11-24, each stage with its own go-ahead).

Whole drawings, not a merge. Drawing at both ends at once is unlikely, so each end sends its whole drawing when it finishes editing, and a clash is asked about.

- Revisions. Each drawing has a revision, and the agreed revision is the last both ends have. A drawing sent says which agreed revision it was based on. If the other end hasn't changed since then, it simply replaces the drawing. If both have, it is a clash. A new revision is numbered above any either end has used.
- The board sends on Save, as now. SexyTopo sends when the cross-section editor is left, if the drawing differs from the agreed one, and on the next connection if not connected. Differs from the agreed one is all SexyTopo needs to know there is something to send, so it survives a restart.
- Clashes happen only when the board was out of reach, or both had the section open. SexyTopo always asks, with its existing question. The board can't ask well, so it shows clash, see SexyTopo.
- Keeping the board's drawing. SexyTopo takes it and replies ok to its revision, which becomes agreed at both ends.
- Keeping SexyTopo's drawing. SexyTopo sends its drawing as a new revision based on the board revision that clashed. The board replaces its drawing and takes the new revision as agreed, unless it has been edited again since, which is a new clash and is asked again. If the board isn't connected, SexyTopo's drawing still differs from the agreed one, so it goes on the next connection. The board doesn't resend a drawing in the conflict state, so the two can't cross.
- Board drawing screen open when SexyTopo's drawing arrives. Held until Save or Cancel. Cancel takes SexyTopo's, Save sends the board's and is a clash.
- The board holds SexyTopo's whole drawing and shows it, lines of every type, text as text, symbols as small markers with a short name, areas as outlines. Editing on the board stays limited to lines (draw, Undo, Clear, and Clear removes lines only). Colours, text, symbols and areas go back to SexyTopo unchanged.
- Precision 1 mm (user 2026-11-24). Lidar accuracy is about ±30 mm and a screen pixel 1 to 2 cm, so anything finer is pointless. Drawing points to 3 decimals of a metre (now 4), lidar distances to whole mm on the board itself (now quarter mm as measured), angles left as the lidar gives them (1/64 degree, about 3 mm sideways at 12 m).

Stages.
a. Board. Lidar distances stored to whole mm, drawings to 1 mm, and the exchange line and board_link.py round too, so scans already on the board are sent at 1 mm. Firmware host tests and make_expected.py follow.
b. Protocol 2 in docs/LINK.md. The drawing message SexyTopo to XScan, the revision rule, and the board's clash answer.
c. SexyTopo. Sending when the cross-section editor is left or on connecting, the agreed revision in the scan's line, asking on a clash either way. Table-driven tests.
d. Board. Holding and showing the whole drawing, line-only editing, holding an incoming drawing while drawing, the clash state.
e. Tried on the phone.

Written 2026-11-24 (a to d), protocol 2, firmware 0.7. Tried on the phone and working (user, 2026-11-24).

- a. Scans saved to whole mm (lround), the exchange line and board_link.py round halves up the same way, drawing points to 3 decimals. make_expected.py rerun, test_jsonl.py checks a half rounds up.
- c. SexyTopo. ScannerSession.changedDrawings finds sections whose drawing differs from the agreed hash, numbered with the next even revision, and agreed() records a revision taken. ScannerLink sends them after the survey message and on each survey update (the cross-section editor now broadcasts one on Done), one at a time per scan, never while the user has a conflict open for it, and takes drawing_reply. Keeping SexyTopo's drawing in a conflict records the scanner's clashing revision as agreed, so SexyTopo's is then sent based on it. Three new log lines, translated. 1093 unit tests pass.
- d. Board. LinkModel::answerDrawing (take, already, hold, clash, no scan) and nextRevision (odd) with table-driven tests. Sketch keeps each line's colour and SexyTopo's areas, labels and symbols as JSON text, written back unchanged, and shows areas as outlines, text, and symbols as a ring with a short name. A drawing from SexyTopo while that scan's drawing screen is open is held, Cancel takes it, Save replies conflict and sends the board's.

Found while reading, SexyTopo's own. The cross-section editor keeps only lines on Done (CrossSectionActivity.commitAndFinish copies the path details alone), so symbols, text and areas drawn in a cross-section are lost, though the editor offers those tools. Upstream bug, since fixed by Rich (29ec535a, "Fix xsections not preserving non-line elements"), merged into SexyTopo's SectionScanner 2026-11-24.

Trying it on the phone.
1. A scan with a station, drawn on the board, then edited in SexyTopo's cross-section editor and Done. The board's message line shows Drawing from SexyTopo and the drawing has SexyTopo's lines.
2. Draw on the board and Save, SexyTopo takes it with no question.
3. A clash. Edit in SexyTopo with the board switched off, draw on the board too, then connect. SexyTopo asks. Keep SexyTopo's, and the board takes it. Again, choosing the scanner's.
4. SexyTopo's drawing arriving with the board's drawing screen open. Cancel shows SexyTopo's, Save asks in SexyTopo.

e. Done 2026-11-24, the user reports it all working. SexyTopo Link 8 committed f359f6f3 and Rich's main merged in (93cda64f), so the β on the phone also keeps symbols, text and areas drawn in a cross-section.

Colours, firmware 0.7.1 (user 2026-11-24, after Link 8). Only lines had been drawn, all in white, and SexyTopo's text was small and cyan whatever its colour and size.

- firmware/src/colours.cpp has SexyTopo's colours (Colour.java), drawn as in its dark mode, black as white and blue as dodger blue, unknown names as white.
- Lines, areas, text and symbols are drawn in their own colours. Text is at its own size, from the bottom left of its first line as SexyTopo draws it, with the board's 8 px font when smaller than 12 px. Symbols are a ring their size. Line types too thin to draw at their width are dimmed rather than grey.
- The Type picker has a row of SexyTopo's eight brush colours above the types (BrushColour.java). Picking a colour leaves the picker open, picking a type closes it. A stripe on the Type button shows the colour in use, and new lines take it. Lines of different colours don't join or snap, as PathDetail.canJoin.
- Tests. tests/colours/test_colours.cpp (table-driven) and a colour check in tests/sketch.

Redo and zoom on the drawing screen, firmware 0.7.2 (user 2026-11-24), zoom reworked in 0.7.3 (user 2026-11-25) as tap-to-zoom was hard to use and could not zoom out.

- Layout. The two note lines under the view become a row of tools on the drawing screen, Undo, Redo, Move, Erase (added 2026-12-02), + and -. Clear was dropped in 0.7.3 as not needed (SexyTopo has none either). Type, Cancel and Save share the bottom row. The message line names the scan on opening, then the line type, colour and zoom. The scan screen is unchanged.
- Redo as SexyTopo. Undo keeps what it took back, Redo puts it back (a line or a join). A new line, Cancel and Save empty it.
- Fit. x1 is the scan and its drawing fitted to the view, worked out when the scan is shown, when the drawing screen opens or closes and when - is held (0.6 s). It does not follow each new line, so the scale does not jump under the pen.
- Zoom. + and - zoom x2 or half about the view centre, from x1/4 to x8. Zooming out leaves room to draw what the lidar did not reach. Snap and close distances stay in pixels, so are finer zoomed in, as SexyTopo. The grid goes to 0.25 m zoomed in close and 2 m zoomed well out.
- Move. With Move on (orange) a drag on the view moves it and draws nothing, Move again to draw. Type also turns Move off, so the picker closes back to drawing. The view centre stays within a quarter of the view of the fitted box, so it cannot be lost. Redrawn every 0.15 s while dragging and when the pen lifts.
- Erase (user 2026-12-02, to be the same as SexyTopo). With Erase on (orange) a drag on the view erases as SexyTopo's eraser does with its default "delete line fragments" on. Each point the pen passes cuts the nearest line within 10 dp, leaving the parts outside, and a typed part smaller than 10 dp is dropped. The gap between touch readings is stepped through so a quick drag cannot jump a line. One drag is one undo step. Move and Erase turn each other off, pressed again they go back to drawing. Only lines can be erased, as SexyTopo's text, symbols and areas cannot be edited here. Redrawn every 0.15 s while erasing and when the pen lifts.
- firmware/src/view_fit.cpp holds the fit, zoom and move, plain C++. Tests in tests/view_fit (table-driven) and redo checks in tests/sketch.

Notifications at most 512 bytes (2026-12-01). On the cave surveying phone, a Samsung S22 Ultra on Android 16, SexyTopo dropped every section as bad_header, while the TCL had worked. A Bluetooth HCI snoop log showed the board's frames arrived whole, but SexyTopo was only handed the short last notification of each frame. Android 16 drops notifications over 512 bytes, the most an attribute value may hold, and the board sent MTU - 3 = 514. The board now sends at most 512 (link_ble.cpp, docs/LINK.md). SexyTopo's writes are split by the Nordic library to MTU - 3 too, so they need the same limit (done in BleScannerConnection, uncommitted).

Sending a section with a drawing ran out of memory (2026-12-02). With a 12 to 17 KB drawing the board aborted in Link::sendNext and restarted, dropping the link on every connection, as the section was held in several full copies at once. Now the scan text is freed once made into the exchange line, the drawing is read into a buffer of its size, and the frame goes into the send queue in parts in one block, its CRC worked out over the parts (link_frame::header). The queue frees its memory once sent. A section waits (LINK <scan> waits) if the largest free block is short of the frame plus 16 KB, rather than failing. MEMORY lines on serial at start-up and around each send. First run, 144 KB free with a 98 KB largest block at start-up, about 100 KB free with a 20 KB section queued.

Resending unreadable sections (user 2026-12-02, firmware 0.7.4). When SexyTopo replied that a frame was unreadable the board sent the section again at once, about every 0.8 s on 2026-12-01, filling the link while the fault lasted. It now waits 3 s before sending again, and after 3 unreadable replies in a row sends no more sections until the next connection (LINK unreadable and LINK stopped lines on serial). A readable reply or a new connection starts the count again.

## Software

- PlatformIO with the Arduino framework on the ESP32
- LovyanGFX or TFT_eSPI for the display and touch, LVGL only if the UI grows
- lidar decoding in its own module, display and touch in another, storage in another, so the IMU and radio can be added without rework
- a small desktop script to read the saved files and plot them for checking

## Stages

0. On the computer over the lidar's USB board, tools/scan_once.py takes one revolution, saves raw JSON to scans/ and plots it. First scan 2026-11-19 gave 436 points (0.83° spacing, about 11.5 Hz), 384 with a return. Checked against the room. 0° points directly away from the cable, angles run clockwise seen from the top of the lidar, and plotting x = d sin θ, y = d cos θ gives a true (not mirrored) picture viewed from above.
1. Show a scan on the screen before wiring. firmware/ (PlatformIO, shared display settings in firmware/lib/cyd_display) takes a scan over USB from tools/send_to_screen.py and draws it like the computer plot. Opening the CH340 port resets the ESP32 even with DTR/RTS held off, and the board drops data unless the sender pauses for an OK every 100 lines.
   SCAN button on screen, with send_to_screen.py --listen taking the scan on the computer. Touch calibration on the board (cyd_display), five crosses, four corners fitted by least squares and the centre as a check (8 px), each press held and averaged, saved in flash. Runs if nothing is stored, if the screen is held at power-on, or from a Cal button held for 1 s.
   Touch fault found 2026-11-19 on the first board. The touch map test (tests/touch_map, tools/touch_map.py) showed its touch layer was faulty, so it was replaced (see Display and controller). Stay with resistive touch (works with gloves, stylus, wet fingers).
   Lidar on the board, written 2026-11-19 (firmware/src/lidar.cpp), wiring in docs/WIRING.md (two plugs, 5 V and GND from P2, data on the SPI plug, SD slot left empty so scans go in internal flash with LittleFS). First tested wired 2026-11-20, working.
   Stand-alone from 2026-11-20. The computer scan fallback and drawing scans sent from the computer are removed (send_to_screen.py is now tools/board_link.py). SCAN is greyed out as "No lidar" until the lidar answers, and the board looks for it every 2 s so it can be plugged in later. For debugging, board_link.py shows what the board reports and saves each scan it takes (source board), --scan asks for a scan and --status for the lidar details. Opening the port reset the board up to 2026-11-19, but did not on 2026-11-20 (scans kept their start-up number and time).
   The screen shows the scan seen from the lidar bottom, which is how the device is held, so it is mirrored left to right from the computer plot (seen from the top). Saved scans stay raw, and the drawn outline (stage 3) will be in the screen's coordinates, which must be recorded with it.
2. Capture button, freeze and display a single scan, save raw data. Written 2026-11-20, not yet tested on the board.
   Each scan is saved straight away in the board's flash (LittleFS on the default spiffs partition, about 1.4 MB, about 130 one-turn scans, fewer once outlines are saved too), one text file per scan in the same format as sent over USB (firmware/src/scan_store.h). Files are named b<start-up>-<scan>, e.g. b0007-003, with the start-up count kept in flash, because the board has no clock. The time since start-up is recorded so scans from one walk keep their order and spacing. The lidar details are recorded with every scan. When the flash is full the oldest scans are overwritten. ‹ and › on the screen step through the saved scans.
   board_link.py --list shows them, --fetch copies them to scans/board-<name>.json (skipping ones already there, time null, received set) and --fetch --clear then deletes each from the board once its size matched and it reads back on the computer.
   FORMAT 2 from 2026-11-22. Samples with no return (distance and quality 0, about a fifth) are no longer saved, as the gap in the angles shows them. The step between samples follows the motor speed (0.75 to 0.84 degrees from scan to scan, 0.58 to 1.06 within one), but the gap divided by the scan's typical step gave the right number missing for all 475 gaps in the scans fetched so far. Each turn's T line gives its samples and returns, and board_link.py refuses a scan whose returns don't match (tests/board_link). FORMAT 1 scans still read.
   Station names are left for stage 4. They will go inside the record, and the file name can stay as it is.
3. Draw round the scan with the stylus, edit (undo, clear), save the outline. Plan 2026-11-20, see "Stage 3 plan" below.
4. Accept a scan. Station (typed for now), vertical or horizontal, facing on or back.
5. Add the IMU, level indicator, record orientation.
6. Two-way Bluetooth link with SexyTopo, see Link with SexyTopo, with the SexyTopo side as an upstream change.
7. Battery and case, cave trials.

## Open questions

- Horizontal sections are plan slices at a station, as SexyTopo already has. Answered 2026-11-20.
- Should a section be one revolution or several averaged? Five-turn tests 2026-11-19 gave 400 to 456 points a turn with about 12% no return, mostly at the same angles each turn. The motor slows over the first few seconds, but the user says there is no need to wait for it, and 400 points is already far more than needed. A thinned set for export and splays, raw kept. How to thin is to be decided from what we get in the cave.
- Which IMU, and is heading needed or only tilt? GY-85, heading to a few degrees and tilt. Answered 2026-11-22.
- Where is the device held relative to the station, and how is that offset recorded?

## Stage 3 plan, drawing round the scan

Agreed 2026-11-20. The design follows SexyTopo, but the code can't be shared. The ESP32 has no Java runtime, SexyTopo's sketch code is built on Android classes, and no cross-platform language (Flutter, Kotlin Multiplatform, Java to WebAssembly) runs on this board. So the behaviour is copied into C++, and what is kept truly the same is the data, in SexyTopo's own sketch format, so SexyTopo opens and edits what the scanner draws.

Taken from SexyTopo upstream main 26c93a7a (2026-11-18, version 1.15.0), read from an export of ~/StudioProjects/sexytopo, Sexytop/Richsmith/main. Each piece copied names the SexyTopo file and this commit, so upstream changes can be checked.

### What SexyTopo does (as read)

- A cross section (model/sketch/CrossSection.java) is at a station, vertical facing a compass angle or horizontal. Its drawing is a sub-sketch stored in the plan sketch file (<survey>.plan.json) under x-sections, each entry with station-id, location, angle, optional orientation horizontal, and sketch (control/io/basic/SketchJsonTranslater.java).
- The sub-sketch holds paths, areas, labels and symbols. A path is colour, line-type (left out for a plain sketch line) and points as x, y.
- Sub-sketch coordinates are metres from the station. For a vertical section, x is to the right looking in the direction the section faces, and y is down (Projection2D CROSS_SECTION after the splays are turned by minus the angle, so y is minus height).
- Line types (model/sketch/LineType.java). SKETCH (plain, no line type written), WALL, FLOOR_STEP, PIT, CHIMNEY, CEILING_STEP, OVERHANG, SLOPE, ROCK_BORDER, ROCK_EDGE, PRESUMED_WALL, UNDERLYING_WALL. All are wanted on XScan. Plain SKETCH lines come first, as they have no inside to work out.
- Drawing a line (control/sketch/SketchView.java handleLine, model/sketch/Sketch.java). Touch points are collected while the pen is down. On lifting, a line that comes back near its start is closed, wall lines are turned so the passage is on a fixed side (control/util/LineOrienter.java), ends snap to nearby line ends (Sketch.snapActivePath), and the line is simplified by Douglas-Peucker with tolerance = largest size of the line / 500, at least 1 mm (control/util/Space2DUtils.java).
- Undo and redo of each finished step. The eraser cuts lines at its edge.

### Our screen and SexyTopo's

The screen already shows the section seen from the lidar bottom, which is where the user stands, looking the way the section faces. So screen x matches SexyTopo's x, and SexyTopo's y is minus screen up, in metres. Until the IMU (stage 5), up is assumed to be the lidar's 0°, and the device is assumed to be at the station (the offset is still an open question).

### On the device

1. A Draw button on the scan screen opens the drawing screen, showing the same scan view.
2. Tools in the button row are Undo, Clear, Cancel (back to how it was when opened, user 2026-11-20) and Save (Redo later), with a line type picker once the other types come. Undo is enough, no eraser for now. Zoom later if needed.
3. Each stroke is handled as in SexyTopo. Collect points while touched, then on lifting close if near its start, orient walls (only for the wall types), snap ends, simplify. Snap and close distances are a fixed number of screen pixels converted with the current scale, the same idea as SexyTopo's 10 dp.
4. Saved beside the scan as b<start-up>-<scan>.sketch.json in SexyTopo's sub-sketch format (paths, plus empty areas, labels and symbols), with our own header for the scan name, format version, the SexyTopo commit followed, and the view it was drawn in. The raw scan file is never changed.
5. Undo history lives only while drawing. Saving writes the finished set of lines.
6. Opening a saved scan with a drawing shows the lines over the points. Draw again edits them.

### On the computer

- board_link.py --fetch also fetches the .sketch.json files.
- tools/to_sexytopo.py puts a drawing into an existing SexyTopo survey's plan.json as a cross section at a named station, with the angle given or worked out the way SexyTopo does (CrossSectioner). This lets SexyTopo open real scanner drawings now, before the Bluetooth link (stage 6).
- Shared test files. Sketch files saved by SexyTopo that the device's reader must load, and device-written files that SexyTopo must load and show the same. Checked by opening them in SexyTopo, and by a Python check of the format in tools/.

### Steps

1. Drawing screen with plain sketch lines, points collected and drawn, Undo and Clear. No saving. Written 2026-11-20 (firmware/src/sketch.cpp, Draw on the scan screen in place of the Cal button, calibration now only by holding the screen at power-on), to be tried on the board.
2. Finishing a stroke as SexyTopo does (close, simplify, snap). Each copied from the named SexyTopo file. Written 2026-11-20 for plain lines (snap to line ends and close into a loop, joined lines become one, a tap leaves a dot, Douglas-Peucker simplify), with tests/sketch run on the computer (13 checks pass). Clip to Walls and closing outlines come with the other line types. Snap to Lines and its distance are options in SexyTopo, fixed on and 10 px here for now (user 2026-11-20).
3. Save and load the sketch file, show it with the scan, fetch with board_link.py. Written 2026-11-20 (firmware/src/sketch_file.cpp, ArduinoJson 7.4.3 for reading). Saved on Save if changed, revision counted up on each save, removed with its scan, never overwrites its own scan when the flash is full. board_link.py --list shows drawing sizes, --fetch saves scans/board-<name>.sketch.json byte for byte. To be tried on the board.
4. to_sexytopo.py and the shared test files, and a check in SexyTopo on the phone. Written 2026-11-20. tools/to_sexytopo.py adds a drawing to a survey's plan.json as a vertical cross section (angle as CrossSectioner, --facing back, --offset, --replace, backup kept) and --check checks a drawing. tests/sexytopo has a made-up survey and drawing, and test_to_sexytopo.py (16 checks pass). The scan points are not shown in SexyTopo, which needs the SexyTopo side of the link. Checked on the phone 2026-11-22 with a test survey in scans/phone (not in git), both sections in the right place and the right way round.
5. The other line types with a picker, and wall orientation. Written 2026-11-22. All 12 of SexyTopo's line types (firmware/src/sketch.cpp, from LineType.java), saved with SexyTopo's line-type. A Type button between Clear and Cancel opens a picker over the view showing each type with a sample. On the screen walls are wider, rock edges grey, and dashes, ticks, hachures and teeth repeat along the line at a fixed 7 px ornament size (firmware/src/line_style.cpp). Finishing a line follows SketchView.handleLine with Auto-Orientation on. A rock border whose ends nearly meet is closed. Walls are turned by LineOrienter with the station (the scanner, 0, 0) as the only leg, so the passage is always on the side SexyTopo expects. Pit and chimney edges and rock borders drawn round something, alone or closed by a wall, are turned by LoopOrienter. Lines join only lines of the same type, head to tail where direction matters. A typed line under 10 px across is dropped, so a tap leaves a dot only for a plain line. tests/sketch has 25 checks. Clip to Walls (on by default in SexyTopo, a large port of PolygonUtils) and Flip Last Line are left for later. Undo and draw again for now if ticks end up on the wrong side.
6. Redo, then zoom if wanted after use.
