#!/usr/bin/env bash
set -euo pipefail
# Ubuntu 24.04 x86_64 only. Never run on the user's Windows PC.
. /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 ]] || { echo "Ubuntu 24.04 required"; exit 2; }
export DEBIAN_FRONTEND=noninteractive
case "${1:-}" in
base)
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends ca-certificates curl g++ nodejs python3 python3-tk python3-serial xvfb xauth ngspice openscad software-properties-common
  ;;
avr)
  [[ "$(uname -m)" == x86_64 ]] || { echo "x86_64 required"; exit 2; }
  temp="$(mktemp -d)"; trap 'rm -rf "$temp"' EXIT
  ver=1.2.2
  archive="arduino-cli_${ver}_Linux_64bit.tar.gz"
  url="https://github.com/arduino/arduino-cli/releases/download/v${ver}"
  curl --fail --location --retry 3 "$url/$archive" -o "$temp/$archive"
  curl --fail --location --retry 3 "$url/$ver-checksums.txt" -o "$temp/checksums.txt"
  (cd "$temp"; grep -F "$archive" checksums.txt > selected.sha256; sha256sum --check selected.sha256; tar -xzf "$archive" arduino-cli)
  sudo install -m 0755 "$temp/arduino-cli" /usr/local/bin/arduino-cli
  arduino-cli version
  arduino-cli core update-index
  arduino-cli core install arduino:avr@1.8.6
  arduino-cli core list
  ;;
cad)
  sudo add-apt-repository --yes ppa:kicad/kicad-9.0-releases
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends kicad kicad-symbols kicad-footprints
  kicad-cli version
  ;;
*) echo "Usage: $0 base|avr|cad"; exit 2;;
esac
