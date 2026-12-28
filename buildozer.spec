[app]
title = Media Downloader
package.name = xmediadownloader
package.domain = org.personal
source.dir = .
source.include_exts = py,png,jpg,kv,json
source.exclude_dirs = recipes,bin,out,.github
version = 7.42
# Explicit version code, always higher than the previous build, so updates
# install cleanly (auto-derived codes get ambiguous once the minor is 2 digits).
android.numeric_version = 1024742
# yt-dlp-ejs carries YouTube's JS challenge-solver scripts as a local package
# (ScriptSource.PYPACKAGE), so no network fetch is needed at runtime. It pairs
# with the bundled QuickJS binary (see android.add_libs_arm64_v8a below) to
# solve YouTube's nsig challenge; without a JS runtime yt-dlp now 403s on the
# media download.
requirements = python3,kivy,android,pyjnius,sqlite3,openssl,requests,urllib3,certifi,charset-normalizer,idna,gallery-dl,yt-dlp,yt-dlp-ejs,curl_cffi,av,ffpyplayer_codecs
orientation = portrait
services = Downloader:service.py:foreground,Downloader2:service.py:foreground,Downloader3:service.py:foreground,Autocheck:service.py:foreground,Float:floatie.py:foreground
fullscreen = 0
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #000000

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE,FOREGROUND_SERVICE,POST_NOTIFICATIONS,WAKE_LOCK,SCHEDULE_EXACT_ALARM,USE_EXACT_ALARM,SYSTEM_ALERT_WINDOW
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
# QuickJS-ng CLI binary, cross-compiled for arm64 in CI and shipped as
# libqjs.so. Android extracts files under lib/<abi> to the app's
# nativeLibraryDir, which is the one place an app may exec a binary; yt-dlp is
# pointed at it via js_runtimes in ytjob.py. The CI "Build QuickJS" step
# produces libs/arm64-v8a/libqjs.so before buildozer runs.
android.add_libs_arm64_v8a = libs/arm64-v8a/*.so
android.ndk = 25b
android.accept_sdk_license = True
p4a.branch = v2024.01.21
p4a.local_recipes = ./recipes
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
