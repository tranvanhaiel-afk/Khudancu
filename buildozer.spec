[app]
title = Quan ly khu dan cu
package.name = khudancu
package.domain = org.khudancu
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db
version = 2.0
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.2.1,flask,werkzeug,jinja2,itsdangerous,click,blinker,markupsafe,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
p4a.branch = master
[buildozer]
log_level = 2
warn_on_root = 1
