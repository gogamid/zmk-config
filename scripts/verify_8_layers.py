#!/usr/bin/env python3
"""Compare two trusted Zephyr builds by resolved settings, not source names."""
import argparse
import difflib
import hashlib
import json
import pickle
from pathlib import Path

from devicetree import edtlib

LAYERS = ["Base", "Extra", "Tap", "Button", "Nav", "Mouse", "Media", "Num", "Sym", "Fun"]
# The six unused outer Corne positions do not exist on a Chocofi.
PHYSICAL = [r * 256 + c for r in range(3) for c in range(1, 11)]
PHYSICAL += [3 * 256 + c for c in range(3, 9)]
ABSENT = {r * 256 + c for r in range(3) for c in (0, 11)}
IGNORE_META = {"label", "display-name", "phandle", "linux,phandle"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prop(node, name, default=None):
    item = node.props.get(name)
    return item.val if item is not None else default


def is_behavior(node):
    return any(c.startswith("zmk,behavior-") for c in node.compats)


def canonical(value, stack=()):
    if isinstance(value, edtlib.ControllerAndData):
        return {
            "controller": canonical(value.controller, stack),
            "data": canonical(value.data, stack),
        }
    if isinstance(value, edtlib.Node):
        if is_behavior(value):
            if value.path in stack:
                raise ValueError(f"Recursive behavior: {value.path}")
            # Labels, node names and numerical phandles are not behavior parameters.
            return properties(value, stack + (value.path,))
        return {"node": value.path}
    if isinstance(value, dict):
        return {k: canonical(v, stack) for k, v in sorted(value.items())}
    if isinstance(value, (tuple, list)):
        return [canonical(v, stack) for v in value]
    if isinstance(value, bytes):
        return value.hex()
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f"Unsupported resolved property type: {type(value)}")


def properties(node, stack=()):
    require(node is not None, "Missing resolved devicetree node")
    return {
        "compatible": list(node.compats),
        "status": node.status,
        "properties": {
            name: canonical(p.val, stack)
            for name, p in sorted(node.props.items())
            if name not in IGNORE_META
        },
    }


