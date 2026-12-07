#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "${1:-/tmp/la-engineering}")"
mkdir -p "$out"
printf 'check\texit\tstatus\n' > "$out/status.tsv"
git rev-parse HEAD > "$out/source-head.txt"
failed=0
run() {
  local name="$1"; shift
  echo "=== $name ==="
  "$@" > "$out/$name.log" 2>&1
  local rc=$?
  tail -n 24 "$out/$name.log"
  if [[ $rc == 0 ]]; then
    printf '%s\t0\tCOMMAND_OK\n' "$name" >> "$out/status.tsv"
  else
    printf '%s\t%s\tFAIL_OR_BLOCKED\n' "$name" "$rc" >> "$out/status.tsv"
    failed=1
  fi
}
run regression /usr/bin/python3 tools/regression_la08.py
run arduino_version arduino-cli version
run arduino_core arduino-cli core list
for sketch in LA01 LA03 LA04; do
  mkdir -p "$out/avr/$sketch"
  run "avr_$sketch" arduino-cli compile --fqbn arduino:avr:pro:cpu=16MHzatmega328 --warnings all --output-dir "$out/avr/$sketch" "firmware/$sketch"
done
run kicad_version kicad-cli version
run cad_native /usr/bin/python3 tools/cad_native.py "$out/native"
export KICAD_CONFIG_HOME="$out/kicad-config"
run cad_config /usr/bin/python3 tools/cad_config.py "$out/native" "$KICAD_CONFIG_HOME"
for entry in "R0:$out/native/R0/R0Native.kicad_sch" "R1:$out/native/R1/R1Native.kicad_sch" "R2:$out/native/R2/R2Native.kicad_sch"; do
  name="${entry%%:*}"; path="${entry#*:}"
  run "netlist_$name" kicad-cli sch export netlist --output "$out/$name.net" "$path"
  run "net_audit_$name" /usr/bin/python3 tools/cad_net_audit.py "$name" "$out/native/$name/PIN_MAP.csv" "$out/$name.net"
  run "pdf_$name" kicad-cli sch export pdf --output "$out/$name.pdf" "$path"
  run "erc_$name" kicad-cli sch erc --severity-all --exit-code-violations --output "$out/$name.erc.txt" "$path"
done
# No routed PCB: do not fabricate an empty board to claim DRC.
run pcb_placement /usr/bin/python3 tools/pcb_r2_placement.py "$out/native/R2" "$out/pcb"
run pcb_partial_drc kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/pcb/R2-placement.drc.txt" "$out/pcb/R2-placement-only.kicad_pcb"
printf 'pcb_full_drc\tNA\tBLOCKED_INCOMPLETE_UNROUTED_PCB\n' >> "$out/status.tsv"
run ngspice_version ngspice --version
run r2_generic_spice ngspice -b hardware/qualification/R2_screening.cir
run openscad_base openscad -D 'part="base"' -o "$out/base.stl" mechanical/LA07/enclosure.scad
run openscad_lid openscad -D 'part="lid"' -o "$out/lid.stl" mechanical/LA07/enclosure.scad
printf 'physical_acceptance\tNA\tNOT_EXECUTED\n' >> "$out/status.tsv"
printf 'Command exit 0 is not electrical, physical or fabrication acceptance. Generic SPICE is illustrative only.\n' > "$out/README.txt"
cat "$out/status.tsv"
(cd "$out"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
exit "$failed"
