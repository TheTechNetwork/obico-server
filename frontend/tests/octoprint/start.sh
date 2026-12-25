#!/usr/bin/env bash
# Starts the printer that printer.mjs links and prints on, at http://localhost:5000.
# Its login is smoke/smoke, and OCTOPRINT_KEY is its API key. Live video needs ffmpeg and
# Debian's or Ubuntu's janus package.
# usage: OCTOPRINT_KEY=... tests/octoprint/start.sh <empty folder to run in>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
dir="$1"

python3 -m venv "${dir}/venv"
"${dir}/venv/bin/pip" install --quiet --requirement "${here}/requirements.txt"
mkdir "${dir}/data"
cp "${here}/config.yaml" "${dir}/data/"
octoprint=("${dir}/venv/bin/octoprint" --basedir "${dir}/data")
"${octoprint[@]}" user add --password smoke --admin smoke
sed -i "s/apikey: null/apikey: ${OCTOPRINT_KEY}/" "${dir}/data/users.yaml"

PATH="${here}/bin:${PATH}" nohup "${octoprint[@]}" serve --iknowwhatimdoing --host 127.0.0.1 --port 5000 > "${dir}/log" 2>&1 &
for _ in $(seq 1 60); do
  if curl --silent --header "X-Api-Key: ${OCTOPRINT_KEY}" http://localhost:5000/api/connection |
    grep --quiet '"state": "Operational"'; then
    exit 0
  fi
  sleep 1
done
echo "OctoPrint never connected to its virtual printer"
tail -n 80 "${dir}/log"
exit 1
