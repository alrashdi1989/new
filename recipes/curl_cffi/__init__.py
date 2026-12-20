"""python-for-android recipe: install the prebuilt curl_cffi Android wheel.

curl_cffi gives us browser TLS/JA3 impersonation, which TikTok requires (it
serves a blank "bot" page to anything without a real browser fingerprint).

Historically curl_cffi could not be built for Android via p4a: the native
curl-impersonate stack would not compile / link, and an older prebuilt wheel
shipped a *separate* versioned `libcurl-impersonate-chrome-*.so.4.8.0` that the
Android loader would not resolve (see kivy/python-for-android#2964).

As of curl_cffi 0.17.1 the official PyPI wheel for android_24_arm64_v8a is
self-contained:
  * curl_cffi/_wrapper.abi3.so  (~23 MB) — curl-impersonate is STATICALLY linked
    in, so there is no separate versioned .so to package.
  * curl_cffi.libs/libc++_shared-d523468d.so — the only external runtime lib,
    found via RUNPATH "$ORIGIN/../curl_cffi.libs" (Android linker honours
    DT_RUNPATH with $ORIGIN from API 24+, and our minapi is 24).
  * _wrapper NEEDs libpython3.13.so, so the target Python MUST be 3.13 (we pin
    both python3 and hostpython3 to 3.13; 3.13 has mature p4a recipe support,
    unlike the newer 3.14 default which breaks older compiled recipes).

So this recipe does not build anything: it just downloads that exact wheel and
unpacks its contents into the target site-packages, preserving the
curl_cffi/ + curl_cffi.libs/ sibling layout the RUNPATH depends on.

_cffi_backend (from the cffi package) is needed at runtime, hence depends=cffi.
"""

import os
import zipfile
import urllib.request

from pythonforandroid.recipe import Recipe
from pythonforandroid.logger import info

# Exact cp313 / android API 24 / arm64-v8a wheel from PyPI (curl_cffi 0.17.1).
WHEEL_URL = (
    "https://files.pythonhosted.org/packages/9e/c1/"
    "2caa57ae8944daa2e1992e93d590dd1fc27086101725bd898ac29909ea46/"
    "curl_cffi-0.17.1-cp313-cp313-android_24_arm64_v8a.whl"
)


class CurlCffiRecipe(Recipe):
    version = "0.17.1"
    # No source build; _cffi_backend (from cffi) is imported at runtime.
    depends = ["cffi"]

    def should_build(self, arch):
        return True

    # Nothing to download via the normal archive path; we fetch the wheel
    # ourselves in build_arch.
    def download_if_necessary(self):
        info("curl_cffi: using prebuilt Android wheel, skipping source download")

    def _python_install_dir(self, arch):
        getter = self.ctx.get_python_install_dir
        try:
            return getter(arch.arch)
        except TypeError:
            # Older p4a signature took no argument.
            return getter()

    def build_arch(self, arch):
        if arch.arch != "arm64-v8a":
            raise RuntimeError(
                "curl_cffi recipe only supports arm64-v8a "
                "(the prebuilt wheel is android_24_arm64_v8a)"
            )

        build_dir = self.get_build_dir(arch.arch)
        os.makedirs(build_dir, exist_ok=True)
        whl = os.path.join(build_dir, "curl_cffi-0.17.1-android-arm64.whl")

        if not os.path.exists(whl):
            info("curl_cffi: downloading prebuilt Android arm64 wheel")
            urllib.request.urlretrieve(WHEEL_URL, whl)

        site = self._python_install_dir(arch)
        os.makedirs(site, exist_ok=True)
        info("curl_cffi: unpacking wheel into {}".format(site))

        with zipfile.ZipFile(whl) as z:
            z.extractall(site)

        # Sanity-check the two native pieces landed where the RUNPATH expects.
        wrapper = os.path.join(site, "curl_cffi", "_wrapper.abi3.so")
        libcxx = os.path.join(
            site, "curl_cffi.libs", "libc++_shared-d523468d.so"
        )
        for p in (wrapper, libcxx):
            if not os.path.exists(p):
                raise RuntimeError(
                    "curl_cffi: expected file missing after unpack: " + p
                )
        info("curl_cffi: installed (curl-impersonate statically linked; "
             "libc++_shared bundled alongside)")


recipe = CurlCffiRecipe()
