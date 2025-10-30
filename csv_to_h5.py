#!/usr/bin/env python3
"""
csv_to_h5.py - Convert CSV files to HDF5 format with metadata.

Usage:
  python csv_to_h5.py --input ./odmr_csv --output nv_experiment.h5 --parent /raw/odmr
  python csv_to_h5.py --input single_file.csv --output data.h5 --attrs experiment_type=ODMR sample_id=DIA-2025-10-01-A
"""

import argparse
import h5py
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime


def parse_csv_header_metadata(csv_path, delimiter=','):
    """Extract metadata from CSV header comments (lines starting with #)."""
    metadata = {}
    with open(csv_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line.startswith('#'):
                break
            # Parse lines like: # units: Hz, counts
            if ':' in line:
                key, value = line[1:].split(':', 1)
                metadata[key.strip()] = value.strip()
    return metadata


def convert_csv_to_h5(csv_path, h5_file, parent_group='/data', delimiter=',', extra_attrs=None):
    """Convert a single CSV file to an HDF5 group with datasets."""
    csv_path = Path(csv_path)
    
    # Read CSV
    try:
        df = pd.read_csv(csv_path, delimiter=delimiter, comment='#')
    except Exception as e:
        print(f"Error reading {csv_path}: {e}")
        return
    
    if df.empty:
        print(f"Warning: {csv_path} is empty, skipping.")
        return
    
    # Remove empty columns
    df = df.dropna(axis=1, how='all')
    
    # Create group for this CSV
    group_name = f"{parent_group}/{csv_path.stem}"
    if group_name in h5_file:
        print(f"Warning: Group {group_name} already exists, skipping {csv_path.name}")
        return
    
    group = h5_file.create_group(group_name)
    
    # Parse header metadata
    header_metadata = parse_csv_header_metadata(csv_path, delimiter)
    
    # Store each column as a dataset
    for col in df.columns:
        data = df[col].values
        
        # Determine dtype
        if pd.api.types.is_integer_dtype(data):
            dtype = 'int64'
        elif pd.api.types.is_float_dtype(data):
            dtype = 'float64'
        else:
            dtype = 'S'  # String
        
        # Choose chunk size (1D: ~8192 elements or 1/10 of length)
        chunk_size = min(8192, max(1, len(data) // 10))
        
        # Create dataset with compression
        try:
            ds = group.create_dataset(
                col,
                data=data.astype(dtype),
                compression='gzip',
                compression_opts=4,
                chunks=(chunk_size,)
            )
            ds.attrs['units'] = header_metadata.get('units', 'arb')
            ds.attrs['description'] = f"Column '{col}' from {csv_path.name}"
        except Exception as e:
            print(f"Warning: Could not create dataset '{col}' in {group_name}: {e}")
    
    # Store group-level metadata
    group.attrs['source_csv'] = str(csv_path)
    group.attrs['created_iso'] = datetime.utcnow().isoformat() + 'Z'
    
    for key, value in header_metadata.items():
        group.attrs[key] = value
    
    if extra_attrs:
        for key, value in extra_attrs.items():
            group.attrs[key] = value
    
    print(f"Converted {csv_path.name} → {group_name}")


def main():
    parser = argparse.ArgumentParser(
        description='Convert CSV files to HDF5 format.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python csv_to_h5.py --input ./odmr_csv --output nv_experiment.h5 --parent /raw/odmr
  python csv_to_h5.py --input data.csv --output experiment.h5 --attrs experiment_type=ODMR sample_id=DIA-2025-10-01-A
        """
    )
    parser.add_argument('--input', required=True, help='CSV file or folder of CSV files')
    parser.add_argument('--output', required=True, help='Output HDF5 file')
    parser.add_argument('--parent', default='/data', help='Parent group in HDF5 (default: /data)')
    parser.add_argument('--delimiter', default=',', help='CSV delimiter (default: comma)')
    parser.add_argument('--attrs', nargs='*', help='Additional attributes as key=value pairs')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    # Parse extra attributes
    extra_attrs = {}
    if args.attrs:
        for attr in args.attrs:
            if '=' in attr:
                key, value = attr.split('=', 1)
                extra_attrs[key.strip()] = value.strip()
    
    # Find CSV files
    if input_path.is_file():
        csv_files = [input_path]
    elif input_path.is_dir():
        csv_files = list(input_path.glob('*.csv'))
        if not csv_files:
            print(f"No CSV files found in {input_path}")
            return
    else:
        print(f"Error: {input_path} does not exist")
        return
    
    print(f"Found {len(csv_files)} CSV file(s)")
    
    # Create or open HDF5 file
    with h5py.File(output_path, 'a') as h5f:
        # Add top-level metadata
        if extra_attrs:
            if '/meta' not in h5f:
                meta_group = h5f.create_group('/meta')
            else:
                meta_group = h5f['/meta']
            
            for key, value in extra_attrs.items():
                meta_group.attrs[key] = value
        
        # Convert each CSV
        for csv_file in csv_files:
            convert_csv_to_h5(csv_file, h5f, args.parent, args.delimiter, extra_attrs)
    
    print(f"\nAll conversions complete. Output: {output_path}")


if __name__ == '__main__':
    main()
