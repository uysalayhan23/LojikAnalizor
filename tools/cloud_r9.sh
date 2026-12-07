#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "$1")"; previous="$2"
mkdir -p "$out"
git rev-parse HEAD > "$out/source-head.txt"
printf 'check\texit\tstatus\n' > "$out/status.tsv"
failed=0
run() {
  local name="$1"; shift
  "$@" > "$out/$name.log" 2>&1
  local rc=$?
  tail -n 12 "$out/$name.log"
  if [[ $rc == 0 ]]; then
    printf '%s\t0\tCOMMAND_OK\n' "$name" >> "$out/status.tsv"
  else
    printf '%s\t%s\tFAIL_OR_BLOCKED\n' "$name" "$rc" >> "$out/status.tsv"
    failed=1
  fi
}
run ngspice_version ngspice --version
run kicad_version kicad-cli version
run r9_tests /usr/bin/python3 hardware/R2DTR/test_r9.py
run spice_matrix /usr/bin/python3 hardware/R2DTR/spice_matrix.py "$out/spice"
run pullup_model /usr/bin/python3 hardware/R2DTR/pullup_screen.py
for rev in R3TR R2DTR; do
  dir="$out/$rev"; mkdir -p "$dir"
  run "${rev}_generate" /usr/bin/python3 "hardware/$rev/generate_cad.py" "$dir"
  run "${rev}_netlist" kicad-cli sch export netlist --format kicadsexpr --output "$dir/$rev.net" "$dir/$rev.kicad_sch"
  run "${rev}_net_audit" /usr/bin/python3 tools/cad_net_audit.py "$rev" "$dir/PIN_MAP.csv" "$dir/$rev.net"
  run "${rev}_erc" kicad-cli sch erc --severity-all --exit-code-violations --output "$dir/$rev.erc.txt" "$dir/$rev.kicad_sch"
  run "${rev}_pdf" kicad-cli sch export pdf --output "$dir/$rev.pdf" "$dir/$rev.kicad_sch"
done
run mount_exact_source /usr/bin/python3 tools/mount_candidate.py "$previous" "$out/mount"
run mount_drc kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/mount/mount.drc.txt" "$out/mount/R2-R6-mount-DRAFT.kicad_pcb"
printf 'physical_acceptance\tNA\tNOT_EXECUTED\n' >> "$out/status.tsv"
printf 'Generic SPICE, CAD connectivity, ERC and mounting candidate only. No hardware qualification, no Gerber release. Previous AVR and PCB DRC evidence not rerun.\n' > "$out/README.txt"
cat "$out/status.tsv"
(cd "$out"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
exit "$failed"
