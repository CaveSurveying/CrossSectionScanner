// Display and touch for the LCDwiki E32R35T, 3.5" TN ST7796, touch on the display's SPI bus (lcdwiki.com)
#pragma once
#include <LovyanGFX.hpp>

namespace cyd {
using Panel = lgfx::Panel_ST7796;
constexpr int WIDTH = 320, HEIGHT = 480;
constexpr float DIAGONAL_INCHES = 3.5;
constexpr int PIN_MISO = 12, PIN_BL = 27;
constexpr bool INVERT_COLOURS = false;  // TN panel, to be checked by eye
constexpr bool BGR_ORDER = false;       // RGB, checked by eye 2026-12-02 (BGR swapped red and blue)
// Portrait with the USB at the top. The TN panel's colours wash out seen from the other side
// (2026-12-02), blue pale and orange yellow, and LCDwiki's gamma or a colour curve made no difference.
constexpr int ROTATION = 2;
constexpr int PIN_SCK = 14, PIN_MOSI = 13, PIN_CS = 15, PIN_DC = 2;
constexpr int PIN_T_CS = 33, PIN_T_IRQ = 36;
// Square root at compile time (Newton's method)
constexpr float sqrtNewton(float v, float guess, int steps = 20) {
  return steps == 0 ? guess : sqrtNewton(v, (guess + v / guess) / 2, steps - 1);
}
// Pixels per inch, from the panel's size
constexpr float DPI = sqrtNewton(WIDTH * WIDTH + HEIGHT * HEIGHT, HEIGHT) / DIAGONAL_INCHES;
// A physical size in pixels, so layout sizes are in millimetres
constexpr int mmToPx(float mm) { return (int)(mm * DPI / 25.4f + 0.5f); }

// Raw touch to screen pixels, x = a rx + b ry + c, y = d rx + e ry + f
struct TouchCalibration {
  float a, b, c, d, e, f;
};

class Display : public lgfx::LGFX_Device {
  Panel panel;
  lgfx::Bus_SPI bus;
  lgfx::Touch_XPT2046 touch;
  TouchCalibration cal;

 public:
  Display();

  // Backlight on, panel the right way up, touch calibration loaded.
  // Calibrates first (unless told not to) if none is stored or the screen is held at power-on.
  void start(bool allowCalibration = true);

  // Raw touch reading, false when not touched
  bool touchedRaw(int &rx, int &ry, int *pressure = nullptr);
  // Touch position in portrait screen pixels, false when not touched
  bool touchedAt(int &x, int &y, int *rawX = nullptr, int *rawY = nullptr);

  // Five cross touch calibration, saved on the board. Repeats until the centre check passes.
  void calibrateTouch();
  const TouchCalibration &touchCalibration() const { return cal; }
  // Show a cross, wait for a steady press on it and return the raw position (as calibration does)
  void readTouchTarget(int x, int y, float &rx, float &ry);
};
}  // namespace cyd
