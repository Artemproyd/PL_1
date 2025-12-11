import argparse
import bz2
import compression.zstd as zstd
import os
import sys
import tarfile
import time
from functools import wraps
from pathlib import Path
from typing import Callable, Tuple


def measure_time(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        if kwargs.get('show_time', False):
            start = time.perf_counter()
            result = func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            print(f"time: {elapsed:.3f} s")
            return result
        return func(*args, **kwargs)
    return wrapper


def calculate_size(path: str) -> int:
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            if os.path.exists(filepath):
                total += os.path.getsize(filepath)
    return total


def readable_size(size: int) -> str:
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size_float = float(size)
    
    while size_float >= 1024.0 and unit_index < len(units) - 1:
        size_float /= 1024.0
        unit_index += 1
    
    return f"{size_float:.2f} {units[unit_index]}"


class ProgressIndicator:
    
    def __init__(self, message: str, bar_length: int = 40):
        self.message = message
        self.bar_length = bar_length
        self.active = False
        
    def start(self):
        self.active = True
        chars = ['=', '-', '.', ' ']
        position = 0
        
        while self.active:
            bar = [' '] * self.bar_length
            for i in range(4):
                idx = (position + i) % self.bar_length
                if idx < self.bar_length:
                    bar[idx] = chars[i]
            
            bar_str = ''.join(bar)
            sys.stdout.write(f'\r{self.message} [{bar_str}]')
            sys.stdout.flush()
            
            position = (position + 1) % self.bar_length
            time.sleep(0.05)
    
    def stop(self):
        self.active = False
        sys.stdout.write('\r' + ' ' * (len(self.message) + self.bar_length + 5) + '\r')
        sys.stdout.flush()


def pack_directory(dir_path: str) -> str:
    tar_filename = f"{dir_path.rstrip(os.sep)}_temp.tar"
    with tarfile.open(tar_filename, 'w') as tar_handle:
        tar_handle.add(dir_path, arcname=os.path.basename(dir_path.rstrip(os.sep)))
    return tar_filename


def unpack_tar(tar_path: str, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    with tarfile.open(tar_path, 'r') as tar_handle:
        tar_handle.extractall(path=output_dir)


def check_is_tar(file_path: str) -> bool:
    try:
        with tarfile.open(file_path, 'r'):
            return True
    except (tarfile.TarError, OSError):
        return False


def compress_zstd(input_file: str, output_file: str, level: int = 3) -> None:
    with open(input_file, 'rb') as f_in:
        data = f_in.read()
    compressed_data = zstd.compress(data, level)
    with open(output_file, 'wb') as f_out:
        f_out.write(compressed_data)


def decompress_zstd(input_file: str, output_file: str) -> None:
    with open(input_file, 'rb') as f_in:
        compressed_data = f_in.read()
    decompressed_data = zstd.decompress(compressed_data)
    with open(output_file, 'wb') as f_out:
        f_out.write(decompressed_data)


def compress_bz2(input_file: str, output_file: str, level: int = 9) -> None:
    with open(input_file, 'rb') as f_in:
        data = f_in.read()
    compressed_data = bz2.compress(data, compresslevel=level)
    with open(output_file, 'wb') as f_out:
        f_out.write(compressed_data)


def decompress_bz2(input_file: str, output_file: str) -> None:
    with open(input_file, 'rb') as f_in:
        compressed_data = f_in.read()
    decompressed_data = bz2.decompress(compressed_data)
    with open(output_file, 'wb') as f_out:
        f_out.write(decompressed_data)


def detect_compression_type(filename: str) -> Tuple[Callable, Callable]:
    extension = Path(filename).suffix.lower()
    if extension == '.zst':
        return compress_zstd, decompress_zstd
    elif extension == '.bz2':
        return compress_bz2, decompress_bz2
    else:
        raise ValueError(f"Unsupported format: {extension}. Use .zst or .bz2")


@measure_time
def archive_data(source_path: str, archive_path: str, level: int = None, 
                show_time: bool = False) -> None:
    
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Source not found: {source_path}")
    
    compress_func, _ = detect_compression_type(archive_path)
    
    temp_tar_file = None
    actual_source = source_path
    
    if os.path.isdir(source_path):
        print(f"Creating tar archive from: {source_path}")
        temp_tar_file = pack_directory(source_path)
        actual_source = temp_tar_file
    
    indicator = ProgressIndicator("Compressing")
    
    try:
        import threading
        progress_thread = threading.Thread(target=indicator.start, daemon=True)
        progress_thread.start()
        
        if level is not None:
            compress_func(actual_source, archive_path, level)
        else:
            compress_func(actual_source, archive_path)
        
        indicator.stop()
        progress_thread.join(timeout=0.5)
        
        original_size = calculate_size(source_path)
        compressed_size = os.path.getsize(archive_path)
        ratio = (1 - compressed_size / original_size) * 100 if original_size > 0 else 0
        
        print(f"Archive created: {archive_path}")
        print(f"Original size: {readable_size(original_size)}")
        print(f"Archive size: {readable_size(compressed_size)}")
        print(f"Compression ratio: {ratio:.1f}%")
        
    finally:
        if temp_tar_file and os.path.exists(temp_tar_file):
            os.remove(temp_tar_file)


@measure_time
def extract_data(archive_path: str, output_path: str, show_time: bool = False) -> None:
    
    if not os.path.exists(archive_path):
        raise FileNotFoundError(f"Archive not found: {archive_path}")
    
    _, decompress_func = detect_compression_type(archive_path)
    
    temp_output = archive_path + "_extracted.tmp"
    
    indicator = ProgressIndicator("Extracting")
    
    try:
        import threading
        progress_thread = threading.Thread(target=indicator.start, daemon=True)
        progress_thread.start()
        
        decompress_func(archive_path, temp_output)
        
        indicator.stop()
        progress_thread.join(timeout=0.5)
        
        if check_is_tar(temp_output):
            print(f"Unpacking tar archive to: {output_path}")
            unpack_tar(temp_output, output_path)
            os.remove(temp_output)
            final_destination = output_path
        else:
            if os.path.isdir(output_path):
                filename = Path(archive_path).stem
                final_destination = os.path.join(output_path, filename)
            else:
                final_destination = output_path
            
            os.makedirs(os.path.dirname(final_destination) or '.', exist_ok=True)
            os.replace(temp_output, final_destination)
        
        archive_size = os.path.getsize(archive_path)
        
        print(f"Extracted to: {final_destination}")
        print(f"Archive size: {readable_size(archive_size)}")
        
    except Exception as e:
        if os.path.exists(temp_output):
            os.remove(temp_output)
        raise e


def setup_argument_parser() -> argparse.ArgumentParser:
    
    parser = argparse.ArgumentParser(
        prog='archive_tool',
        description='File archiver utility supporting zstd and bz2 compression',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=
        """
            Examples:
                archive file.dat backup.bz2 -l 5 -b
                extract archive.zst result/ -b
        """
    )
    
    subparsers = parser.add_subparsers(dest='operation', required=True, help='Operation')
    
    archive_parser = subparsers.add_parser('archive', help='Create archive from file or directory')
    archive_parser.add_argument('source', help='Source file or directory')
    archive_parser.add_argument('destination', help='Destination archive path (.zst or .bz2)')
    archive_parser.add_argument('-l', type=int, help='Compression level (1-22 for zstd, 1-9 for bz2)')
    archive_parser.add_argument('-b', action='store_true', help='Show execution time')
    
    extract_parser = subparsers.add_parser('extract', help='Extract archive')
    extract_parser.add_argument('source', help='Source archive (.zst or .bz2)')
    extract_parser.add_argument('destination', help='Destination path')
    extract_parser.add_argument('-b', action='store_true', help='Show execution time')
    
    return parser


def main():
    parser = setup_argument_parser()
    args = parser.parse_args()
    
    try:
        if args.operation == 'archive':
            archive_data(
                source_path=args.source,
                archive_path=args.destination,
                level=args.l if hasattr(args, 'l') else None,
                show_time=args.b
            )
        elif args.operation == 'extract':
            extract_data(
                archive_path=args.source,
                output_path=args.destination,
                show_time=args.b
            )
    
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
