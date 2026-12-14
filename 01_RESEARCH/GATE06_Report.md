# GATE 06: Electronics Approval

Generator: `04_CAD_MODELS/scripts/build_gate06.py`. It also writes the firmware's `zones.h`, so pins, currents and caps have one source.

## Outputs
| File | Content |
|---|---|
| `06_ELECTRONICS/SARA_150_ELECTRONICS.xlsx` | **Zones_Power** (per-zone current, power, cap, wire, voltage drop + system totals), **LED_Schedule** (LED001–LED062), **Pin_Assignment**, **Connectors** |
| `06_ELECTRONICS/Circuit_Diagram.pdf` | EL-BLK block diagram · EL-SCH schematic (input protection, driver channel ×12, lamp string) · EL-WIR wiring routes on the base plan |
| `06_ELECTRONICS/Firmware/SARA_150_FIRMWARE/` | `SARA_150_FIRMWARE.ino` + generated `zones.h` + `button.h` |
| `05_MATERIALS/SARA_150_BOM.xlsx` | BOM-10/11 allowances replaced by 19 itemised parts |

## Design decisions
- **Controller: ESP32-DevKitC (WROOM-32E).**
  - It has 16 LEDC PWM channels; this design uses 12.
  - Wi-Fi gives a local web UI with no cloud service.
  - Nano and Uno have too few PWM pins and no Wi-Fi. A Pico W would also work, but the ESP32 has more PWM headroom.
- **12 channels:** LIGHT-01…08, with hotel rooms split into 3 floor bands (04A F6–9, 04B F10–13, 04C F14–18), plus 2 spare channels. Each channel switches on and off independently.
- **LEDs:**
  - Zones use 12 V 2835 strip, 120 LED/m, CRI > 90. One 25 mm cut unit (3 LEDs) lights each hotel room, since the bay is 26.7 mm.
  - Colour temperatures:

    | Zone | Colour temperature |
    |---|---|
    | Hotel rooms and public floors | 2700K |
    | Lobby, interiors, facade | 3000K |
    | Exhibition | 4000K |
  - Site lamps are 0603 pre-wired LEDs, 3 in series + 330 Ω on 12 V (9.1 mA, 27 mW).
- **Driver:** AO3400A low-side MOSFET per channel, with 220 Ω gate resistor and 100 kΩ pull-down. Every output stays OFF during boot. No LED is driven from a GPIO.

## Power
| | Current | Power |
|---|---:|---:|
| All LEDs at 100% (fault case) | 7.64 A | 92 W |
| All channels at firmware caps (hotel 25%, hotel public 35%, others 40%) | 2.42 A | 29 W |
| Firmware global budget | 2.50 A | 30 W |
| **Max normal load incl. logic** | **2.54 A** | **30 W = 51% of a 12 V 5 A PSU** |

- **Worst wire drop:** 2.4% (L04C, 26 AWG, at 100%); at caps it is < 1%.
- **Main lead:** 20 AWG, 0.08 V drop.
- **Fault protection:** if firmware fails at 100%, the load is 7.6 A, which exceeds the PSU's 5 A rating. The PSU's overcurrent protection or the 5 A slow fuse then trips. This failure is safe.
- **Why a 5 A PSU:** it covers normal load with a 49% margin and is not oversized.

## Firmware features
- **Modes:** 7 total. OFF, NORMAL, EXHIBITION, HOTEL NIGHT (floor bands drift randomly), EXTERIOR, ALL ON, SEQUENTIAL demo.
- **Dimming and fades:** 5 kHz 10-bit PWM (no flicker on phone cameras), about 1 s fades.
- **Current limits:** per-zone hard cap, plus a global current-budget limiter.
- **Buttons:** debounced. Short press = next mode, long press = off; the second button cycles master dim 100/60/30%.
- **Web UI:** Wi-Fi AP `SARA150` (change the password in the sketch) at http://192.168.4.1 for modes, per-zone on/off and master level.
- **Serial control:** 115200 baud.
- **Error handling:**
  - A PWM attach failure marks only that zone and makes the status LED blink.
  - If the Wi-Fi AP fails, the model keeps running on the buttons.
  - Web arguments are range-checked.
- **Compatibility:** the LEDC calls are wrapped to work with both arduino-esp32 **2.0.x and 3.x** APIs.

**Setup and flashing:**
1. In Arduino IDE 2.x, add the Espressif boards URL and install "esp32 by Espressif".
2. Select board **ESP32 Dev Module**.
3. Open the sketch folder and upload over USB.
4. Serial Monitor at 115200 should print `[wifi] AP SARA150 up`.

## Problems found
1. ~~Firmware not compiled~~ **RESOLVED 2026-12-11:** compiled with arduino-cli 1.6.0 + esp32 core **4.0.0**, FQBN `esp32:esp32:esp32`, `--warnings all`: **0 errors, 0 warnings**. Flash 1,016,378 B (77%), RAM 50,768 B (15%). Fix needed on the way: the `Button` struct moved to `button.h` (Arduino auto-prototype ordering). The core 2.0.x branch of the LEDC wrapper is not compile-tested; use core ≥ 3. Not yet tested on real hardware (Gate 11).
2. **Heat:** about 12 W of hotel LEDs inside the acrylic tower at caps. Add 4 × Ø3 vent holes in the F5 cladding and the roof parapet, and in the Gate 11 test check that slab temperature stays below 45 °C after 30 min.
3. **Podium LED positions** (L01–L03) are fixed per zone only. Exact positions need the podium interior plans (open since Gate 03).
4. **GPIO16/17 are PSRAM pins on WROVER modules.** The BOM therefore specifies WROOM-32E.

## Gate result
**Passes.** Firmware compile verified (rule 10 met). The circuit, current, power, voltage drop, pin map, connectors and BOM are consistent, and they come from one generator.

**Next (Gate 07, Fabrication):** sheet nesting / laser DXFs per material, final purchase quantities (fixes the acrylic over-count), tolerance table and assembly drawings.
