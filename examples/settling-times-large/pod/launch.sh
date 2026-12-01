#!/usr/bin/env bash
# Run the 37 unsettled L = 1024 soups again on a rented CPU pod, from the lab's own machine:
# rent the pod, check its speed, stage the files, start pod-run.sh, bring /root/run/out back
# every three minutes, and delete the pod when every soup is done, when anything fails, or ten
# minutes before the deadline. Started detached, so it does not depend on the session:
#
#   systemd-run --user --unit=rl-settling --collect \
#       bash examples/settling-times-large/pod/launch.sh HOURS MAX_RATE [CAP]
#
# It rents through lattice-lab's cpu_pod.py and the lifecycle library in ~/Documents/dev/chess
# (a deadline in the pod's name, a sweeper timer on this machine, a budget check), so those
# must be on this machine. SIZES names the sizes that will do, best first; WAIT the minutes to
# keep asking for stock. The log and the pulled files go to ~/research-loop-runs/settling-1024/.
set -u
HOURS=${1:?hours}
MAX_RATE=${2:?the confirmed ceiling in dollars an hour}
CAP=${3:-256000}
SIZES=${SIZES:-cpu5c:32 cpu3c:32}
WAIT=${WAIT:-0}
HERE=$(cd "$(dirname "$0")" && pwd)
RENT=$HOME/Documents/dev/lattice-lab/examples/scale-up-sizes-large/pod/cpu_pod.py
OUT=$HOME/research-loop-runs/settling-1024
mkdir -p "$OUT/pulled"
exec >> "$OUT/launch.log" 2>&1
CHESS=$HOME/Documents/dev/chess
RP=("$CHESS/.venv/bin/python" "$CHESS/scripts/runpod_pod.py")
PY=$CHESS/.venv/bin/python
say() { echo "$(date -Is) $*"; }
SOUPS=$("$PY" -c "import json, sys; print(len(json.load(open(sys.argv[1]))))" "$HERE/jobs.json")

say "launch: $SOUPS soups, cap $CAP, on one of $SIZES, $HOURS h cap, at most \$$MAX_RATE/h, asking for $WAIT minutes"
# shellcheck disable=SC2086  # SIZES is a list
"$PY" -u "$RENT" --tag rl-settling --sizes $SIZES --hours "$HOURS" --max-rate "$MAX_RATE" --wait "$WAIT" --yes 2>&1 | tee "$OUT/launch.out"
got=$(grep '^launched ' "$OUT/launch.out" | tail -1)
POD=$(echo "$got" | sed -n 's/^launched \([a-z0-9]*\) .*/\1/p')
DEADLINE=$(echo "$got" | sed -n 's/^launched [a-z0-9]* taz-[a-z0-9_-]*-dl\([0-9]*\) .*/\1/p')
FLAVOR=$(echo "$got" | sed -n 's/.*(\(cpu[0-9a-z]*\), \([0-9]*\) vCPUs.*/\1/p')
VCPU=$(echo "$got" | sed -n 's/.*(\(cpu[0-9a-z]*\), \([0-9]*\) vCPUs.*/\2/p')
[ -n "$POD" ] && [ -n "$DEADLINE" ] && [ -n "$FLAVOR" ] && [ -n "$VCPU" ] || { say "no pod launched; stopping"; exit 1; }
case "$FLAVOR" in cpu3*) GATE=0.9 ;; *) GATE=0.6 ;; esac
say "pod $POD: $FLAVOR, $VCPU vCPUs; speed gate $GATE s; deadline $(date -d "@$DEADLINE" -Is)"

SSH=()
pull() {
    [ ${#SSH[@]} -gt 0 ] || return 0
    local rsh="${SSH[*]:0:${#SSH[@]}-1}" host=${SSH[-1]} f
    rsync -a -e "$rsh" "$host:/root/run/out/" "$OUT/pulled/out/" 2> /dev/null
    for f in pod-run.log complete.log hardware.txt STATE; do
        rsync -a -e "$rsh" "$host:/root/run/$f" "$OUT/pulled/" 2> /dev/null
    done
}
terminate() {
    for _ in 1 2 3 4 5 6; do
        "${RP[@]}" terminate "$POD" && { say "terminated $POD"; return 0; }
        sleep 30
    done
    say "COULD NOT TERMINATE $POD: its own deadline and the sweeper remain"
    return 1
}
finish() {  # $1: what happened; the last pull is made before the pod goes
    say "$1"
    pull
    terminate
    done=$(ls "$OUT"/pulled/out/done/*.json 2> /dev/null | wc -l)
    say "finished: $done of $SOUPS soups done; files in $OUT/pulled"
    notify-send "research-loop settling-1024" "$1: $done of $SOUPS done" 2> /dev/null || true
    exit "${2:-0}"
}

ready=$("${RP[@]}" wait-ssh "$POD" --timeout 900) || finish "FAILED: no SSH" 1
line=$(echo "$ready" | sed -n 's/^ssh ready: //p' | tail -1)
[ -n "$line" ] || finish "FAILED: no ssh command in: $ready" 1
read -r -a SSH <<< "$line"
say "ssh: ${SSH[-1]}"

gate=$("${SSH[@]}" 'python3 -c "
import time
t = time.time(); x = 0
for i in range(5000000): x += i
print(round(time.time() - t, 2))"') || finish "FAILED: the speed gate did not run" 1
say "speed gate: $gate s"
awk -v t="$gate" -v most="$GATE" 'BEGIN { exit !(t > most) }' \
    && finish "FAILED: a slow host: $gate s for a loop that takes 0.24 s here (at most $GATE s allowed)" 1
say "host: $("${SSH[@]}" "grep -m1 'model name' /proc/cpuinfo | cut -d: -f2; lscpu | awk -F: '/^Core\\(s\\) per socket/ {print \"cores to a socket:\" \$2}'" | tr '\n' ' ')"

"${SSH[@]}" 'mkdir -p /root/run' || finish "FAILED: staging" 1
for f in pod-run.sh complete.py check_quick.py jobs.json; do
    "${SSH[@]}" "cat > /root/run/$f" < "$HERE/$f" || finish "FAILED: staging $f" 1
done
timeout 30 "${SSH[@]}" "nohup setsid bash /root/run/pod-run.sh $CAP > /root/pod-run.out 2>&1 < /dev/null &" > /dev/null 2>&1
sleep 45
"${SSH[@]}" 'test -s /root/run/STATE' || finish "FAILED: the job did not start" 1
say "job started on $POD"

while :; do
    sleep 180
    state=$("${SSH[@]}" 'cat /root/run/STATE' 2> /dev/null)
    pull
    done=$(ls "$OUT"/pulled/out/done/*.json 2> /dev/null | wc -l)
    furthest=$("$PY" -c "
import json, pathlib, sys
p = [json.loads(f.read_text())['generation'] for f in pathlib.Path(sys.argv[1]).glob('*.json')]
print(f'{min(p)}-{max(p)}' if p else '-')" "$OUT/pulled/out/progress" 2> /dev/null)
    say "state: ${state:-?}; $done of $SOUPS done; generations reached $furthest"
    case "$state" in
        done) finish "done" 0 ;;
        failed*) finish "FAILED: the pod's run: $state" 1 ;;
    esac
    [ "$(date +%s)" -lt $((DEADLINE - 600)) ] || finish "ten minutes to the deadline" 0
done
