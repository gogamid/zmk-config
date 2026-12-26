# Chocofi ZMK configuration

36 keys · Colemak-DH · Eight layers · nice!nano v2 on each half

![Chocofi from above: Colemak-DH with home-row modifiers and six thumb keys](docs/layers/base.svg)

[Try the interactive keyboard](https://gogamid.github.io/#keyboard) · [View all layers](docs/keymap.svg) · [Download tested firmware](https://github.com/gogamid/zmk-config/releases)

## Keymap

Tap for the main label. Hold for the smaller label on Base. On the other layers, `2×` means double-tap and `Toggle` locks or unlocks the layer with one tap.

<details>
<summary>Nav · Hold Space</summary>

![Navigation and Caps Word](docs/layers/nav.svg)

</details>
<details>
<summary>Mouse · Hold Tab</summary>

![Mouse movement, wheel scrolling, navigation and clicks](docs/layers/mouse.svg)

`Wh` scrolls the wheel. The left thumbs click middle, left and right.

</details>
<details>
<summary>Media · Hold Escape</summary>

![Playback, volume, Bluetooth profiles and output selection](docs/layers/media.svg)

**Clear immediately forgets the selected Bluetooth pairing.**

</details>
<details>
<summary>Num · Hold Backspace</summary>

![Numeric keypad](docs/layers/num.svg)

</details>
<details>
<summary>Sym · Hold Enter</summary>

![Symbols](docs/layers/sym.svg)

</details>
<details>
<summary>Fun · Hold Delete</summary>

![Function keys](docs/layers/fun.svg)

</details>
<details>
<summary>Tap · Plain typing</summary>

![Tap layer without hold actions](docs/layers/tap.svg)

Reset the keyboard to leave Tap.

</details>

## Configuration

Based on [Miryoku ZMK](https://github.com/manna-harbour/miryoku_zmk) (Copyright 2021–2023 Manna Harbour) and [the previous personal configuration](https://github.com/gogamid/miryoku_zmk/tree/686232375309283f9daf146d1f9a849655069bb0). No Miryoku wrapper or external behavior modules are required.

- `config/corne.keymap`: all eight layers, exactly 36 physical key bindings each. Colemak-DH, flipped hands, linear Vim-style navigation, Tap, Mouse, Media, Num, Sym and Fun.
- `config/custom_behaviors.dtsi`: 175 ms tap-preferred home-row mods and layer-taps, Base/Tap guards and Caps Word.
- `config/mouse_speed.h`: maximum cursor speed.
- `config/mouse.dtsi`: ZMK cursor acceleration and native scroll defaults.
- `config/corne.conf`: sleep, keyboard name, pointing and Bluetooth battery reporting for both halves. Some hosts display only the central half's battery level.
- `config/west.yml`: upstream ZMK commit pin.
- `build.yaml`: Corne left and right firmware.

The five-column physical layout exposes exactly 36 positions. The electrical matrix retains its original 12-column stride and split offsets to prevent scan aliases. No GPIO wiring changes are made.

## Layer access

Left thumbs (outer to inner): Delete/Fun, Backspace/Num, Enter/Sym.
Right thumbs (inner to outer): Tab/Mouse, Space/Nav, Escape/Media.
Z, X, Dot and slash are ordinary keys. Dedicated Right Alt bindings are removed; both home-row Alt modifiers remain Left Alt for use with EurKEY Next on macOS. Standard EurKEY on other platforms may require Right Alt. Hold a thumb to enter its layer temporarily. While holding a functional layer, tap its current-layer toggle (physical D for NUM/SYM/FUN or H for NAV/MOUSE/MEDIA), then release the thumb. Tap the same toggle again to unlock. Opposite-layer locks are removed. Double tap Base (physical P in right-hand functional layers, L in left-hand functional layers) to return. Tap layer retains the original no-hold behavior; reset the keyboard to exit if locked there.

On Media, Z/X/C/D select Bluetooth profiles 0–3 and V toggles USB/Bluetooth output. To pair a new device, select an empty profile and choose Chocofi in the device's Bluetooth settings. To reuse an occupied profile, select it first, then press `/` once on Media. This immediately clears only the selected pairing. When re-pairing the same device, also forget Chocofi on that device before pairing again.

## Build and flash

Use the Build ZMK firmware workflow in GitHub Actions on main. Download the firmware archive only after both halves build successfully. Flash chocofi_left.uf2 to the left controller and chocofi_right.uf2 to the right controller in UF2 bootloader mode. Keep a working copy of the old firmware. The settings-reset firmware is not built by default. If pairing fails and a reset is necessary, temporarily add a `settings_reset` shield build for `nice_nano//zmk` or follow the official ZMK split troubleshooting guide. A settings reset clears saved settings and pairings.

## Updating the diagrams

`python3 tools/keymap.py` (Python 3.10+) reads `config/corne.keymap` and writes the full diagram, individual layer SVGs and `docs/keymap.json`. The top view follows the [interactive keyboard’s geometry and colors](https://github.com/gogamid/gogamid.github.io/blob/main/keyboard-source.js).

To regenerate and stage the outputs automatically, run `ln -s ../../tools/pre-commit .git/hooks/pre-commit` once in a regular clone with no existing pre-commit hook. Stage keymap edits with `git add` and use `git commit` without a path list. Otherwise, run the generator manually and commit the outputs.

The published homepage reads the JSON from `main`. To refresh its local fallback as well, run `python3 tools/keymap.py --site ../gogamid.github.io` against a homepage checkout containing `keyboard-source.js` and commit `assets/keymap.json` there.

## Validation

Test base typing, all eight home-row modifiers, thumb hold/tap, persistent layer return, mouse movement, all mouse buttons and scrolling, media controls, USB/BLE output and Bluetooth profiles. RGB and external power remain mapped as in the original; their effects depend on hardware support. Extra and Button layers are removed. Editing shortcuts and four unused function-layer keys are unassigned; no workspace shortcuts are added.

See [ZMK keymaps](https://zmk.dev/docs/keymaps), [mouse emulation](https://zmk.dev/docs/keymaps/behaviors/mouse-emulation) and [configuration](https://zmk.dev/docs/config).
