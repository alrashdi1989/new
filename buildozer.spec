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
# Target Python 3.13 (pin BOTH python3 and hostpython3 to 3.13; p4a v2026.05.09
# defaults to 3.14, but 3.14 is too new for older compiled recipes like cython/
# av/ffpyplayer, whereas 3.13 has mature recipe support). The prebuilt curl_cffi
# Android wheel used here is cp313 (its _wrapper.so NEEDs libpython3.13.so).
# curl_cffi comes from the local ./recipes/curl_cffi prebuilt-wheel recipe; cffi
# provides _cffi_backend. Playback libs (av, ffpyplayer_codecs) are included to
# confirm the full app builds before porting to main.
# charset-normalizer >= 3.5.0 ships compiled Android wheels, which p4a resolves
# but then fails to install with the host pip ("not a supported wheel on this
# platform"), and it is pulled in transitively by requests/yt-dlp/gallery-dl.
# Pin 3.4.9 (the newest release with no Android wheel, pure-python only) so the
# only installable wheel is the universal one.
requirements = python3==3.13.1,hostpython3==3.13.1,kivy,android,pyjnius,sqlite3,openssl,requests,urllib3,certifi,charset-normalizer==3.4.9,idna,cffi,gallery-dl,yt-dlp,curl_cffi,av,ffpyplayer_codecs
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
