"""Recheck the saved KiCad files. Never regenerates the design.

Usage: python check.py [--cli PATH_TO_KICAD_CLI] [--export]
KiCad 9.0.6 tested. --export replaces the SVG schematic and keypad-only plots.
"""

import argparse
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from board import BASE, NETS, Board


def netlist_check(path, board):
    desired = {"/" + net: {(p.ref, str(p.pin)) for p in board.pads if p.net == net} for net in NETS}
    actual = {
        node.get("name"): {(p.get("ref"), p.get("pin")) for p in node.findall("node")}
        for node in ET.parse(path).findall("./nets/net")
    }
    assert desired == actual, "Schematic connections differ from the intended pinout."
    print(f"Netlist checked: {len(actual)} nets, {sum(map(len, actual.values()))} contacts.")


def plots_check(directory, board):
    def gerber(pattern):
        return next(directory.glob(pattern)).read_text(encoding="utf-8")

    job = json.loads(gerber("*.gbrjob"))
    assert job["GeneralSpecs"]["BoardThickness"] == 0.8
    assert job["GeneralSpecs"]["LayerNumber"] == 2
    assert len(job["FilesAttributes"]) == 7
    for entry in job["FilesAttributes"]:
        assert (directory / entry["Path"]).is_file()
    assert gerber("*.gtp").count("D03*") == len(board.pads) - 24
    assert gerber("*.gts").count("D03*") == len(board.pads)
    assert gerber("*.gbs").count("D03*") == 0
    drill = gerber("*.drl")
    assert "METRIC" in drill and "C0.300" in drill
    holes = {(float(x), -float(y)) for x, y in re.findall(r"^X([\d.]+)Y(-[\d.]+)", drill, re.MULTILINE)}
    assert holes == {(via.x, via.y) for via in board.vias}
    print("Checked 7 Gerbers, 45 drill coordinates, solder mask and paste counts.")


def main():
    if not __debug__:
        raise RuntimeError("Do not disable Python assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="kicad-cli")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--font", default="Microsoft YaHei")
    args = parser.parse_args()
    design = Board().build()
    print(design.verify())

    def cli(*params):
        subprocess.run([args.cli, *params], check=True, cwd=BASE)

    cli("version")
    cli("sch", "erc", "--severity-all", "--exit-code-violations", "-o", "erc.rpt", "keypad.kicad_sch")
    cli(
        "pcb",
        "drc",
        "--schematic-parity",
        "--all-track-errors",
        "--severity-all",
        "--exit-code-violations",
        "-o",
        "drc.rpt",
        "keypad.kicad_pcb",
    )
    with tempfile.TemporaryDirectory(prefix="KP21-") as folder:
        directory = Path(folder)
        netlist = directory / "netlist.xml"
        cli("sch", "export", "netlist", "--format", "kicadxml", "-o", netlist, "keypad.kicad_sch")
        netlist_check(netlist, design)
        if args.export:
            cli(
                "sch",
                "export",
                "svg",
                "--default-font",
                args.font,
                "-o",
                folder + os.sep,
                "keypad.kicad_sch",
            )
            plots = directory / "plots"
            plots.mkdir()
            cli(
                "pcb",
                "export",
                "gerbers",
                "--layers",
                "F.Cu,B.Cu,F.Silkscreen,F.Mask,B.Mask,F.Paste,Edge.Cuts",
                "-o",
                str(plots) + os.sep,
                "keypad.kicad_pcb",
            )
            cli("pcb", "export", "drill", "-o", str(plots) + os.sep, "keypad.kicad_pcb")
            plots_check(plots, design)
            with ZipFile(BASE / "keypad-EVT-A.zip", "w", ZIP_DEFLATED) as archive:
                for path in sorted(plots.iterdir()):
                    archive.write(path, path.name)
            (BASE / "keypad.svg").write_bytes((directory / "keypad.svg").read_bytes())


if __name__ == "__main__":
    main()
