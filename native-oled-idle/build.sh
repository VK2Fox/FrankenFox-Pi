#!/bin/bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
out="$PWD/driver";mkdir -p "$out"
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
fetch(){
  git init -q "$tmp/$1";git -C "$tmp/$1" fetch --depth=1 "$2" "$3";git -C "$tmp/$1" checkout -q --detach FETCH_HEAD
  [[ $(git -C "$tmp/$1" rev-parse HEAD) == "$3" ]]
}
display=478ba9110fbdf4b8dd2598de4b4a0b5c6e61e9f2
oled=4119148b051a6975816de2319eb6d11f6769499d
fetch display https://github.com/g4klx/MMDVM-Display.git "$display"
fetch oled https://github.com/hallard/ArduiPi_OLED.git "$oled"
python3 patch-oled.py "$tmp/oled"
python3 patch-idle.py "$tmp/display"
(cd "$tmp/oled" && g++ -O2 -fPIC -fno-rtti -c ArduiPi_OLED.cpp Adafruit_GFX.cpp Wrapper.cpp && gcc -O2 -fPIC -c bcm2835.c && ar rcs libArduiPi_OLED.a ArduiPi_OLED.o Adafruit_GFX.o Wrapper.o bcm2835.o)
make -C "$tmp/display" -j2 NO_FRAMEBUFFER=1 MMDVM-Display CFLAGS="-O2 -Wall -std=c++11 -MMD -MD -pthread -DUSE_OLED -DNO_FRAMEBUFFER -I$tmp/oled" LIBS="$tmp/oled/libArduiPi_OLED.a -li2c -lpthread -lutil -lmosquitto"
install -m 755 "$tmp/display/MMDVM-Display" "$out/"
# Preserve complete corresponding source and license notices, including our I2C patch.
git -C "$tmp/display" archive --format=tar.gz --prefix=MMDVM-Display/ -o "$out/MMDVM-Display-source.tar.gz" "$display"
git -C "$tmp/oled" archive --format=tar.gz --prefix=ArduiPi_OLED/ -o "$out/ArduiPi-OLED-source.tar.gz" "$oled"
printf 'MMDVM-Display %s\nArduiPi_OLED %s\n' "$display" "$oled" > "$out/UPSTREAM_DISPLAY_COMMITS"
