"""Local override of python-for-android's cython recipe.

p4a v2026.05.09 bundles a cython recipe pinned to Cython 0.29.36. Its
pre-generated C accelerators (Cython/Plex/Scanners.c) use the old CPython C API
and fail to compile against Python 3.13/3.14 headers:

    Scanners.c: error: too few arguments to function call, expected 6, have 5

The cython recipe is pulled in by the `av` (PyAV) recipe, so this breaks the
full build once av/ffpyplayer are included. Bump Cython to a current release
(3.3.2, the same version p4a's own build venv installs on the host) that
supports the Python 3.13+ C API. Only `av` triggers this recipe; kivy/pyjnius
use the host Cython, so this override is low-risk.
"""

from pythonforandroid.recipe import CompiledComponentsPythonRecipe


class CythonRecipe(CompiledComponentsPythonRecipe):

    version = '3.3.2'
    url = 'https://github.com/cython/cython/archive/{version}.tar.gz'
    site_packages_name = 'cython'
    depends = ['setuptools']
    call_hostpython_via_targetpython = False
    install_in_hostpython = True


recipe = CythonRecipe()
