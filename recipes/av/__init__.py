"""Local override of python-for-android's av (PyAV) recipe.

p4a v2026.05.09 pairs av 13.1.0 with ffmpeg 8.0.1, but PyAV 13.1.0 predates
ffmpeg 8.0's API cleanup and fails to cythonize against it ("cimported module
has no attribute 'AVFMT_NO_BYTE_SEEK' / 'av_guess_format' / 'av_muxer_iterate'",
etc.). Bump PyAV to 17.1.0, which supports the ffmpeg 8.x API and CPython 3.13.
Drop the 13.1.0-specific compilation_syntax_errors patch (does not apply to
17.1.0 and is not needed).
"""

from pythonforandroid.toolchain import Recipe
from pythonforandroid.recipe import CythonRecipe


class PyAVRecipe(CythonRecipe):

    name = "av"
    version = "17.1.0"
    url = "https://github.com/PyAV-Org/PyAV/archive/v{version}.zip"

    depends = ["python3", "cython", "ffmpeg", "av_codecs"]
    opt_depends = ["openssl"]

    def get_recipe_env(self, arch, with_flags_in_cc=True):
        env = super().get_recipe_env(arch)

        build_dir = Recipe.get_recipe("ffmpeg", self.ctx).get_build_dir(
            arch.arch
        )
        self.setup_extra_args = ["--ffmpeg-dir={}".format(build_dir)]

        return env


recipe = PyAVRecipe()