def read_kconfig(path):
    result = {}
    for line in path.read_text().splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            result[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            result[line[2:-11]] = "n"
    require(bool(result), f"Empty Kconfig: {path}")
    return result


def no_action(binding):
    return binding.controller.compats == ["zmk,behavior-none"]


def load(build, half, expected_layers):
    zephyr = build / "zephyr"
    # This pickle is generated locally by Zephyr in this CI job.
    with (zephyr / "edt.pickle").open("rb") as f:
        edt = pickle.load(f)

    layout = edt.chosen_node("zmk,physical-layout")
    require(layout is not None, "No selected physical layout")
    transform = prop(layout, "transform")
    require(transform is not None, "No matrix transform")
    coords = prop(transform, "map")
    columns = prop(transform, "columns")
    row_offset = prop(transform, "row-offset", 0)
    col_offset = prop(transform, "col-offset", 0)
    require(len(coords) == len(set(coords)), "Duplicate matrix coordinates")
    require(set(coords) in (set(PHYSICAL), set(PHYSICAL) | ABSENT),
            f"Unexpected matrix positions: {coords}")
    require(row_offset == 0 and col_offset == (0 if half == "left" else 6),
            f"Unexpected split matrix offsets: {row_offset}, {col_offset}")

    # Reproduce ZMK's actual matrix lookup index (row * columns + column).
    lookup = {}
    for i, coord in enumerate(coords):
        index = (coord >> 8) * columns + (coord & 255)
        require(index not in lookup, "Matrix lookup collision")
        lookup[index] = i
    for coord in PHYSICAL:
        index = (coord >> 8) * columns + (coord & 255)
        require(coords[lookup[index]] == coord, f"Wrong lookup for {coord}")

    keymap = edt.get_node("/keymap")
    layers = list(keymap.children.values())
    require([prop(n, "display-name") for n in layers] == expected_layers,
            "Unexpected layer names or order")

    actions = {}
    for name, node in zip(expected_layers, layers):
        bindings = prop(node, "bindings")
        require(len(bindings) == len(coords), f"{name}: binding count mismatch")
        by_coord = dict(zip(coords, bindings))
        for coord in ABSENT & set(coords):
            require(no_action(by_coord[coord]), f"{name}: nonempty unused position {coord}")
        require(not prop(node, "sensor-bindings", []), f"{name}: unexpected sensor bindings")
        actions[name] = {
            f"{coord >> 8},{coord & 255}": canonical(by_coord[coord])
            for coord in PHYSICAL
        }

    scan = edt.chosen_node("zmk,kscan")
    listeners = {}
    for node in edt.nodes:
        if node.name in ("mmv_input_listener", "msc_input_listener", "mkp_input_listener"):
            listeners[node.name] = properties(node)
    require(len(listeners) == 3, "Missing pointing input listener")

    # Record layout differences separately; absent switches are not exercised.
    layout_info = {
        "physical_layout": layout.path,
        "matrix_columns": columns,
        "matrix_positions": len(coords),
        "matrix_row_offset": row_offset,
        "matrix_col_offset": col_offset,
        "unused_scan_aliases": {
            f"{coord >> 8},{coord & 255}": coords[lookup[index]]
            for coord in sorted(ABSENT)
            if (index := (coord >> 8) * columns + (coord & 255)) in lookup
            and coords[lookup[index]] != coord
        },
    }
    uf2 = zephyr / "zmk.uf2"
    return {
        "actions": actions,
        "kconfig": read_kconfig(zephyr / ".config"),
        "scan": properties(scan),
        "pointing_listeners": listeners,
        "layout": layout_info,
        "uf2_sha256": hashlib.sha256(uf2.read_bytes()).hexdigest(),
    }


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def diff(a, b):
    return "".join(difflib.unified_diff(
        json.dumps(a, indent=2, sort_keys=True).splitlines(keepends=True),
        json.dumps(b, indent=2, sort_keys=True).splitlines(keepends=True),
        fromfile="Miryoku", tofile="Native",
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--new", type=Path, required=True)
    parser.add_argument("--half", choices=("left", "right"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    remaining = [n for n in LAYERS if n not in ("Extra", "Button")]
    old, new = load(args.old, args.half, LAYERS), load(args.new, args.half, remaining)
    write_json(args.out / "old.json", old)
    write_json(args.out / "new.json", new)

    def normalize(value):
        if isinstance(value, list):
            return [normalize(v) for v in value]
        if isinstance(value, dict):
            result = {k: normalize(v) for k, v in value.items()}
            controller = value.get("controller", {})
            compats = controller.get("compatible", []) if isinstance(controller, dict) else []
            data = result.get("data", {})
            if any(c in compats for c in ("zmk,behavior-momentary-layer", "zmk,behavior-to-layer", "zmk,behavior-toggle-layer")) or (
                "zmk,behavior-hold-tap" in compats and any(
                    "zmk,behavior-momentary-layer" in str(v) for v in controller.get("properties", {}).get("bindings", [])
                )
            ):
                if "param1" in data:
                    data["param1"] = remaining.index(LAYERS[data["param1"]])
            return result
        return value

    removed = {name: set() for name in remaining}
    for name in ("Nav", "Mouse", "Media"):
        removed[name].add("0,8")
    for name in ("Num", "Sym", "Fun"):
        removed[name].add("0,3")
    for name in ("Nav", "Mouse"):
        removed[name].update(f"2,{c}" for c in range(1, 6))
    removed["Fun"].update(("0,6", "1,6", "2,6", "3,8"))
    matches = {}
    mismatches = []
    # Use existing plain Tap bindings for Z and slash, and an existing no-op as reference.
    none = old["actions"]["Nav"]["0,6"]
    for layer in remaining:
        matches[layer] = 0
        for coord, actual in new["actions"][layer].items():
            if coord in removed[layer]:
                expected = none
            elif layer == "Base" and coord in ("2,1", "2,10"):
                expected = old["actions"]["Tap"][coord]
            else:
                expected = normalize(old["actions"][layer][coord])
            if expected == actual:
                matches[layer] += 1
            else:
                mismatches.append({"layer": layer, "coord": coord, "expected": expected, "actual": actual})
    write_json(args.out / "mismatches.json", mismatches)
    print(json.dumps(mismatches, indent=2))
    checks = {
        "all_288_expected_bindings_and_behaviors": sum(matches.values()) == 288 and not mismatches,
        "all_resolved_kconfig_symbols": old["kconfig"] == new["kconfig"],
        "matrix_scan_properties": old["scan"] == new["scan"],
        "exact_36_key_layout": old["layout"] == new["layout"] and new["layout"]["matrix_positions"] == 36,
        "no_unused_scan_aliases": not new["layout"]["unused_scan_aliases"],
        "pointing_input_listeners": old["pointing_listeners"] == new["pointing_listeners"],
    }
    for section in ("actions", "kconfig", "scan", "pointing_listeners"):
        delta = diff(old[section], new[section])
        (args.out / f"{section}.diff").write_text(delta)
        if delta:
            print(f"\n--- {section} ---\n{delta}")
    result = {
        "half": args.half, "matches_by_layer": matches,
        "matched_bindings": sum(matches.values()), "checks": checks,
        "old_layout": old["layout"], "new_layout": new["layout"],
        "identical_uf2_bytes": old["uf2_sha256"] == new["uf2_sha256"],
        "old_uf2_sha256": old["uf2_sha256"], "new_uf2_sha256": new["uf2_sha256"],
        "scope": "Resolved populated switch bindings, recursively referenced behavior properties, Kconfig, scanner and mouse listeners. Does not prove runtime or complete binary equivalence.",
    }
    write_json(args.out / "summary.json", result)
    print(json.dumps(result, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
