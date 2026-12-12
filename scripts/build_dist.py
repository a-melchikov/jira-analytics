import subprocess
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    with (ROOT / "pyproject.toml").open("rb") as file:
        project = tomllib.load(file)["project"]
    name = project["name"]
    version = project["version"]
    dist = ROOT / "dist"
    subprocess.run(["uv", "build"], cwd=ROOT, check=True)
    wheel = dist / f"{name.replace('-', '_')}-{version}-py3-none-any.whl"
    archive = dist / f"{name}-{version}.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as package:
        package.write(wheel, wheel.name)
        for filename in ("config.toml", "README.md"):
            package.write(ROOT / filename, filename)

        package.write(ROOT / "scripts/run.sh", "run.sh")
    print(archive)


if __name__ == "__main__":
    main()
