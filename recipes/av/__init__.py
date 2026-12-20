"""Local override of python-for-android's av (PyAV) recipe.

Two problems with p4a v2026.05.09's bundled av recipe:
  1. It pins PyAV 13.1.0, which predates ffmpeg 8.0's API cleanup and fails to
     cythonize against the bundled ffmpeg 8.0.1 ("no attribute AVFMT_NO_BYTE_SEEK
     / av_guess_format", etc.).
  2. Its base class CythonRecipe runs `setup.py build_ext` directly against
     hostpython's old Cython, so a modern PyAV (which needs Cython 3.1+ for the
     `freethreading_compatible` directive) can't build.

Fix: pin PyAV 17.1.0 (supports the ffmpeg 8.x API and Python 3.13) and build it
as a PyProjectRecipe, i.e. via `python -m build` with PEP 517 isolation — exactly
how p4a builds pyjnius successfully in the same run. Isolation gives PyAV its own
build-system.requires (Cython ~=3.1.x), so the directive resolves.

PyAV 17.x finds FFmpeg through pkg-config, so point PKG_CONFIG at the locally
built ffmpeg's prefix (the ffmpeg recipe installs lib/pkgconfig/*.pc there).
"""

import os

from pythonforandroid.toolchain import Recipe
from pythonforandroid.recipe import PyProjectRecipe


class PyAVRecipe(PyProjectRecipe):

    name = "av"
    version = "17.1.0"
    url = "https://github.com/PyAV-Org/PyAV/archive/v{version}.zip"

    # ffmpeg + av_codecs (libx264/libshine/libvpx) must build first; the isolated
    # build pulls its own Cython, so no 'cython' dependency here.
    depends = ["python3", "ffmpeg", "av_codecs"]
    opt_depends = ["openssl"]

    def get_recipe_env(self, arch, **kwargs):
        env = super().get_recipe_env(arch, **kwargs)

        ffmpeg_prefix = Recipe.get_recipe("ffmpeg", self.ctx).get_build_dir(
            arch.arch
        )
        pkgconfig = os.path.join(ffmpeg_prefix, "lib", "pkgconfig")
        # Restrict pkg-config to the cross-built ffmpeg (avoid host libs).
        env["PKG_CONFIG_LIBDIR"] = pkgconfig
        env["PKG_CONFIG_PATH"] = pkgconfig

        env["CFLAGS"] = (
            env.get("CFLAGS", "")
            + " -I" + os.path.join(ffmpeg_prefix, "include")
        )
        env["LDFLAGS"] = (
            env.get("LDFLAGS", "")
            + " -L" + os.path.join(ffmpeg_prefix, "lib")
        )
        return env


recipe = PyAVRecipe()
