"""python-for-android recipe: install charset-normalizer as pure Python.

charset-normalizer now publishes compiled Android wheels
(charset_normalizer-*-cp3XX-cp3XX-android_24_arm64_v8a.whl). p4a resolves the
pip requirement to that Android wheel but then installs it with the *host* pip
into --target, which rejects it ("not a supported wheel on this platform").
It is pulled in transitively by requests/yt-dlp/gallery-dl, so pinning the
pure wheel in requirements is not enough — p4a re-adds the Android wheel.

Giving it a recipe removes it from p4a's pip requirements entirely and installs
the universal py3-none-any wheel (charset-normalizer's C speedup is optional;
the pure-Python build is fully functional), which works on any arch.
"""

import os
import zipfile
import urllib.request

from pythonforandroid.recipe import Recipe
from pythonforandroid.logger import info

# charset_normalizer 3.5.3 universal (pure-Python) wheel from PyPI.
WHEEL_URL = (
    "https://files.pythonhosted.org/packages/d2/0d/"
    "07ab8eb9b7015274353eac2add4067bde1ab1b51912bbae505392905eedd/"
    "charset_normalizer-3.5.3-py3-none-any.whl"
)


class CharsetNormalizerRecipe(Recipe):
    version = "3.5.3"
    name = "charset_normalizer"
    depends = []

    def should_build(self, arch):
        return True

    def download_if_necessary(self):
        info("charset_normalizer: using pure-Python wheel, skipping source download")

    def _python_install_dir(self, arch):
        getter = self.ctx.get_python_install_dir
        try:
            return getter(arch.arch)
        except TypeError:
            return getter()

    def build_arch(self, arch):
        build_dir = self.get_build_dir(arch.arch)
        os.makedirs(build_dir, exist_ok=True)
        whl = os.path.join(build_dir, "charset_normalizer-3.5.3-py3-none-any.whl")

        if not os.path.exists(whl):
            info("charset_normalizer: downloading pure-Python wheel")
            urllib.request.urlretrieve(WHEEL_URL, whl)

        site = self._python_install_dir(arch)
        os.makedirs(site, exist_ok=True)
        info("charset_normalizer: unpacking wheel into {}".format(site))
        with zipfile.ZipFile(whl) as z:
            z.extractall(site)

        pkg_init = os.path.join(site, "charset_normalizer", "__init__.py")
        if not os.path.exists(pkg_init):
            raise RuntimeError(
                "charset_normalizer: expected package missing after unpack: "
                + pkg_init
            )
        info("charset_normalizer: installed (pure Python)")


recipe = CharsetNormalizerRecipe()
