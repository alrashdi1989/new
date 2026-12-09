[app]
title = Media Downloader
package.name = xmediadownloader
package.domain = org.personal
source.dir = .
source.include_exts = py,png,jpg,kv,json
source.exclude_dirs = recipes,bin,out,.github
version = 7.28
# Explicit version code, always higher than the previous build, so updates
# install cleanly (auto-derived codes get ambiguous once the minor is 2 digits).
android.numeric_version = 1024728
requirements = python3,kivy,android,pyjnius,sqlite3,openssl,requests,urllib3,certifi,charset-normalizer,idna,gallery-dl,yt-dlp,curl_cffi,av,ffpyplayer_codecs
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
p4a.branch = v2024.01.21
p4a.local_recipes = ./recipes
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
