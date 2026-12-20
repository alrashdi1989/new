[app]
title = Media Downloader (TikTok test)
package.name = xmediadownloadertt
package.domain = org.personal
source.dir = .
source.include_exts = py,png,jpg,kv,json
source.exclude_dirs = recipes,bin,out,.github
version = 7.36
# Explicit version code, always higher than the previous build, so updates
# install cleanly (auto-derived codes get ambiguous once the minor is 2 digits).
android.numeric_version = 1024736
# TikTok test build: target Python 3.14 (the prebuilt curl_cffi Android wheel is
# cp314 and its _wrapper.so NEEDs libpython3.14.so; 3.14.2 is also p4a
# v2026.05.09's default, so host and target match). curl_cffi comes from the
# local ./recipes/curl_cffi prebuilt-wheel recipe; cffi provides _cffi_backend.
# Playback-only libs (av, ffpyplayer_codecs) are dropped here to isolate the
# TikTok/curl_cffi question and shrink the build.
# charset-normalizer now ships compiled Android wheels, which p4a resolves but
# then fails to install with the host pip ("not a supported wheel on this
# platform"). Pin its pure-python py3-none-any wheel so the host pip can place
# it into the target site-packages.
requirements = python3==3.14.2,hostpython3==3.14.2,kivy,android,pyjnius,sqlite3,openssl,requests,urllib3,certifi,https://files.pythonhosted.org/packages/d2/0d/07ab8eb9b7015274353eac2add4067bde1ab1b51912bbae505392905eedd/charset_normalizer-3.5.3-py3-none-any.whl,idna,cffi,gallery-dl,yt-dlp,curl_cffi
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
android.ndk = 25b
android.accept_sdk_license = True
p4a.branch = v2026.05.09
p4a.local_recipes = ./recipes
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
