#!/usr/bin/env bash
# Virtual display + window manager + noVNC + the Tkinter app.
set -e

export DISPLAY=:1
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1

Xtigervnc :1 -geometry 1440x900 -depth 24 -localhost -rfbport 5901 -SecurityTypes None -AlwaysShared &
for _ in $(seq 50); do
    [ -S /tmp/.X11-unix/X1 ] && break
    sleep 0.1
done

openbox &
websockify --web /usr/share/novnc 6080 localhost:5901 &

# File dialogs open in the current folder: the one shared with the host.
cd /shared

# Closing the window ends the app, so start it again at the login screen.
while true; do
    python /app/ui/main.py || true
    sleep 1
done
