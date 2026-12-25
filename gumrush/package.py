"""Build the distributable archive to upload to itch.io."""

import os
import platform
import shutil
import subprocess
import sys


def main() -> int:
    """Run PyInstaller, add the player files and zip the folder.

    Returns:
        The process exit status.
    """
    try:
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm",
                        "--clean", "pacman.spec"], check=True)
        folder = os.path.join("dist", "GumRush")
        shutil.copy("config.json", folder)
        shutil.copy(os.path.join("packaging", "INSTRUCTIONS.txt"), folder)
        name = os.path.join("dist", f"GumRush-{platform.system().lower()}")
        archive = shutil.make_archive(name, "zip", "dist", "GumRush")
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"Packaging failed: {error}", file=sys.stderr)
        return 1
    print(f"Created {archive}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
