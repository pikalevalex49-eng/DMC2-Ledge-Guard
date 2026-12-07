"""Install or restore DMC2 Ledge Guard on Windows."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

import geometry

ORIGINAL = "7f55626e94390e50fec7c72ef2c5788bf65071ed603b9fd4cbcac0e7244c7de5"
PREVIOUS = {
    "0d8e4324dfc9903e203a2a94221123f2354999c74d8471b5295b290a7aa2d9ef",
    "9bfa00e530107ef37f6f39c73a972d491ab876c529ef5bdbb07dd699e46eaa73",
    "f3d11e12ecb5d416838366a682f16aa17b6e537f5001b4c3b374741b101e84d0",
}
RELEASE = "a3a2d2bf0ffbc0a0ccc42abefcde4e8fd77d84c4dbcd80ae579e03badcbe323d"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def contents(path):
    signature = hashlib.sha256()
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            signature.update(item.filename.encode() + b"\0" + struct.pack("<QI",item.file_size,item.CRC))
    return signature.hexdigest()


def require_closed():
    result = subprocess.check_output(["tasklist","/fi","imagename eq dmc2.exe","/fo","csv","/nh"])
    if any(row and row[0].lower()=="dmc2.exe" for row in csv.reader(result.decode(errors="replace").splitlines())):
        raise ValueError("Close Devil May Cry 2 and try again.")


def change(root, restore):
    target = root/"data"/"dmc2"/"dmc2-0.nbz"
    backup = target.with_name(target.name+".before-edgewalls.bak")
    require_closed()
    current = digest(target)
    installed = contents(target)
    if (restore and current == ORIGINAL) or (not restore and installed == RELEASE):
        print("Already restored." if restore else "Already installed.")
        return
    if restore:
        if installed != RELEASE and installed not in PREVIOUS or digest(backup) != ORIGINAL:
            raise ValueError("The installed archive or backup is different from the supported version.")
        os.replace(backup,target)
        print("Original archive restored.")
        return
    upgrading = installed in PREVIOUS
    if current != ORIGINAL and not upgrading:
        raise ValueError("This installer requires the original supported Steam archive. Restore previous mods first.")
    if upgrading and not backup.is_file():
        raise ValueError("Upgrading requires the original .before-edgewalls.bak backup.")
    if backup.exists() and digest(backup) != ORIGINAL:
        raise ValueError("Existing backup differs from the original archive.")
    with tempfile.TemporaryDirectory(dir=target.parent,prefix="ledge-guard-") as work:
        stage = Path(work)/target.name
        geometry.main(backup if upgrading else target,stage)
        if contents(stage) != RELEASE:
            raise ValueError("Output verification failed.")
        require_closed()
        if digest(target) != current:
            raise ValueError("Game files changed during the build.")
        if not backup.exists():
            saved = Path(work)/"original.bak"
            shutil.copyfile(target,saved)
            if digest(saved) != ORIGINAL:
                raise ValueError("Backup verification failed.")
            # Windows rename refuses to overwrite an existing backup.
            saved.rename(backup)
        os.replace(stage,target)
    print("Installed. Launch DMC2 normally.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game_folder", nargs="?", type=Path)
    parser.add_argument("--restore", action="store_true")
    args = parser.parse_args()
    try:
        if args.game_folder is None:
            from tkinter import Tk, filedialog
            window = Tk()
            window.withdraw()
            name = filedialog.askdirectory(title="Select Devil May Cry HD Collection")
            window.destroy()
            if not name:
                raise SystemExit(0)
            args.game_folder = Path(name)
        change(args.game_folder,args.restore)
    except (ValueError,OSError,zipfile.BadZipFile,subprocess.CalledProcessError) as error:
        raise SystemExit(str(error))
