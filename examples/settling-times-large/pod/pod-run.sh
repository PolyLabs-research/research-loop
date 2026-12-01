#!/usr/bin/env bash
# On the rented machine: set up, check the loop against LatticeLife's own, run the soups.
#
#   bash /root/run/pod-run.sh CAP
#
# Expects complete.py, check_quick.py and jobs.json in /root/run (the launcher puts them
# there). /root/run/STATE says where it is: setup, selftest, running, done, or failed with the
# reason. A second start resumes: soups with a done file are not run again. Nothing leaves the
# machine from here: the launcher pulls /root/run/out.
set -uo pipefail
CAP=${1:?cap}
W=/root/run
cd "$W" || exit 1
exec > >(tee -a "$W/pod-run.log") 2>&1
state() { echo "$*" > "$W/STATE"; echo "=== $(date -u +%FT%TZ) $*"; }
die() { state "failed: $*"; exit 1; }

state setup
export DEBIAN_FRONTEND=noninteractive
command -v rsync > /dev/null && command -v git > /dev/null && command -v curl > /dev/null \
  || { apt-get -qq update && apt-get -qq install -y rsync git curl ca-certificates > /dev/null; } \
  || die "apt"
export UV_INSTALL_DIR=/root/.uv-bin PATH=/root/.uv-bin:$PATH
command -v uv > /dev/null || curl -LsSf https://astral.sh/uv/install.sh | env INSTALLER_NO_MODIFY_PATH=1 sh
command -v uv > /dev/null || die "uv did not install"
[ -x "$W/.venv/bin/python" ] || uv venv -q --python 3.12 "$W/.venv" || die "venv"
uv pip install -q --python "$W/.venv/bin/python" numpy==2.5.5 \
  "latticelife @ git+https://github.com/PolyLabs-research/gameoflife_advanced@f0ee136e7bae1b0508c76279f7aeb7c6b445a5a0" \
  || die "install"
{
  date -u
  grep -m1 'model name' /proc/cpuinfo
  echo "cpu quota: $(cat /sys/fs/cgroup/cpu.max 2> /dev/null)  nproc: $(nproc)"
  lscpu | grep -E '^(Socket|Core|Thread)'
  free -g | head -2
  "$W/.venv/bin/python" -c 'import sys, numpy; print(sys.version.split()[0], "numpy", numpy.__version__)'
} > "$W/hardware.txt"

export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
state selftest
"$W/.venv/bin/python" "$W/check_quick.py" || die "the loop does not match LatticeLife's here"

state "running (cap $CAP)"
"$W/.venv/bin/python" -u "$W/complete.py" "$W/jobs.json" "$W/out" --cap "$CAP" > "$W/complete.log" 2>&1 \
  || die "complete.py stopped"
state done
