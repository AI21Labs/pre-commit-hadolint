#!/usr/bin/env python3

# Copyright 2023 Ville Skyttä
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# SPDX-License-Identifier: Apache-2.0

import json
import re
import string
import subprocess
import sys
from urllib.parse import quote as urlquote, urljoin

setup_cfg_template = """
[metadata]
name = hadolint_py
version = ${python_pkg_version}
description = Shell source code formatter
url = https://github.com/scop/pre-commit-hadolint
# hadolint proper and Python packaging related files
license = BSD 3-Clause AND Apache Software License AND MIT License
classifiers =
    Intended Audience :: Developers
    Operating System :: MacOS
    Operating System :: Microsoft :: Windows
    Operating System :: POSIX :: Linux
    Programming Language :: Go
project_urls =
    Upstream = https://github.com/hadolint/hadolint

[options]
packages =
python_requires = >=3.8
setup_requires =
    setuptools-download

[setuptools_download]
download_scripts =
    [hadolint]
    group = hadolint-binary
    marker = sys_platform == "darwin" and platform_machine == "x86_64"
    url = ${url_macos_x86_64}
    sha256 = ${hexdigest_macos_x86_64}
    [hadolint]
    group = hadolint-binary
    marker = sys_platform == "darwin" and platform_machine == "arm64"
    url = ${url_macos_arm64}
    sha256 = ${hexdigest_macos_arm64}
    [hadolint]
    group = hadolint-binary
    marker = sys_platform == "linux" and platform_machine == "x86_64"
    url = ${url_linux_x86_64}
    sha256 = ${hexdigest_linux_x86_64}
    [hadolint]
    group = hadolint-binary
    marker = sys_platform == "linux" and platform_machine == "aarch64"
    url = ${url_linux_arm64}
    sha256 = ${hexdigest_linux_arm64}
    [hadolint.exe]
    group = hadolint-binary
    marker = sys_platform == "win32" and platform_machine == "AMD64"
    marker = sys_platform == "cygwin" and platform_machine == "x86_64"
    url = ${url_windows_x86_64}
    sha256 = ${hexdigest_windows_x86_64}
"""

release_files = [
    "hadolint-macos-x86_64",
    "hadolint-macos-arm64",
    "hadolint-linux-x86_64",
    "hadolint-linux-arm64",
    "hadolint-windows-x86_64.exe",
]


def main(python_pkg_tag: str) -> None:
    main_tag, _, _ = python_pkg_tag.partition("-")
    base_url = f"https://github.com/hadolint/hadolint/releases/download/{urlquote(main_tag)}/"

    data = {
        "python_pkg_version": python_pkg_tag.lstrip("v"),
    }
    result = subprocess.run(["gh", "release", "view", "--repo", "hadolint/hadolint", main_tag, "--json", "assets"], stdout=subprocess.PIPE, check=True)
    assets = json.loads(result.stdout).get("assets", [])
    hexdigests = {asset["name"]: asset["digest"].removeprefix("sha256:") for asset in assets if asset["digest"].startswith("sha256:")}

    for fn in release_files:
        if m := re.search(r"-([a-z0-9_]+)-([a-z0-9_]+)(?:\.exe)?$", fn):
            os_arch = m.group(1) + '_' + m.group(2)
        else:
            raise ValueError(f"could not determine OS/arch from {fn}")
        fn = fn.format(main_tag=main_tag)
        data[f"url_{os_arch}"] = urljoin(base_url, urlquote(fn))
        if hexdigest := hexdigests.get(fn):
            data[f"hexdigest_{os_arch}"] = hexdigest
        else:
            raise KeyError(f"no hexdigest found for {fn}")

    st = string.Template(setup_cfg_template.lstrip())
    setup_cfg = st.substitute(data)
    sys.stdout.write(setup_cfg)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} PYTHON-PKG-TAG", file=sys.stderr)
        sys.exit(2)
    main(sys.argv[1])
