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
            y = (-17.6, -29.6, -35.6, -28.98, -26.6)[i]
            yield (114.09-18*i) * (-1 if col < 5 else 1), y+17*row, 0
    for col in range(6):
        x, y, angle = [(65.99, 24.99, 0), (45.94, 27.58, 15), (25.34, 30.79, 30)][min(col, 5-col)]
        yield (-x, y, angle) if col < 3 else (x, y, -angle)


def diagram(data):
    height = 68 + 245*((len(data)+1)//2)
    yield f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 {height}" font-family="system-ui,sans-serif" fill="#eef2ff">'
    yield '<title>Chocofi · 36 keys</title>'
    yield '<rect width="100%" height="100%" fill="#101620"/>'
    yield '<text x="30" y="35" font-size="21" font-weight="bold">Chocofi</text>'
    yield '<text x="1250" y="35" text-anchor="end" font-size="15">Lower label: hold  ·  2×: double-tap  ·  Toggle: tap once  ·  Wh: scroll</text>'
    for n, (name, keys) in enumerate(data.items()):
        color = ("#91efd0", "#d0a6ff", "#63dfeb", "#87b8ff", "#ff8fc2", "#ffbd70", "#ba99ff", "#ff917e")[n % 8]
        yield f'<g transform="translate({320+640*(n%2)} {194+245*(n//2)})">'
        yield f'<text x="-290" y="-116" font-size="19" font-weight="600" fill="{color}">{escape(name)}</text>'
        for (x, y, angle), k in zip(positions(), keys, strict=True):
            sub = {"toggle": "Toggle", "double": "2×"}.get(k.get("gesture"), k.get("hold", ""))
            text = escape(k["label"])
            yield f'<g transform="translate({x*2.35:.1f} {y*2.35:.1f})" text-anchor="middle"><title>{escape(k["binding"])}</title>'
            yield f'<rect transform="rotate({angle})" x="-19.5" y="-18" width="39" height="36" rx="6" fill="#202c3c" stroke="{color}" stroke-opacity="{.55 if text else .1}"/>'
            yield f'<text y="{0 if sub else 5}" font-size="{11 if len(k["label"])>4 else 14}">{text}</text>'
            if sub:
                yield f'<text y="12" font-size="10" fill="{color}">{escape(sub)}</text>'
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
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    (docs / "keymap.json").write_text(payload)
    if args.site:
        if not (args.site / "keyboard-source.js").is_file():
            parser.error("Expected the homepage checkout containing keyboard-source.js")
        (args.site / "assets/keymap.json").write_text(payload)
