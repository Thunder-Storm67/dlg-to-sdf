# dlg-to-sdf
 
Batch-convert AutoDock 4 docking log files (`.dlg`) into SDF and PDB files with [Open Babel](https://openbabel.org/), without clicking through PyRx.
 
For every `.dlg` file in a folder, the script writes:
 
| Output | Contents |
|---|---|
| `sdf_all_poses/<name>.sdf` | All docked poses |
| `sdf_best_pose/<name>.sdf` | Only the best pose |
| `pdb_best_pose/<name>.pdb` | The best pose as a PDB file |
 
The **best pose** is the one with the lowest *Estimated Free Energy of Binding* (kcal/mol). Poses in a DLG are stored in run order, not ranked, so the first pose is not necessarily the best.
 
## Requirements
 
- Python 3.8 or newer (standard library only, no `pip install` needed)
- [Open Babel](https://openbabel.org/) with `obabel` on your `PATH`
  - `conda install -c conda-forge openbabel`
  - or use the `obabel.exe` bundled with PyRx and pass it with `--obabel`
## Usage
 
```bash
python dlg_to_sdf.py <input_dir> [-o OUTPUT_DIR] [--obabel PATH_TO_OBABEL]
```
 
Examples:
 
```bash
# DLG files in ./dlg_files, results in ./output
python dlg_to_sdf.py dlg_files
 
# Custom output folder
python dlg_to_sdf.py dlg_files -o results
 
# obabel is not on PATH (Windows, PyRx's copy)
python dlg_to_sdf.py "D:\Docking\dlg log files" -o "D:\Docking\results" --obabel "C:\Program Files (x86)\PyRx\obabel.exe"
```
 
### Output layout
 
```
output/
├── sdf_all_poses/
│   ├── ligand1.sdf
│   └── ...
├── sdf_best_pose/
│   ├── ligand1.sdf
│   └── ...
└── pdb_best_pose/
    ├── ligand1.pdb
    └── ...
```
 
Output files keep the name of the DLG they came from. A summary line is printed for each file, e.g. `[ok] ligand1: 10 poses, best = -8.42 kcal/mol`. Files with no poses or no energies are skipped and reported.
 
## How it works
 
1. Reads the `DOCKED:` lines of each DLG to recover every pose as PDBQT, along with its estimated free energy of binding.
2. Writes all poses to a temporary PDBQT file and converts it to SDF with Open Babel.
3. Picks the lowest-energy pose, converts it to SDF, then converts that SDF to PDB.
## Limitations
 
- **Bond orders are guessed.** PDBQT has no explicit bond orders, so Open Babel infers them. Aromatic rings and charged groups can come out wrong. For cleaner chemistry, rebuild the ligands with a template (for example Meeko or RDKit, using your original ligand structures).
- **Binding energies are not written into the SDF files.** They are only used to choose the best pose and are printed in the console.
- Designed for AutoDock 4 `.dlg` files. AutoDock Vina output uses a different format.
Add a license of your choice (for example MIT) as a `LICENSE` file.
 
