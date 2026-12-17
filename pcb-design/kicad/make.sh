#!/usr/bin/env bash
# Full pipeline for both boards: place -> autoroute -> GND pour -> DRC -> fab outputs.
#   ./make.sh                      both boards
#   ./make.sh printlink-s2         one board
# Output: pcb-design/fab/<board>/  (gerber zip, BOM, pick-and-place, previews)
set -euo pipefail
cd "$(dirname "$0")"
FR=${FREEROUTING:-$HOME/.local/share/freerouting/freerouting-cli}

build() {   # $1 board name, $2 placement script
  local n=$1 fab=../fab/$1
  echo "== $n"
  python3 "$2"
  python3 -c "import pcbnew; b=pcbnew.LoadBoard('$n.kicad_pcb'); pcbnew.ExportSpecctraDSN(b,'$n.dsn')"
  "$FR" -de "$n.dsn" -do "$n.ses" -mp 100 > "$n.freerouting.log" 2>&1
  grep -o "incomplete connections: [0-9]*, clearance violations: [0-9]*" "$n.freerouting.log" | tail -1
  python3 finish_board.py "$n"
  kicad-cli pcb drc --severity-error --exit-code-violations -o "$n.drc.rpt" "$n.kicad_pcb" | grep Found
  rm -rf "$fab" && mkdir -p "$fab/gerbers"
  kicad-cli pcb export gerbers --no-protel-ext -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    -o "$fab/gerbers/" "$n.kicad_pcb" >/dev/null
  kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
    --drill-origin plot -o "$fab/gerbers/" "$n.kicad_pcb" >/dev/null
  kicad-cli pcb export pos --format csv --units mm --side front --exclude-dnp --use-drill-file-origin \
    -o "$fab/$n-cpl.csv" "$n.kicad_pcb" >/dev/null
  python3 cpl_for_pcbway.py "$fab/$n-cpl.csv"
  cp "../bom-$n.csv" "$fab/$n-bom.csv"
  kicad-cli pcb export pdf --layers F.Cu,F.SilkS,Edge.Cuts --mode-single -o "$fab/$n-assembly-top.pdf" "$n.kicad_pcb" >/dev/null
  for side in top bottom; do
    kicad-cli pcb render --side $side --quality high -w 1000 -h 1200 -o "$fab/$n-$side.png" "$n.kicad_pcb" >/dev/null
  done
  kicad-cli pcb export step --drill-origin --subst-models --force -o "$fab/$n.step" "$n.kicad_pcb" >/dev/null
  kicad-cli pcb export glb --drill-origin --subst-models --force --include-tracks --include-pads \
    --include-soldermask --include-silkscreen -o "$fab/$n.glb" "$n.kicad_pcb" >/dev/null
  (cd "$fab/gerbers" && zip -q -r "../$n-gerbers.zip" .)
  rm -f "$n.dsn" "$n.ses"
}

want=${1:-all}
[[ $want == all || $want == printlink-s2 ]] && build printlink-s2 printlink.py
[[ $want == all || $want == printlink-programmer ]] && build printlink-programmer programmer.py
# 3D: perspective renders of each board and the stacked jig, jig STEP.
# Needs a Python with cadquery (brings OCP + VTK): CADQUERY_PY=/path/to/python ./make.sh
if [[ -n ${CADQUERY_PY:-} ]]; then
  for n in printlink-s2 printlink-programmer; do
    [[ -f ../fab/$n/$n.glb ]] && "$CADQUERY_PY" render_glb.py board "../fab/$n/$n.glb" "../fab/$n/$n-3d.png" -30 35
  done
  if [[ $want == all ]]; then
    "$CADQUERY_PY" assemble_jig.py
    "$CADQUERY_PY" render_glb.py jig ../fab/printlink-programmer/printlink-programmer.glb \
      ../fab/printlink-s2/printlink-s2.glb ../fab/printlink-jig.png -35 22
  fi
fi
echo done
