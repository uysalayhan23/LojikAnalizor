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
# Candidate project-level footprint table; no fake power flags or ERC exclusions.
register_footprints() {
  local dir="$1"
  cp -R hardware/R2/physical/LA08.pretty "$dir/LA08.pretty" || return
  printf '%s\n' '(fp_lib_table (version 7) (lib (name "LA08") (type "KiCad") (uri "${KIPRJMOD}/LA08.pretty") (options "") (descr "LA08 draft footprints")))' > "$dir/fp-lib-table"
}
run ngspice_version ngspice --version
run kicad_version kicad-cli version
run r9_tests /usr/bin/python3 hardware/R2DTR/test_r9.py
run spice_matrix /usr/bin/python3 hardware/R2DTR/spice_matrix.py "$out/spice"
run r10_tests /usr/bin/python3 hardware/R2DTR10/test_r10.py
run r10_bom /usr/bin/python3 -c 'import sys;sys.path.insert(0,"hardware/R2DTR10");from procurement_r10 import write;write(sys.argv[1])' "$out/BOM_TR.csv"
run spice_split /usr/bin/python3 hardware/R2DTR10/spice_r10.py "$out/spice_split"
run pullup_model /usr/bin/python3 hardware/R2DTR/pullup_screen.py
for rev in R3TR R2DTR R2DTR10; do
  dir="$out/$rev"; mkdir -p "$dir"
  run "${rev}_generate" /usr/bin/python3 "hardware/$rev/generate_cad.py" "$dir"
  run "${rev}_netlist" kicad-cli sch export netlist --format kicadsexpr --output "$dir/$rev.net" "$dir/$rev.kicad_sch"
  run "${rev}_net_audit" /usr/bin/python3 tools/cad_net_audit.py "$rev" "$dir/PIN_MAP.csv" "$dir/$rev.net"
  run "${rev}_strict_audit" /usr/bin/python3 -c 'import sys,json;sys.path.insert(0,"tools");from audit_run9 import net_audit;print(json.dumps(net_audit(*sys.argv[1:]),indent=2))' "$dir" "$rev"
  run "${rev}_footprint_table" register_footprints "$dir"
  run "${rev}_erc" kicad-cli sch erc --severity-all --exit-code-violations --output "$dir/$rev.erc.txt" "$dir/$rev.kicad_sch"
  run "${rev}_pdf" kicad-cli sch export pdf --output "$dir/$rev.pdf" "$dir/$rev.kicad_sch"
done
run mount_exact_source /usr/bin/python3 tools/mount_candidate.py "$previous" "$out/mount"
run mount_footprint_table register_footprints "$out/mount"
if [[ ! -e "$out/mount/R2-R6-mount-DRAFT.kicad_pro" ]]; then printf '{}\n' > "$out/mount/R2-R6-mount-DRAFT.kicad_pro"; fi
run mount_drc kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/mount/mount.drc.txt" "$out/mount/R2-R6-mount-DRAFT.kicad_pcb"
run mount_exact_audit /usr/bin/python3 tools/audit_run9.py "$out" "$previous"
printf 'physical_acceptance\tNA\tNOT_EXECUTED\n' >> "$out/status.tsv"
printf 'Generic SPICE, split-bias alternative and experimental UART window, CAD connectivity, ERC and mounting candidate only. No hardware qualification, no Gerber release. Previous AVR and PCB DRC evidence not rerun.\n' > "$out/README.txt"
cat "$out/status.tsv"
(cd "$out"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
exit "$failed"
