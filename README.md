# Chocofi ZMK configuration

Native ZMK baseline for a 36-key Chocofi with nice!nano v2 on each half.
Based on [Miryoku ZMK](https://github.com/manna-harbour/miryoku_zmk) (Copyright 2021–2023 Manna Harbour) and [the previous personal configuration](https://github.com/gogamid/miryoku_zmk/tree/686232375309283f9daf146d1f9a849655069bb0). No Miryoku wrapper or external behavior modules are required.

## Configuration

- `config/corne.keymap`: all eight layers, exactly 36 physical key bindings each. Colemak-DH, flipped hands, linear Vim-style navigation, Tap, Mouse, Media, Num, Sym and Fun.
- `config/custom_behaviors.dtsi`: 175 ms tap-preferred home-row mods and layer-taps, Base/Tap guards and native layer toggles, Bluetooth clear shortcuts, Caps Word and output selection.
- `config/corne.conf`: sleep, keyboard name and pointing support. Mouse tuning uses native ZMK behaviors in `config/corne.keymap`. High-resolution scrolling remains disabled.
- `config/west.yml`: upstream ZMK commit pin.
- `build.yaml`: Corne left and right firmware.

The five-column physical layout exposes exactly 36 positions. The electrical matrix retains its original 12-column stride and split offsets to prevent scan aliases. No GPIO wiring changes are made.

## Layer access

Left thumbs (outer to inner): Delete/Fun, Backspace/Num, Enter/Sym.
Right thumbs (inner to outer): Tab/Mouse, Space/Nav, Escape/Media.
Z, X, Dot and slash are ordinary keys. Dedicated Right Alt bindings are removed; both home-row Alt modifiers remain Left Alt for use with EurKEY Next on macOS. Standard EurKEY on other platforms may require Right Alt. Hold a thumb to enter its layer temporarily. While holding a functional layer, tap its current-layer toggle (physical D for NUM/SYM/FUN or H for NAV/MOUSE/MEDIA), then release the thumb. Tap the same toggle again to unlock. Opposite-layer locks are removed. Double tap Base (physical P in right-hand functional layers, L in left-hand functional layers) to return. Tap layer retains the original no-hold behavior; reset the keyboard to exit if locked there.

## Build and flash

Use the Build ZMK firmware workflow in GitHub Actions on main. Download the firmware archive only after both halves build successfully. Flash chocofi_left.uf2 to the left controller and chocofi_right.uf2 to the right controller in UF2 bootloader mode. Keep a working copy of the old firmware. The settings-reset firmware is not built by default. If pairing fails and a reset is necessary, temporarily add a `settings_reset` shield build for `nice_nano//zmk` or follow the official ZMK split troubleshooting guide. A settings reset clears saved settings and pairings.

## Mouse tuning experiment

The first test used upstream defaults (movement 600, linear acceleration over 300 ms, scroll 10, constant speed). The second test uses movement 1200, quadratic acceleration over 250 ms, scroll 30, linear acceleration over 300 ms and the default 16 ms event interval. Physical C and D on the mouse layer send End and Home, respectively, for application-dependent page navigation. All other bindings and typing behaviors are unchanged. Compare with the first test using the same host mouse settings.

## Validation

Test base typing, all eight home-row modifiers, thumb hold/tap, persistent layer return, mouse movement, all mouse buttons and scrolling, media controls, USB/BLE output and Bluetooth profiles. RGB and external power remain mapped as in the original; their effects depend on hardware support. Extra and Button layers are removed. Editing shortcuts and four unused function-layer keys are unassigned; no workspace shortcuts are added.

See [ZMK keymaps](https://zmk.dev/docs/keymaps), [mouse emulation](https://zmk.dev/docs/keymaps/behaviors/mouse-emulation) and [configuration](https://zmk.dev/docs/config).
