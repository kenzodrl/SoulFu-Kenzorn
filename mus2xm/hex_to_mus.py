#!/usr/bin/env python3
"""
Convert hex string from hex.mus to binary MUS file.
"""

import sys

def main():
    # Read hex data from hex.mus
    with open('hex.mus', 'r') as f:
        hex_data = f.read()
    
    # Remove any whitespace, newlines, and non-hex characters
    import re
    hex_clean = re.sub(r'[^0-9a-fA-F]', '', hex_data)
    
    # Convert to bytes
    binary_data = bytes.fromhex(hex_clean)
    
    # Write to binary file
    output_filename = 'test.mus'
    with open(output_filename, 'wb') as f:
        f.write(binary_data)
    
    print(f"Created binary MUS file: {output_filename}")
    print(f"Size: {len(binary_data)} bytes")
    
    # Verify by reading first few bytes
    with open(output_filename, 'rb') as f:
        first_16 = f.read(16)
        print(f"First 16 bytes as ASCII: {first_16}")
        try:
            ascii_str = first_16.decode('ascii', errors='replace')
            print(f"First 16 bytes as string: {ascii_str}")
        except:
            print("Could not decode as ASCII")

if __name__ == "__main__":
    main()
