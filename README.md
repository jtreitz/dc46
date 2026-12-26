# DC46

A pixel font for small displays, in two versions: round and square.

| DC46 | DC46 Square |
|---|---|
| ![All the characters of DC46, and a few lines of text set in it](images/dc46.png) | ![The same in DC46 Square](images/dc46_square.png) |

I built **DC46** to be shown on pixel displays, such as small OLEDs and LCDs, without anti-aliasing: every pixel is either on or off. It's meant to be readable and still look retro cool. **DC46** has rounded letters and digits, and is the easier one to read. **DC46 Square** keeps most of its corners and looks more like an old terminal.

- **Mostly 4 x 6 pixels.** Every character fits in 6 pixels of height. Most letters and all the digits are 4 wide, so a running clock doesn't jump about. `I` and most punctuation are narrower, and `M T V W X Y # $ % & * @ ~` are 5 wide.
- **For 100% scale.** One pixel of the font is one pixel of the display. Don't scale it, and leave smoothing off. 
- **All of ASCII, and `°`.** Capitals, digits, punctuation and the space. Lowercase letters are drawn as capitals, so text in any case comes out in capitals, with no gaps.
- **Tight spacing.** There's 1 pixel between characters and 4 between words, and lines are 8 pixels apart. About 25 characters fit across a display 128 pixels wide.

## Files

| DC46 | DC46 Square | For |
|---|---|---|
| [`dc46.bdf`](dc46.bdf) | [`dc46_square.bdf`](dc46_square.bdf) | The source. Many tools and CircuitPython read it directly. |
| [`dc46_gfx.h`](dc46_gfx.h) | [`dc46_square_gfx.h`](dc46_square_gfx.h) | Adafruit GFX and TFT_eSPI (about 855 bytes of flash each) |
| [`dc46_u8g2.h`](dc46_u8g2.h) | [`dc46_square_u8g2.h`](dc46_square_u8g2.h) | u8g2 (about 830 bytes of flash each) |
| [`dc46.ttf`](dc46.ttf) | [`dc46_square.ttf`](dc46_square.ttf) | Mock-ups in design tools and on the web |

## Using it

The examples use DC46. For the square version, include its file and use `DC46Square` (Adafruit GFX, TFT_eSPI) or `dc46_square_u8g2` (u8g2). In design tools it's called DC46 Square.

**Adafruit GFX**

```cpp
#include <Adafruit_GFX.h>
#include "dc46_gfx.h"

display.setFont(&DC46);
display.setCursor(0, 5);              // the row the letters stand on: their top is at 0
display.print("GOOD MORNING! -3\177"); // \177 is the degree sign
```

With TFT_eSPI, use `tft.setFreeFont(&DC46)`.

**u8g2**

```cpp
#include <U8g2lib.h>
#include "dc46_u8g2.h"

u8g2.setFont(dc46_u8g2);
u8g2.drawUTF8(0, 6, "GOOD MORNING! -3°");  // the row under the letters: their top is at 0
```

**TTF**

Set it at 8 px, where one pixel of the font is one pixel of the screen, and turn smoothing off if you can. For an enlarged mock-up use a multiple of 8.

## Changing it

Edit `dc46.bdf` or `dc46_square.bdf`, by hand or in a bitmap font editor, then build the other files from them:

```sh
pip install fonttools   # only for the TTFs
python3 tools/build.py
```

The script expects every character to be 6 pixels high.

## Versions

- **1.0:** The first version.

## License

[MIT](LICENSE)
