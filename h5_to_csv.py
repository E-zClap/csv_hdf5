#!/usr/bin/env python3
"""
h5_to_csv.py - Export HDF5 datasets to CSV files with metadata sidecars.

Usage:
  python h5_to_csv.py --input nv_experiment.h5 --output_dir ./exports
  python h5_to_csv.py --input data.h5 --output_dir ./csv_exports --include /raw/odmr,/analysis
"""

import argparse
import h5py
import pandas as pd
import json
from pathlib import Path


def export_dataset_to_csv(dataset, output_path, metadata):
    """Export a single HDF5 dataset to CSV with a JSON sidecar."""
    data = dataset[:]
    
    # Handle 1D and 2D datasets
    if data.ndim == 1:
        df = pd.DataFrame({dataset.name.split('/')[-1]: data})
    elif data.ndim == 2:
        df = pd.DataFrame(data)
    else:
        print(f"Warning: Dataset {dataset.name} has {data.ndim} dimensions, exporting as flattened array")
        df = pd.DataFrame(data.flatten())
    
    # Write CSV
    df.to_csv(output_path, index=False)
    
    # Write metadata sidecar
    json_path = output_path.with_suffix('.json')
    with open(json_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"Exported {dataset.name} → {output_path.name}")


def export_group_as_table(group, output_path, metadata):
    """Export a group containing multiple 1D datasets of equal length as a single CSV."""
    datasets = {key: group[key][:] for key in group.keys() if isinstance(group[key], h5py.Dataset)}
    
    if not datasets:
        return False
    
    # Check if all datasets are 1D and have the same length
    lengths = [data.shape[0] if data.ndim == 1 else -1 for data in datasets.values()]
    if len(set(lengths)) != 1 or lengths[0] == -1:
        return False
    
    # Create DataFrame
    df = pd.DataFrame(datasets)
    
    # Write CSV
    df.to_csv(output_path, index=False)
    
    # Collect metadata from all datasets
    for key in group.keys():
        if isinstance(group[key], h5py.Dataset):
            ds_attrs = dict(group[key].attrs)
            metadata[f'{key}_attrs'] = ds_attrs
    
    # Write metadata sidecar
    json_path = output_path.with_suffix('.json')
    with open(json_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"Exported group {group.name} → {output_path.name}")
    return True


def flatten_path(path):
    """Convert HDF5 path to a valid filename."""
    return path.strip('/').replace('/', '_')


def walk_and_export(h5_file, output_dir, include_patterns=None, flatten_names=True):
    """Walk the HDF5 tree and export datasets to CSVs."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    def should_include(path):
        if not include_patterns:
            return True
        return any(path.startswith(pattern) for pattern in include_patterns)
    
    def visit_item(name, obj):
        if not should_include(name):
            return
        
        if isinstance(obj, h5py.Dataset):
            # Export individual dataset
            metadata = dict(obj.attrs)
            metadata['path'] = name
            metadata['shape'] = obj.shape
            metadata['dtype'] = str(obj.dtype)
            
            if flatten_names:
                csv_name = flatten_path(name) + '.csv'
            else:
                csv_name = Path(name).name + '.csv'
            
            output_path = output_dir / csv_name
            export_dataset_to_csv(obj, output_path, metadata)
        
        elif isinstance(obj, h5py.Group):
            # Try to export group as a table
            metadata = dict(obj.attrs)
            metadata['path'] = name
            
            if flatten_names:
                csv_name = flatten_path(name) + '.csv'
            else:
                csv_name = Path(name).name + '.csv'
            
            output_path = output_dir / csv_name
            
            # Attempt to export as table
            if not export_group_as_table(obj, output_path, metadata):
                # If not a table, continue walking
                pass
    
    h5_file.visititems(visit_item)


def main():
    parser = argparse.ArgumentParser(
        description='Export HDF5 datasets to CSV files.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python h5_to_csv.py --input nv_experiment.h5 --output_dir ./exports
  python h5_to_csv.py --input data.h5 --output_dir ./csv_exports --include /raw/odmr,/analysis
  python h5_to_csv.py --input data.h5 --output_dir ./exports --flatten-names
        """
    )
    parser.add_argument('--input', required=True, help='Input HDF5 file')
    parser.add_argument('--output_dir', required=True, help='Output directory for CSV files')
    parser.add_argument('--include', help='Comma-separated list of HDF5 paths to include (e.g., /raw/odmr,/analysis)')
    parser.add_argument('--flatten-names', action='store_true', help='Flatten HDF5 paths into filenames (e.g., raw_odmr_run_001.csv)')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: {input_path} does not exist")
        return
    
    include_patterns = None
    if args.include:
        include_patterns = [p.strip() for p in args.include.split(',')]
    
    print(f"Exporting datasets from {input_path}")
    if include_patterns:
        print(f"Including paths: {', '.join(include_patterns)}")
    
    with h5py.File(input_path, 'r') as h5f:
        walk_and_export(h5f, args.output_dir, include_patterns, args.flatten_names)
    
    print(f"\nExport complete. Files saved to {args.output_dir}")


if __name__ == '__main__':
    main()
