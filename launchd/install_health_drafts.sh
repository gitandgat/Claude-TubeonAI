#!/bin/bash
# Installs the daily health-drafts job: 2 credited LinkedIn drafts saved in
# Zernio at 7:05 AM Ottawa time. Nothing posts by itself.
# Works out the hour on your Mac's own clock, whatever time zone it's set to.
set -e
DIR="/Users/toto/Claude TubeonAI"
PY="/Library/Frameworks/Python.framework/Versions/3.14/bin/python3"
LABEL="com.crosswalk.healthdrafts"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

HOUR=$("$PY" -c 'import datetime as d; from zoneinfo import ZoneInfo as Z
t=d.datetime.now(Z("America/Toronto")).replace(hour=7,minute=5,second=0,microsecond=0)
print(t.astimezone().hour)')

cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/perl</string><string>-e</string><string>alarm shift; exec @ARGV</string><string>1800</string>
    <string>$PY</string><string>health_drafts.py</string>
  </array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>EnvironmentVariables</key>
  <dict><key>PATH</key><string>/Library/Frameworks/Python.framework/Versions/3.14/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string></dict>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>$HOUR</integer><key>Minute</key><integer>5</integer></dict>
  <key>StandardOutPath</key><string>/tmp/healthdrafts.log</string>
  <key>StandardErrorPath</key><string>/tmp/healthdrafts.log</string>
</dict>
</plist>
PL

launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "Installed: health drafts run daily at $HOUR:05 on this Mac's clock (7:05 AM Ottawa)."
echo "Log: /tmp/healthdrafts.log"
