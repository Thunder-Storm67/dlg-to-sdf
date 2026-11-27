#!/usr/bin/env python3
"""
dlg_to_sdf.py
 
Batch-convert AutoDock 4 docking log files (.dlg) into:
  1. an SDF with all docked poses,
  2. an SDF with only the best pose (lowest estimated free energy of binding),
  3. a PDB of the best pose.
 
Conversion is done with Open Babel (obabel), which must be installed.
"""
 
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
 
ENERGY_RE = re.compile(r"Estimated Free Energy of Binding\s*=\s*([-+]?\d+\.\d+)")
 
 
def find_obabel(user_path=None):
    """Locate the obabel executable, or exit with a helpful message."""
    candidate = user_path or shutil.which("obabel")
    if candidate and (Path(candidate).is_file() or shutil.which(candidate)):
        return candidate
    sys.exit(
        "Error: Open Babel (obabel) was not found.\n"
        "Install it (e.g. 'conda install -c conda-forge openbabel') or pass its "
        "location with --obabel, e.g. --obabel \"C:\\Program Files (x86)\\PyRx\\obabel.exe\""
    )
 
 
def parse_models(dlg_path):
    """Return a list of (energy, pdbqt_lines), one entry per docked pose."""
    models, current, energy = [], None, None
    with open(dlg_path, errors="ignore") as f:
        for line in f:
            if not line.startswith("DOCKED:"):
                continue
            text = line[8:]
            if text.startswith("MODEL"):
                current, energy = [text], None
            elif current is not None:
                current.append(text)
                match = ENERGY_RE.search(text)
                if match:
                    energy = float(match.group(1))
                if text.startswith("ENDMDL"):
                    models.append((energy, current))
                    current = None
    return models
 
 
def run_obabel(obabel, src, dst, out_format):
    subprocess.run(
        [obabel, str(src), f"-o{out_format}", "-O", str(dst)],
        check=True,
        capture_output=True,
    )
 
 
def pdbqt_lines_to_sdf(obabel, pdbqt_lines, sdf_path):
    """Write PDBQT lines to a temporary file and convert it to SDF."""
    with tempfile.NamedTemporaryFile("w", suffix=".pdbqt", delete=False) as tmp:
        tmp.writelines(pdbqt_lines)
        tmp_name = tmp.name
    try:
        run_obabel(obabel, tmp_name, sdf_path, "sdf")
    finally:
        Path(tmp_name).unlink(missing_ok=True)
 
 
def main():
    parser = argparse.ArgumentParser(
        description="Convert AutoDock .dlg files to all-poses SDF, best-pose SDF "
                    "and best-pose PDB files using Open Babel."
    )
    parser.add_argument("input_dir", type=Path,
                        help="folder containing the .dlg files")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("output"),
                        help="output folder (default: ./output)")
    parser.add_argument("--obabel", default=None,
                        help="path to the obabel executable if it is not on PATH")
    args = parser.parse_args()
 
    if not args.input_dir.is_dir():
        sys.exit(f"Error: input folder not found: {args.input_dir}")
 
    obabel = find_obabel(args.obabel)
 
    all_dir = args.output_dir / "sdf_all_poses"
    best_dir = args.output_dir / "sdf_best_pose"
    pdb_dir = args.output_dir / "pdb_best_pose"
    for d in (all_dir, best_dir, pdb_dir):
        d.mkdir(parents=True, exist_ok=True)
 
    dlg_files = sorted(args.input_dir.glob("*.dlg"))
    if not dlg_files:
        sys.exit(f"No .dlg files found in {args.input_dir}")
 
    ok = failed = 0
    for dlg in dlg_files:
        name = dlg.stem
        models = parse_models(dlg)
        if not models:
            print(f"[skip] {name}: no docked poses found")
            failed += 1
            continue
 
        scored = [(e, m) for e, m in models if e is not None]
        if not scored:
            print(f"[skip] {name}: no binding energies found")
            failed += 1
            continue
 
        try:
            # all poses -> SDF
            all_lines = [line for _, m in models for line in m]
            pdbqt_lines_to_sdf(obabel, all_lines, all_dir / f"{name}.sdf")
 
            # best pose (lowest energy) -> SDF -> PDB
            best_e, best_lines = min(scored, key=lambda x: x[0])
            best_sdf = best_dir / f"{name}.sdf"
            pdbqt_lines_to_sdf(obabel, best_lines, best_sdf)
            run_obabel(obabel, best_sdf, pdb_dir / f"{name}.pdb", "pdb")
        except subprocess.CalledProcessError as err:
            print(f"[fail] {name}: Open Babel error: {err.stderr.decode(errors='ignore').strip()}")
            failed += 1
            continue
 
        print(f"[ok]   {name}: {len(models)} poses, best = {best_e} kcal/mol")
        ok += 1
 
    print(f"\nDone. {ok} converted, {failed} skipped/failed. Output in: {args.output_dir}")
 
 
if __name__ == "__main__":
    main()
 
