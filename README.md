# HDF5 for Lab Data: A Beginner's Guide to NV-Center Experiments

**CSV and TXT files** are human-readable, simple text formats that store data in rows and columns. They work well for small datasets but become problematic for large-scale scientific experiments. **HDF5 (Hierarchical Data Format version 5)** is a binary file format designed for storing and organizing large amounts of scientific data with hierarchical structure, metadata, and compression.

This guide teaches you why HDF5 should be your canonical data store for NV-center experiments, while keeping CSVs as quick-look exports for sanity checks and lightweight sharing.

**Core Problem:** Lab data stored as hundreds of CSV files scattered across folders loses context (metadata), consumes excessive disk space, loads slowly, and makes reproducibility difficult.

**Solution:** Store all experimental data in a single, well-organized HDF5 file with embedded metadata. Export CSVs only when you need to eyeball data or share with colleagues who prefer spreadsheets.

---

## Table of Contents

1. [TL;DR Quick Start](#tldr-quick-start)
2. [Why HDF5 Over CSV/TXT](#why-hdf5-over-csvtxt)
3. [Recommended Practice](#recommended-practice)
4. [NV-Center Lab Data: Suggested HDF5 Schema](#nv-center-lab-data-suggested-hdf5-schema)
5. [Install & Environment](#install--environment)
6. [CSV → HDF5 Converter](#csv--hdf5-converter)
7. [HDF5 → CSV Exporter](#hdf5--csv-exporter)
8. [Worked NV Examples](#worked-nv-examples)
9. [Everyday Workflow](#everyday-workflow)
10. [Cheat Sheet](#cheat-sheet)
11. [Troubleshooting](#troubleshooting)
12. [Glossary](#glossary)
13. [Further Resources](#further-resources)

---

## TL;DR Quick Start

### The Core Recommendation

- **Use `.h5` as the canonical store:** Fast, compressed, hierarchical, metadata-rich.
- **Export CSVs only for quick visual checks and lightweight sharing.**

### Minimal Working Example

**Save data to HDF5:**

```python
import h5py
import numpy as np
from datetime import datetime

# Create sample data
frequency = np.linspace(2.8e9, 2.9e9, 100)  # Hz
counts = np.random.poisson(1000, 100) + 50 * np.exp(-((frequency - 2.87e9)**2) / (1e6)**2)

# Write to HDF5
with h5py.File('nv_experiment.h5', 'w') as f:
    # Create group for this measurement
    odmr_run = f.create_group('/raw/odmr/run_20251030_142355')
    
    # Store datasets with compression
    odmr_run.create_dataset('frequency_Hz', data=frequency, compression='gzip', compression_opts=4)
    odmr_run.create_dataset('counts', data=counts, compression='gzip', compression_opts=4)
    
    # Add metadata as attributes
    odmr_run.attrs['experiment_type'] = 'ODMR'
    odmr_run.attrs['sample_id'] = 'DIA-2025-10-01-A'
    odmr_run.attrs['created_iso'] = datetime.utcnow().isoformat() + 'Z'
    odmr_run.attrs['units'] = 'Hz, counts'
    odmr_run.attrs['description'] = 'ODMR sweep at room temperature'

print("Data saved to nv_experiment.h5")
```

**Export a CSV view for quick checking:**

```python
import pandas as pd

# Read from HDF5
with h5py.File('nv_experiment.h5', 'r') as f:
    odmr_run = f['/raw/odmr/run_20251030_142355']
    df = pd.DataFrame({
        'frequency_Hz': odmr_run['frequency_Hz'][:],
        'counts': odmr_run['counts'][:]
    })

# Export to CSV
df.to_csv('odmr_quick_check.csv', index=False)
print("CSV exported for visual inspection")
```

**Result:** Your data lives in `nv_experiment.h5` with full metadata. You can quickly generate `odmr_quick_check.csv` anytime to verify the data looks reasonable in a spreadsheet.

---

## Why HDF5 Over CSV/TXT

### Benefits of HDF5

**Hierarchy:** Organize data in groups (like folders) and datasets (like arrays). Structure runs, modalities, and processing stages logically.

```
/raw/odmr/run_20251030_142355/
    frequency_Hz
    counts
/raw/rabi/run_20251030_143210/
    tau_s
    signal
/processed/odmr/
    averaged_spectrum
/analysis/
    T1_s
    T2_star_s
```

**Metadata via Attributes:** Attach instrument settings, units, fit parameters, software versions, and notes directly to datasets and groups. No separate "README" files that get lost.

```python
dataset.attrs['units'] = 'seconds'
dataset.attrs['laser_power_mW'] = 0.5
dataset.attrs['temperature_K'] = 293
```

**Compression & Chunking:** HDF5 transparently compresses data (gzip, lzf) and enables efficient random access to subsets without loading entire arrays into memory. Files are 5–10× smaller than equivalent CSVs.

**Typed Data:** Store integers as `int32`, floats as `float64`, no ambiguity or precision loss from text parsing. Supports multidimensional arrays (images, spectra, time series).

**Reproducibility:** Schema + embedded metadata = minimal ambiguity. Anyone opening your `.h5` file knows exactly what each dataset represents, how it was acquired, and how to interpret it.

### When CSV is Still Helpful

**Human-Readable Sanity Checks:** Open in Excel, Google Sheets, or a text editor to quickly eyeball values. "Does this look reasonable?"

**Quick Sharing:** Colleagues without Python can view CSVs. Lightweight for email attachments when you only need a single spectrum.

**Narrow Tables:** If your data fits on one screen and has no hierarchy, CSV is fine for exploratory work.

### Trade-Offs Table

| Feature                     | CSV/TXT                              | HDF5                                      |
|-----------------------------|--------------------------------------|-------------------------------------------|
| Human-readable              | Yes (text editor)                    | No (binary, needs HDF5 viewer/library)    |
| File size                   | Large (no compression)               | Small (gzip/lzf compression)              |
| Read/write speed            | Slow for large files                 | Fast, random access                       |
| Metadata storage            | Separate files or header comments    | Embedded attributes on datasets/groups    |
| Hierarchical organization   | No (flat files)                      | Yes (groups/datasets)                     |
| Multidimensional arrays     | Awkward (flatten or multiple files)  | Native support                            |
| Precision & data types      | Text parsing (ambiguous)             | Typed (int32, float64, etc.)              |
| Partial reads               | Must load entire file                | Read subsets without loading all data     |
| Reproducibility             | Low (metadata often lost)            | High (schema + attributes)                |

---

## Recommended Practice

### HDF5 = Source of Truth

- Store all raw acquisitions, processed data, and analysis results in a single `.h5` file (or a few versioned `.h5` files per experiment).
- Organize data hierarchically by experiment type, run timestamp, and processing stage.
- Embed metadata liberally: units, instrument settings, software versions, git commits.

### CSV = Quick-Look Export

- Generate CSVs **from** HDF5 when you need to:
  - Visually inspect data in a spreadsheet.
  - Share a single dataset with someone who doesn't use Python.
  - Produce a figure for a paper and want to archive the exact data behind it.
- **Regenerate CSVs from HDF5 as needed.** Never edit CSVs and expect them to stay in sync with `.h5`.

### Versioning and Checksums

**Store provenance metadata:**

```python
f.attrs['git_commit'] = 'abcdef123456'
f.attrs['software_version'] = 'nvctl 1.4.2'
f.attrs['creation_time_iso'] = '2025-10-30T10:21:03Z'
```

**Optional:** Compute checksums (SHA256) of raw data groups and store as attributes to detect corruption.

**Version control:** Keep `.h5` files in version control if they're small (<50 MB), or use Git LFS. For large files, store metadata/schema in Git and `.h5` files in lab storage with clear naming (`nv_DIA-2025-10-01-A_v1.h5`).

---

## NV-Center Lab Data: Suggested HDF5 Schema

### Top-Level Groups

**`/meta`** — Experiment-level metadata (sample, operator, dates, instrument).

**`/raw`** — Unmodified acquisitions, organized by modality:
  - `/raw/confocal_scan`
  - `/raw/odmr`
  - `/raw/time_trace`
  - `/raw/rabi`
  - `/raw/echo`
  - `/raw/t1`
  - `/raw/t2`

**`/processed`** — Filtered, averaged, or background-subtracted data. Each dataset includes provenance attributes (`source_path`, `method`, `parameters_json`).

**`/analysis`** — Fit results and figures of merit:
  - `T1_s`, `T2_star_s`, `T2_echo_s`
  - `Rabi_pi_s`, `ODMR_center_Hz`, `ODMR_linewidth_Hz`, `ODMR_contrast`

**`/calibration`** — Instrument calibration data:
  - `laser_power_mW`, `mw_power_dBm`, `objective_NA`, `magnetic_field_T`

**`/logs`** — Text logs, instrument messages (store as string datasets or attributes).

**`/attachments`** (optional) — Original vendor files (e.g., .spe, .txt from spectrometer software).

### `/meta` Mandatory Attributes

Every HDF5 file **must** have these attributes at the root or in `/meta`:

```python
f['/meta'].attrs['experiment_type'] = 'ODMR'  # ODMR | RABI | T1 | T2 | CONF | ECHO
f['/meta'].attrs['sample_id'] = 'DIA-2025-10-01-A'
f['/meta'].attrs['operator'] = 'JD'  # Initials
f['/meta'].attrs['start_time_iso'] = '2025-10-30T10:21:03Z'
f['/meta'].attrs['end_time_iso'] = '2025-10-30T11:05:47Z'
f['/meta'].attrs['instrument'] = 'ConfocalRig01'
f['/meta'].attrs['software_version'] = 'nvctl 1.4.2'
f['/meta'].attrs['git_commit'] = 'abcdef1'
f['/meta'].attrs['temperature_K'] = 293.0
f['/meta'].attrs['B_field_T'] = 0.0
f['/meta'].attrs['objective'] = '100x NA 0.95'
f['/meta'].attrs['notes'] = 'First ODMR scan after realignment'
```

### Data Types & Units

- **Axes:** `float64` (time, frequency, distance).
- **Counts:** `int32` or `int64` (photon counts, ADC values).
- **Units:** Store as string attributes on each dataset.

```python
dataset.attrs['units'] = 'Hz'
dataset.attrs['description'] = 'Microwave frequency sweep'
```

**Common units:**
- Frequency: `Hz`
- Time: `s` (seconds, not ms or µs—use SI base units and scale values)
- Distance: `m`, `um` (micrometers)
- Power: `mW`, `dBm`
- Counts: `counts` or `arb` (arbitrary units)

### Compression & Chunking

**Compression:** Use `gzip` with level 4–6 (balance between file size and read speed).

```python
dataset = group.create_dataset('counts', data=counts, compression='gzip', compression_opts=4)
```

**Chunking:** HDF5 splits datasets into chunks for efficient partial reads. Choose chunk shapes that match your typical access patterns.

- **1D traces (time series, spectra):** Chunks of 8192 or 16384 elements.
- **2D images (confocal scans):** Chunks of (64, 64) or (128, 128) pixels.
- **Default:** Let HDF5 choose automatically (`chunks=True`) or specify manually.

```python
# 1D trace
dataset = group.create_dataset('time_trace', data=signal, chunks=(8192,), compression='gzip', compression_opts=4)

# 2D image
dataset = group.create_dataset('confocal_counts', data=image_2d, chunks=(64, 64), compression='gzip', compression_opts=4)
```

### Run Naming Convention

Each acquisition under `/raw` gets a unique subgroup named by timestamp:

```
/raw/odmr/run_20251030_142355/
    frequency_Hz
    counts
/raw/odmr/run_20251030_143012/
    frequency_Hz
    counts
```

**Format:** `run_YYYYMMDD_HHMMSS` (24-hour clock, UTC preferred).

**Alternative:** Use sequential integers if timestamps are not available: `run_0001`, `run_0002`.

---

## Install & Environment

### Requirements

- **Python ≥ 3.9**
- **Libraries:** `h5py`, `pandas`, `numpy`

### Installation

**macOS/Linux (bash/zsh):**

```bash
pip install h5py pandas numpy
```

**Windows (PowerShell):**

```powershell
pip install h5py pandas numpy
```

**Verify installation:**

```bash
python -c "import h5py, pandas, numpy; print('All packages installed successfully')"
```

### HDFView (Optional GUI)

Download **HDFView** from [https://www.hdfgroup.org/downloads/hdfview/](https://www.hdfgroup.org/downloads/hdfview/) to visually browse `.h5` files, inspect datasets, and view attributes.

---

## CSV → HDF5 Converter

### Script: `csv_to_h5.py`

This script converts CSV files to HDF5 datasets with metadata preservation.

**Features:**
- Accepts a single CSV file or a folder of CSVs.
- Creates groups in the HDF5 file for each CSV (default: `/data/<file_stem>`).
- Stores each CSV column as a separate dataset.
- Preserves column names and dtypes.
- Parses CSV header comments (lines starting with `#`) as group attributes.
- Supports custom delimiters, parent groups, and top-level metadata.
- Applies gzip compression and chunking.

**Get the script:**

Download from the repository: [csv_to_h5.py](https://github.com/E-zClap/csv_hdf5/blob/main/csv_to_h5.py)

Or clone the entire repository:

```bash
git clone https://github.com/E-zClap/csv_hdf5.git
cd csv_hdf5
```

### Usage Examples

**Convert a folder of CSV files:**

```bash
python csv_to_h5.py --input ./odmr_csv --output nv_experiment.h5 --parent /raw/odmr --attrs experiment_type=ODMR sample_id=DIA-2025-10-01-A
```

**Convert a single CSV:**

```bash
python csv_to_h5.py --input odmr_scan_20251030.csv --output data.h5 --parent /raw/odmr
```

**Custom delimiter (tab-separated):**

```bash
python csv_to_h5.py --input data.tsv --output data.h5 --delimiter $'\t'
```

**Help:**

```bash
python csv_to_h5.py --help
```

---

## HDF5 → CSV Exporter

### Script: `h5_to_csv.py`

This script exports HDF5 datasets to CSV files, preserving metadata in sidecar JSON files.

**Features:**
- Walks the HDF5 tree and exports each dataset to a CSV.
- Reconstructs tabular CSVs when a group contains multiple 1D datasets of equal length.
- Writes a `.json` sidecar file per CSV with attributes for reproducibility.
- Filters datasets by path patterns (`--include`).
- Flattens HDF5 paths to create unique CSV filenames.

**Get the script:**

Download from the repository: [h5_to_csv.py](https://github.com/E-zClap/csv_hdf5/blob/main/h5_to_csv.py)

Or clone the entire repository:

```bash
git clone https://github.com/E-zClap/Csv2Hdf5.git
cd Csv2Hdf5
```

### Usage Examples

**Export all datasets:**

```bash
python h5_to_csv.py --input nv_experiment.h5 --output_dir ./exports
```

**Export only specific paths:**

```bash
python h5_to_csv.py --input nv_experiment.h5 --output_dir ./exports --include /raw/odmr,/analysis
```

**Flatten HDF5 paths into filenames:**

```bash
python h5_to_csv.py --input data.h5 --output_dir ./exports --flatten-names
```

**Result:**
- CSV files in `./exports/`
- JSON sidecar files (e.g., `odmr_run_001.json`) containing metadata

**Help:**

```bash
python h5_to_csv.py --help
```

---

## Worked NV Examples

### ODMR (Optically Detected Magnetic Resonance)

**Typical CSV columns:**

```csv
frequency_Hz,counts
2800000000,1050
2801000000,1052
2802000000,1048
...
2870000000,950
...
2900000000,1051
```

**HDF5 mapping:**

```
/raw/odmr/run_20251030_142355/
    frequency_Hz (dataset, 1D array, dtype=float64)
        attrs: units = "Hz"
               description = "Microwave frequency sweep"
    counts (dataset, 1D array, dtype=int32)
        attrs: units = "counts"
               description = "Photon counts from APD"
               integration_time_s = 0.01
```

**Python code:**

```python
import h5py
import numpy as np

# Simulate ODMR data
frequency = np.linspace(2.8e9, 2.9e9, 100)
counts = np.random.poisson(1000, 100) + 50 * np.exp(-((frequency - 2.87e9)**2) / (1e6)**2)

with h5py.File('nv_experiment.h5', 'a') as f:
    run = f.create_group('/raw/odmr/run_20251030_142355')
    
    ds_freq = run.create_dataset('frequency_Hz', data=frequency, compression='gzip', compression_opts=4)
    ds_freq.attrs['units'] = 'Hz'
    ds_freq.attrs['description'] = 'Microwave frequency sweep'
    
    ds_counts = run.create_dataset('counts', data=counts, compression='gzip', compression_opts=4)
    ds_counts.attrs['units'] = 'counts'
    ds_counts.attrs['description'] = 'Photon counts from APD'
    ds_counts.attrs['integration_time_s'] = 0.01
    
    run.attrs['experiment_type'] = 'ODMR'
    run.attrs['mw_power_dBm'] = 10.0
    run.attrs['laser_power_mW'] = 0.5
```

### Rabi Oscillations

**CSV columns:**

```csv
tau_s,signal
0.000000001,1.0
0.000000002,0.95
0.000000003,0.85
...
```

**HDF5 mapping:**

```
/raw/rabi/run_20251030_143210/
    tau_s (dataset, 1D array, dtype=float64)
        attrs: units = "s"
               description = "Microwave pulse duration"
    signal (dataset, 1D array, dtype=float64)
        attrs: units = "arb"
               description = "Normalized fluorescence signal"
```

**Python code:**

```python
tau = np.linspace(0, 100e-9, 200)  # 0 to 100 ns
signal = 0.5 + 0.5 * np.cos(2 * np.pi * 10e6 * tau) * np.exp(-tau / 50e-9)

with h5py.File('nv_experiment.h5', 'a') as f:
    run = f.create_group('/raw/rabi/run_20251030_143210')
    
    ds_tau = run.create_dataset('tau_s', data=tau, compression='gzip', compression_opts=4)
    ds_tau.attrs['units'] = 's'
    ds_tau.attrs['description'] = 'Microwave pulse duration'
    
    ds_signal = run.create_dataset('signal', data=signal, compression='gzip', compression_opts=4)
    ds_signal.attrs['units'] = 'arb'
    ds_signal.attrs['description'] = 'Normalized fluorescence signal'
    
    run.attrs['experiment_type'] = 'RABI'
    run.attrs['mw_frequency_Hz'] = 2.87e9
```

### Confocal Scan (2D Image)

**CSV representation (impractical for 2D):**

Would require flattening or separate x, y, counts columns—awkward and slow.

**HDF5 mapping (natural):**

```
/raw/confocal_scan/run_20251030_144500/
    x_um (dataset, 1D array, shape=(100,))
        attrs: units = "um"
    y_um (dataset, 1D array, shape=(100,))
        attrs: units = "um"
    counts (dataset, 2D array, shape=(100, 100))
        attrs: units = "counts"
               pixel_size_um = 0.1
               integration_time_s = 0.001
```

**Python code:**

```python
x = np.linspace(0, 10, 100)  # µm
y = np.linspace(0, 10, 100)
X, Y = np.meshgrid(x, y)
counts = 1000 + 200 * np.exp(-((X - 5)**2 + (Y - 5)**2) / 2)

with h5py.File('nv_experiment.h5', 'a') as f:
    run = f.create_group('/raw/confocal_scan/run_20251030_144500')
    
    run.create_dataset('x_um', data=x, compression='gzip', compression_opts=4)
    run['x_um'].attrs['units'] = 'um'
    
    run.create_dataset('y_um', data=y, compression='gzip', compression_opts=4)
    run['y_um'].attrs['units'] = 'um'
    
    run.create_dataset('counts', data=counts, chunks=(64, 64), compression='gzip', compression_opts=4)
    run['counts'].attrs['units'] = 'counts'
    run['counts'].attrs['pixel_size_um'] = 0.1
    run['counts'].attrs['integration_time_s'] = 0.001
```

**Export a quick-look CSV slice:**

```python
# Export a 1D line scan through the center
import pandas as pd

with h5py.File('nv_experiment.h5', 'r') as f:
    run = f['/raw/confocal_scan/run_20251030_144500']
    x = run['x_um'][:]
    counts_line = run['counts'][50, :]  # Center row
    
    df = pd.DataFrame({'x_um': x, 'counts': counts_line})
    df.to_csv('confocal_line_scan.csv', index=False)
```

---

## Everyday Workflow

### Step 1: Acquire Data

Run your experiment and save raw data directly to HDF5 (or save to CSV and convert using `csv_to_h5.py`).

```python
import h5py
import numpy as np
from datetime import datetime

with h5py.File('nv_experiment.h5', 'a') as f:
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    run = f.create_group(f'/raw/odmr/run_{timestamp}')
    
    # Save data with compression
    run.create_dataset('frequency_Hz', data=frequency, compression='gzip', compression_opts=4)
    run.create_dataset('counts', data=counts, compression='gzip', compression_opts=4)
    
    # Add metadata
    run.attrs['experiment_type'] = 'ODMR'
    run.attrs['laser_power_mW'] = 0.5
    run.attrs['created_iso'] = datetime.utcnow().isoformat() + 'Z'
```

### Step 2: Process Data

Load raw data, apply filters or averaging, and save to `/processed` with provenance.

```python
with h5py.File('nv_experiment.h5', 'a') as f:
    # Load raw data
    raw = f['/raw/odmr/run_20251030_142355']
    frequency = raw['frequency_Hz'][:]
    counts = raw['counts'][:]
    
    # Process (e.g., background subtraction)
    background = np.mean(counts[:10])
    counts_corrected = counts - background
    
    # Save to /processed
    proc = f.create_group('/processed/odmr/run_20251030_142355')
    proc.create_dataset('frequency_Hz', data=frequency, compression='gzip', compression_opts=4)
    proc.create_dataset('counts_corrected', data=counts_corrected, compression='gzip', compression_opts=4)
    
    # Provenance metadata
    proc.attrs['source_path'] = '/raw/odmr/run_20251030_142355'
    proc.attrs['method'] = 'background_subtraction'
    proc.attrs['parameters_json'] = '{"background_points": 10}'
```

### Step 3: Analyze and Fit

Extract figures of merit and save to `/analysis`.

```python
from scipy.optimize import curve_fit

# Fit Lorentzian to ODMR
def lorentzian(f, f0, gamma, A, offset):
    return offset - A * gamma**2 / ((f - f0)**2 + gamma**2)

with h5py.File('nv_experiment.h5', 'a') as f:
    proc = f['/processed/odmr/run_20251030_142355']
    frequency = proc['frequency_Hz'][:]
    counts = proc['counts_corrected'][:]
    
    # Fit
    p0 = [2.87e9, 1e6, 50, 1000]
    popt, pcov = curve_fit(lorentzian, frequency, counts, p0=p0)
    f0, gamma, A, offset = popt
    
    # Save fit results
    if '/analysis' not in f:
        f.create_group('/analysis')
    
    analysis = f['/analysis']
    analysis.attrs['ODMR_center_Hz'] = f0
    analysis.attrs['ODMR_linewidth_Hz'] = 2 * gamma
    analysis.attrs['ODMR_contrast'] = A / offset
    analysis.attrs['fit_covariance'] = pcov.tolist()
    
    print(f"ODMR center: {f0/1e9:.4f} GHz, linewidth: {2*gamma/1e6:.2f} MHz")
```

### Step 4: Export CSV for Eyeballing

Generate a quick-look CSV to visually inspect the fit quality.

```python
import pandas as pd

with h5py.File('nv_experiment.h5', 'r') as f:
    proc = f['/processed/odmr/run_20251030_142355']
    frequency = proc['frequency_Hz'][:]
    counts = proc['counts_corrected'][:]
    
    df = pd.DataFrame({'frequency_Hz': frequency, 'counts_corrected': counts})
    df.to_csv('odmr_processed_quick_check.csv', index=False)

print("CSV exported for quick inspection")
```

### Workflow Table

| **Stage**        | **Store in HDF5**                               | **Export CSV**                                      |
|------------------|-------------------------------------------------|-----------------------------------------------------|
| **Acquisition**  | `/raw/<modality>/run_YYYYMMDD_HHMMSS/`         | Not needed (data is fresh)                          |
| **Processing**   | `/processed/<modality>/...` + provenance attrs  | Optional: quick-look to verify processing           |
| **Analysis**     | `/analysis/` (fit params, figures of merit)     | Yes: export fit results table for paper/presentation|
| **Sharing**      | Share `.h5` file with colleagues who use Python | Export key datasets as CSVs for non-Python users    |

---

## Cheat Sheet

### Create HDF5 File and Add Data

```python
import h5py
import numpy as np

# Create/open file
with h5py.File('data.h5', 'a') as f:  # 'a' = append (create if not exists)
    # Create group
    group = f.create_group('/raw/odmr/run_001')
    
    # Create dataset with compression
    data = np.random.rand(1000)
    ds = group.create_dataset('signal', data=data, compression='gzip', compression_opts=4)
    
    # Add attributes
    ds.attrs['units'] = 's'
    ds.attrs['description'] = 'Time trace'
    group.attrs['experiment_type'] = 'ODMR'
```

### Read HDF5 Data

```python
with h5py.File('data.h5', 'r') as f:
    # Access dataset
    signal = f['/raw/odmr/run_001/signal'][:]
    
    # Read attributes
    units = f['/raw/odmr/run_001/signal'].attrs['units']
    exp_type = f['/raw/odmr/run_001'].attrs['experiment_type']
    
    print(f"Signal shape: {signal.shape}, units: {units}, type: {exp_type}")
```

### List All Groups and Datasets

```python
with h5py.File('data.h5', 'r') as f:
    def print_structure(name, obj):
        print(name)
    
    f.visititems(print_structure)
```

### Pandas Read/Write

**Read CSV:**

```python
import pandas as pd
df = pd.read_csv('data.csv')
```

**Write CSV:**

```python
df.to_csv('output.csv', index=False)
```

**Read HDF5 (pandas HDF5 format—different from h5py):**

```python
df = pd.read_hdf('data.h5', key='/raw/odmr')
```

**Write HDF5 (pandas format):**

```python
df.to_hdf('data.h5', key='/raw/odmr', mode='a')
```

> **Note:** Pandas HDF5 format (PyTables) is different from h5py HDF5. Use `h5py` for full control over schema and metadata.

### One-Liners

**List groups/datasets in HDF5:**

```bash
python -c "import h5py; f=h5py.File('data.h5', 'r'); f.visititems(lambda n,o: print(n))"
```

**Check HDF5 file size vs CSV:**

```bash
ls -lh data.h5 data.csv
```

**Convert CSV to HDF5 (minimal):**

```python
import h5py, pandas as pd
df = pd.read_csv('data.csv')
with h5py.File('data.h5', 'w') as f:
    for col in df.columns:
        f.create_dataset(col, data=df[col].values, compression='gzip', compression_opts=4)
```

---

## Troubleshooting

### Mixed Data Types in CSV Columns

**Problem:** CSV column has mixed integers and floats (or strings), causing pandas to use `object` dtype.

**Solution:**
- Force dtype when reading CSV:
  ```python
  df = pd.read_csv('data.csv', dtype={'column_name': float})
  ```
- Clean data before converting to HDF5 (replace non-numeric values with `NaN`):
  ```python
  df['column_name'] = pd.to_numeric(df['column_name'], errors='coerce')
  ```

### Very Large CSV Files (Out of Memory)

**Problem:** CSV is too large to load into memory all at once.

**Solution:** Use chunked reading and write to HDF5 incrementally.

```python
import pandas as pd
import h5py

chunk_size = 10000
with h5py.File('large_data.h5', 'w') as f:
    first_chunk = True
    for chunk in pd.read_csv('large_file.csv', chunksize=chunk_size):
        if first_chunk:
            # Create dataset based on first chunk
            maxshape = (None,)  # Unlimited size along first axis
            ds = f.create_dataset('data', data=chunk.values, maxshape=maxshape, compression='gzip', compression_opts=4)
            first_chunk = False
        else:
            # Append to dataset
            ds.resize((ds.shape[0] + chunk.shape[0],))
            ds[-chunk.shape[0]:] = chunk.values
```

### Missing Units in Existing HDF5 File

**Problem:** You forgot to add units when creating datasets.

**Solution:** Add attributes retroactively.

```python
with h5py.File('data.h5', 'a') as f:
    f['/raw/odmr/run_001/frequency_Hz'].attrs['units'] = 'Hz'
    f['/raw/odmr/run_001/counts'].attrs['units'] = 'counts'
```

### Compression vs Speed Trade-Offs

**Problem:** Reads are slow due to high compression level.

**Solution:**
- Use lower compression: `compression_opts=1` (faster) instead of `9` (smaller).
- Disable compression for frequently accessed datasets:
  ```python
  ds = group.create_dataset('data', data=data)  # No compression
  ```
- Balance: `compression_opts=4` is a good default (reasonable speed and size).

### Windows Path Issues

**Problem:** Windows backslashes in paths cause errors.

**Solution:**
- Use raw strings: `r'C:\path\to\file.h5'`
- Or use forward slashes: `'C:/path/to/file.h5'` (works on Windows)
- Convert with `Path`:
  ```python
  from pathlib import Path
  file_path = Path(r'C:\Users\User\data.h5')
  ```

### File Locked / Permission Denied

**Problem:** HDF5 file is locked by another process.

**Solution:**
- Close all programs accessing the file (including HDFView, Jupyter notebooks).
- Use context managers (`with h5py.File(...) as f:`) to ensure files are properly closed.
- On Windows, check Task Manager for lingering Python processes.

---

## Glossary

**HDF5 (Hierarchical Data Format version 5):** A binary file format designed for storing and organizing large amounts of scientific data with hierarchical structure, metadata, and efficient I/O.

**Dataset:** An HDF5 object that stores multidimensional arrays of typed data (similar to NumPy arrays).

**Group:** An HDF5 container that organizes datasets and other groups (similar to folders in a filesystem).

**Attribute:** Metadata attached to a dataset or group (key-value pairs, e.g., units, description, instrument settings).

**Chunking:** Internal subdivision of datasets into fixed-size blocks for efficient partial reads and compression.

**Compression:** Transparent data compression (gzip, lzf) applied to datasets to reduce file size without changing the API.

**Provenance:** Metadata that describes the origin and processing history of data (source files, methods, parameters).

**Canonical Store:** The authoritative, single source of truth for data (in this guide, the `.h5` file).

**Sidecar File:** A separate metadata file (e.g., `.json`) accompanying an exported CSV to preserve attributes and provenance.

**CSV (Comma-Separated Values):** A plain-text file format where each line represents a row and values are separated by commas (or other delimiters).

**Schema:** The organized structure of groups, datasets, and metadata in an HDF5 file (analogous to a database schema).

---

## Further Resources

### Official Documentation

- **HDF5 Homepage:** [https://www.hdfgroup.org/](https://www.hdfgroup.org/)
- **h5py Documentation:** [https://docs.h5py.org/](https://docs.h5py.org/)
- **Pandas I/O Tools:** [https://pandas.pydata.org/docs/user_guide/io.html](https://pandas.pydata.org/docs/user_guide/io.html)

### Tools

- **HDFView:** Visual HDF5 file browser and editor. [https://www.hdfgroup.org/downloads/hdfview/](https://www.hdfgroup.org/downloads/hdfview/)
- **h5dump:** Command-line tool to inspect HDF5 files (installed with HDF5 library).
- **Vitables:** Python-based HDF5 viewer (alternative to HDFView). [https://vitables.org/](https://vitables.org/)

### Tutorials

- **h5py Quick Start Guide:** [https://docs.h5py.org/en/stable/quick.html](https://docs.h5py.org/en/stable/quick.html)
- **HDF5 for Python (SciPy Lectures):** [https://scipy-lectures.org/](https://scipy-lectures.org/)

### Best Practices

- **FAIR Data Principles:** Findable, Accessible, Interoperable, Reusable. [https://www.go-fair.org/fair-principles/](https://www.go-fair.org/fair-principles/)
- **Data Management Plans for Labs:** Consult your institution's guidelines on research data management.

### Community

- **HDF5 Forum:** [https://forum.hdfgroup.org/](https://forum.hdfgroup.org/)
- **h5py GitHub Issues:** [https://github.com/h5py/h5py/issues](https://github.com/h5py/h5py/issues)

---

**Congratulations!** You now understand why HDF5 is superior to CSV for lab data, how to structure NV-center experiments in HDF5, and how to convert between formats. Start by converting a single CSV to HDF5, inspect it with HDFView, and gradually adopt this workflow for all your experiments. Your future self (and collaborators) will thank you.
