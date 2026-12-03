"""Deterministic publication ZIPs with bounded, fail-closed extraction."""
import io
from pathlib import Path
import stat
import zipfile
from publication_common import inventory, require, safe_path

MAX_TOTAL = 64 * 1024 * 1024
MAX_FILE = 16 * 1024 * 1024
MAX_ENTRIES = 1000


def archive_files(data):
    require(isinstance(data, bytes) and len(data) <= MAX_TOTAL, "Archive size limit exceeded")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            require(0 < len(entries) <= MAX_ENTRIES, "Invalid archive entry count")
            names, total = set(), 0
            for entry in entries:
                require(entry.orig_filename == entry.filename, 'ZIP filename normalization/NUL rejected')
                safe_path(entry.filename)
                key = entry.filename.casefold()
                require(key not in names, "Duplicate/case-colliding ZIP entry")
                names.add(key)
                mode = entry.external_attr >> 16
                require(not entry.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG), "Non-file ZIP entry")
                require(not entry.flag_bits & 1, "Encrypted ZIP entry")
                total += entry.file_size
                require(entry.file_size <= MAX_FILE and total <= MAX_TOTAL, "ZIP extraction size limit exceeded")
            for name in names:
                require(not any(other.startswith(name + "/") for other in names), "ZIP file/directory collision")
            return {entry.filename: archive.read(entry) for entry in entries}
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise ValueError(f"Invalid publication ZIP: {exc}") from exc


def make_archive(root):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(inventory(root)):
            info = zipfile.ZipInfo(path, date_time=(2000, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.create_system = 3
            archive.writestr(info, (Path(root)/path).read_bytes(), compresslevel=9)
    result = stream.getvalue()
    archive_files(result)
    return result


def extract_archive(data, destination):
    files = archive_files(data)  # validate all names/modes/limits before writing
    root = Path(destination).absolute()
    require(not root.exists() and not root.is_symlink(), "Extraction destination must not exist")
    require(all(not p.is_symlink() and not p.is_junction() for p in root.parents), "Unsafe extraction ancestor")
    require(root.parent.is_dir(), "Extraction parent must exist")
    root.mkdir()
    for name, content in files.items():
        target = root / name
        require(target.resolve().is_relative_to(root.resolve()), "ZIP extraction boundary violation")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(content)
    return root
