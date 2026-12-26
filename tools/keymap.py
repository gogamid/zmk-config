"""Export the Chocofi's flat ZMK binding lists to a diagram and website data."""
import argparse
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = dict(zip(
    "SQT COMMA DOT SLASH LBKT RBKT EQUAL SEMI BSLH GRAVE MINUS LBRC RBRC AMPS ASTRK LPAR RPAR PLUS DLLR PRCNT CARET COLON PIPE EXCL AT HASH TILDE UNDER".split(),
    "',./[]=;\\`−{}&*()+$%^:|!@#~_",
    strict=True,
))
LABELS.update(
    LGUI="GUI", LALT="Alt", LCTRL="Ctrl", LSHFT="Shift", DEL="Del", BSPC="Bksp",
    RET="Enter", SPACE="Space", ESC="Esc", TAB="Tab", PG_DN="PgDn", PG_UP="PgUp",
    LEFT="←", DOWN="↓", UP="↑", RIGHT="→", C_PREV="Prev", C_NEXT="Next",
    C_VOL_DN="Vol−", C_VOL_UP="Vol+", C_MUTE="Mute", C_PP="Play", C_STOP="Stop",
    RGB_EFF="FX", RGB_HUI="Hue+", RGB_SAI="Sat+", RGB_BRI="Bri+", RGB_TOG="RGB",
    EP_TOG="Power", MB1="Btn1", MB2="Btn2", MB3="Btn3", OUT_TOG="Out",
    BT_CLR="Clear",
)


def label(code):
    if re.fullmatch(r"N\d", code):
        return code[1:]
    return LABELS.get(code, code.title())


def key(binding):
    behavior, *args = binding.split()
    result = {"binding": binding}
    if behavior in ("&hm", "&layer_tap"):
        result.update(label=label(args[1]), hold=label(args[0]))
        if behavior == "&layer_tap":
            result["target"] = args[0].title()
    elif behavior in ("&lock_base", "&lock_tap", "&tog"):
        target = (args[0] if args else behavior[6:]).title()
        result.update(label=target, target=target, gesture="toggle" if args else "double")
    elif behavior in ("&mmv", "&msc"):
        result["label"] = ("Wh" if behavior == "&msc" else "") + label(args[0].split("_")[1])
    elif behavior == "&bt" and args[0] == "BT_SEL":
        result["label"] = "BT" + args[1]
    elif behavior in ("&kp", "&mkp", "&bt", "&out", "&rgb_ug", "&ext_power"):
        result["label"] = label(args[0])
    else:
        result["label"] = {"&none": "", "&bootloader": "Boot", "&caps_or_word": "CapsW"}[behavior]
    return result


def layers():
    source = (ROOT / "config/corne.keymap").read_text()
    source = re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.S)
    for name, bindings in re.findall(r'display-name\s*=\s*"([^"]+)";\s*bindings\s*=\s*<([^>]+)>', source):
        keys = [key(" ".join(b.split())) for b in re.findall(r"&[^&]+", bindings)]
        if len(keys) != 36:
            raise ValueError(f"{name}: expected 36 keys")
        yield name, keys


def positions():
    # Chocofi PCB switch centers in mm, in ZMK order. Mirror the right hand.
    for row in range(3):
        for col in range(10):
            i = min(col, 9-col)
            y = (-18.6, -30.6, -36.6, -29.98, -27.6)[i]
            yield (119.09-18*i) * (-1 if col < 5 else 1), y+17*row, 0
    for col in range(6):
        x, y, angle = [(70.99, 23.99, 0), (50.94, 26.58, 15), (30.34, 29.79, 30)][min(col, 5-col)]
        yield (-x, y, angle) if col < 3 else (x, y, -angle)


