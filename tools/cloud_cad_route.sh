#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "${1:-/tmp/la-cad-route}")"
mkdir -p "$out"
git rev-parse HEAD > "$out/source-head.txt"
printf 'check\texit\tstatus\n' > "$out/status.tsv"
failed=0
run() {
  local name="$1"; shift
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
run kicad_version kicad-cli version
run placement /usr/bin/python3 tools/pcb_r2_placement.py hardware/R2/kicad "$out/pcb"
run routing /usr/bin/python3 tools/pcb_r2_route.py "$out/pcb/R2-placement-only.kicad_pcb" "$out/pcb"
run routing_serialized_audit /usr/bin/python3 tools/verify_r2_routing.py "$out/pcb/R2-placement-only.kicad_pcb" "$out/pcb/R2-routed-subset-DRAFT.kicad_pcb"
run drc_routed_subset kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/pcb/R2-routed-subset.drc.txt" "$out/pcb/R2-routed-subset-DRAFT.kicad_pcb"
run physical_interfaces /usr/bin/python3 tools/pcb_r2_interfaces.py "$out/pcb/R2-routed-subset-DRAFT.kicad_pcb" "$out/pcb"
run logic_routes /usr/bin/python3 tools/pcb_r2_logic.py "$out/pcb/R2-physical-interfaces-DRAFT.kicad_pcb" "$out/pcb"
run drc_full_routing kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/pcb/R2-full-routing.drc.txt" "$out/pcb/R2-full-routing-DRAFT.kicad_pcb"
run power_width /usr/bin/python3 tools/power_optimize.py "$out/pcb/R2-full-routing-DRAFT.kicad_pcb" "$out/pcb"
run power_width_tests /usr/bin/python3 tools/test_power_optimize.py "$out/pcb/R2-full-routing-DRAFT.kicad_pcb"
run drc_power_width kicad-cli pcb drc --severity-all --exit-code-violations --output "$out/pcb/R2-power-width.drc.txt" "$out/pcb/R2-power-width-DRAFT.kicad_pcb"
printf 'full_board_acceptance\tNA\tBLOCKED_PHYSICAL_AND_ERC\n' >> "$out/status.tsv"
printf 'physical_acceptance\tNA\tNOT_EXECUTED\n' >> "$out/status.tsv"
printf 'Includes historical 64-component routed subset and separate 80-reference physical interface candidate; full routing candidate plus R5 power-width-only draft; physical acceptance OPEN. DRC does not qualify omitted parts, external supplies, actual component pinout, insulation or fabrication. No Gerber release. Previous full regression and AVR results preserved, not rerun in this targeted CAD check.\n' > "$out/README.txt"
cat "$out/status.tsv"
(cd "$out"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
exit "$failed"
