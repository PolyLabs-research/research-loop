#!/usr/bin/env bash
# On the pod: stop the running soups and start pod-run.sh again with the files just staged
# (used once, 12-01, to switch the running soups to complete.py's lean stepper).
set -u
CAP=${1:?cap}
pgid=$(ps -eo pgid,args | awk '/[p]od-run\.sh/ {print $1; exit}')
[ -n "$pgid" ] && kill -- -"$pgid"
sleep 5
mkdir -p /root/run/old && mv /root/run/out /root/run/old/out-latticelife-engine 2> /dev/null
cd /root/run && nohup setsid bash /root/run/pod-run.sh "$CAP" > /root/pod-run.out 2>&1 < /dev/null &