def definitions():
    # Top projection of the case, controller panels and sculpted keys in
    # gogamid.github.io/keyboard-source.js. Coordinates are in millimetres.
    yield '<defs>'
    for name, stops in {
        "olive": ["61693f", "47512d", "394323"],
        "panel": ["373939", "202325", "2b2e2f"],
        "rim": ["50524f", "323432", "242523", "353634", "151614"],
        "dish": ["121312", "191a19", "222422"],
    }.items():
        yield f'<linearGradient id="{name}" x2="0" y2="1">'
        for i, color in enumerate(stops):
            yield f'<stop offset="{i/(len(stops)-1)}" stop-color="#{color}"/>'
        yield '</linearGradient>'
    yield '''<g id="case" transform="translate(-205 -89)">
<path d="M77 62H95V50H113V44H131V50.5H149V53H188.5V112L175 134.2 160 126 143 121.5H124.5L112.5 101H95V113H77Z"
  fill="url(#olive)" stroke="#798254" stroke-width="2" stroke-linejoin="round" paint-order="stroke"/>
<rect x="168" y="55.5" width="18.8" height="43" rx="2" fill="url(#panel)" stroke="#111518" stroke-width=".8"/>
<rect x="170.4" y="61.5" width="14" height="19" rx="1" fill="#111516"/>
<path d="M173.4 71v-3.5m2 3.5v-6.5m2 6.5v-8m2 8v-5m2 5v-3" stroke="#c2d38c" stroke-width="1.2" stroke-linecap="round"/>
<path d="M173 84h9m-9 1.4h9m-9 1.4h9m-9 1.4h9m-9 1.4h9" stroke="#111518" stroke-width=".6"/>
<rect x="176.4" y="93" width="2" height=".8" rx=".4" fill="#d3ec9a"/>'''
    for x in (170.4, 184.4):
        for y in (58.5, 95.5):
            yield f'<circle cx="{x}" cy="{y}" r=".7" fill="#161817" stroke="#999" stroke-width=".4"/>'
    yield '</g>'
    for name, h in (("cap", 15.55), ("thumb", 23.6)):
        yield f'<g id="{name}">'
        for inset, fill in ((-.35, "#10110e"), (.5, "#585a57"), (.8, "url(#rim)"), (1.55, "url(#dish)")):
            w, height = 16.6-2*inset, h-2*inset
            yield f'<rect x="{-w/2}" y="{-height/2}" width="{w}" height="{height}" rx="2.2" fill="{fill}"/>'
        yield '</g>'
    yield '</defs>'


def diagram(data):
    step = 132 if len(data) > 1 else 118
    yield f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="-144 0 288 {step*len(data)}" font-family="Arial,sans-serif" text-anchor="middle" font-weight="600" fill="#fafbf7">'
    yield f'<title>Chocofi · {escape(", ".join(data))}</title>'
    yield from definitions()
    yield '<rect x="-144" width="100%" height="100%" rx="4" fill="#111314"/>'
    for n, (name, keys) in enumerate(data.items()):
        yield f'<g transform="translate(0 {step*n+step-61})">'
        if len(data) > 1:
            yield f'<text y="-57" font-size="6" fill="#bcdf8f">{escape(name)}</text>'
        for side, title in ((1, "ZMK"), (-1, name.upper())):
            yield f'<g transform="rotate({side*9} {-side*72} 0)">'
            yield f'<use xlink:href="#case" transform="scale({side} 1)"/>'
            yield f'<text x="{-side*27.6}" y="-11.7" font-size="2.8">{escape(title)}</text></g>'
        for (x, y, angle), k in zip(positions(), keys, strict=True):
            side = 1 if x < 0 else -1
            cap = "thumb" if abs(angle) == 30 else "cap"
            sub = {"toggle": "Toggle", "double": "2×"}.get(k.get("gesture"), k.get("hold", ""))
            text = k["label"]
            size = {1: 6, 2: 5, 3: 4.5, 4: 4}.get(len(text), 3.5)
            yield f'<g transform="rotate({side*9} {-side*72} 0) translate({x:.2f} {y:.2f}) rotate({angle})"><title>{escape(k["binding"])}</title>'
            yield f'<use xlink:href="#{cap}"/>'
            if text:
                yield f'<text y="{size*.35-(1.9 if sub else 0):.2f}" font-size="{size}">{escape(text)}</text>'
            if sub:
                yield f'<text y="4.3" font-size="3.3" fill="#c6cfae">{escape(sub)}</text>'
            yield '</g>'
        yield '</g>'
    yield '</svg>'


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, help="Also update the homepage checkout")
    args = parser.parse_args()
    data = dict(layers())
    if "Base" not in data:
        parser.error("No Base layer found")
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "keymap.svg").write_text("\n".join(diagram(data)) + "\n")
    (docs / "layers").mkdir(exist_ok=True)
    for name, keys in data.items():
        (docs / "layers" / f"{name.lower()}.svg").write_text("\n".join(diagram({name: keys})) + "\n")
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    (docs / "keymap.json").write_text(payload)
    if args.site:
        if not (args.site / "keyboard-source.js").is_file():
            parser.error("Expected the homepage checkout containing keyboard-source.js")
        (args.site / "assets/keymap.json").write_text(payload)
