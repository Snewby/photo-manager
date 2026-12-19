"""The few things this app asks macOS directly, through ``diskutil`` (WU-5.1).

Kept apart because card identity (``culling``), card detection (``cards``) and
the read-only remount all need them, and none of those should import another
for the sake of a subprocess call. Nothing here runs on Windows; every caller
checks the platform first.

None of these write to a volume except ``remount_read_write``, which exists for
one thing: *Delete from card*, the only time this app writes to a card, which
puts it back read-only straight after. ``remount_read_only`` changes how macOS has
the card mounted — it unmounts it and mounts it again read-only — which is the
opposite of a write: it is what stops macOS adding ``.fseventsd`` and ``._*``
files to it.
"""

from __future__ import annotations

import os
import plistlib
import subprocess
import time
from pathlib import Path

__all__ = [
    "DiskutilError", "diskutil_info", "eject", "mount_point", "remount_read_only",
    "remount_read_write",
]


class DiskutilError(RuntimeError):
    """``diskutil`` refused, with its own words in the message."""


def mount_point(path: str | Path) -> Path:
    """The root of the volume *path* is on."""
    mount = Path(path).resolve()
    while not os.path.ismount(mount) and mount != mount.parent:
        mount = mount.parent
    return mount


def diskutil_info(path: str | Path) -> dict | None:
    """``diskutil info`` for the volume *path* is on, or None.

    A device (``/dev/disk4s1``) is asked about as itself: walking up from it
    would find ``/dev``, which is a mount point too, and the wrong answer."""
    target = str(path) if str(path).startswith("/dev/") else str(mount_point(path))
    try:
        result = subprocess.run(
            ["diskutil", "info", "-plist", target],
            capture_output=True, timeout=15, check=True,
        )
        return plistlib.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, plistlib.InvalidFileException):
        return None


def remount_read_only(path: str | Path) -> Path:
    """Unmount the volume *path* is on and mount it again, read-only.

    No password is needed for removable media. What it cannot do is undo what a
    read-write mount has already written — ``.fseventsd`` arrives within
    seconds — so it stops further writes rather than reversing earlier ones.
    Returns the new mount point, which is normally the old one.
    """
    info = diskutil_info(path)
    if not info or not info.get("DeviceIdentifier"):
        raise DiskutilError(f"diskutil cannot say which disk {path} is on.")
    device = f"/dev/{info['DeviceIdentifier']}"
    _run(["diskutil", "unmount", str(mount_point(path))])
    _run(["diskutil", "mount", "readOnly", device])
    return _mounted(device)


def remount_read_write(path: str | Path) -> Path:
    """Unmount the volume *path* is on and mount it again, writable.

    A card whose lock switch is on still comes back read-only: macOS honours
    the switch (when the reader passes it on), and this does not try to argue.
    The caller checks the mount afterwards rather than trusting this call.
    """
    info = diskutil_info(path)
    if not info or not info.get("DeviceIdentifier"):
        raise DiskutilError(f"diskutil cannot say which disk {path} is on.")
    device = f"/dev/{info['DeviceIdentifier']}"
    _run(["diskutil", "unmount", str(mount_point(path))])
    _run(["diskutil", "mount", device])
    return _mounted(device)


def eject(path: str | Path) -> None:
    """Eject the disk the volume *path* is on, as Finder's eject button does.

    Unmounts every volume on that disk and lets macOS power it down, so a card
    can be pulled out. It writes nothing to the volume.
    """
    _run(["diskutil", "eject", str(mount_point(path))])


def _mounted(device: str, *, seconds: float = 10.0) -> Path:
    """Where *device* is mounted, waiting for macOS to say so.

    ``diskutil mount`` returns before ``diskutil info`` reports the mount
    point — FAT and exFAT are mounted through FSKit, which finishes a moment
    later — so asking once straight away can find nothing on a volume that is
    about to be there.
    """
    deadline = time.monotonic() + seconds
    while True:
        info = diskutil_info(device)
        if info and info.get("MountPoint"):
            return Path(info["MountPoint"])
        if time.monotonic() >= deadline:
            raise DiskutilError(f"{device} was unmounted but did not mount again.")
        time.sleep(0.25)


def _run(command: list[str]) -> None:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        raise DiskutilError(f"{' '.join(command)} could not run: {exc}") from exc
    if result.returncode != 0:
        words = (result.stderr or result.stdout).strip() or f"exit {result.returncode}"
        raise DiskutilError(f"{' '.join(command[:2])} failed: {words}")
