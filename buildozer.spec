[app]
title = Emoji Flash
package.name = emojiflash
package.domain = org.example
source.dir = .
source.include_exts = py,png,ttf
version = 0.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0
p4a.branch = v2024.01.21
android.ndk = 25b
orientation = portrait
fullscreen = 1
android.permissions =
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

icon.filename = icon.png
presplash.filename = presplash.png
android.presplash_color = #0b0f1f

[buildozer]
log_level = 2
warn_on_root = 1
