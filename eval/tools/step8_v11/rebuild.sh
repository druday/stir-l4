#!/bin/bash
# eval-c19: the scripts of e26/scripts rebuilt from the eval-c18 files by the patch scripts; the pins come last.  bash rebuild.sh
S=work; cd "$S/e26" || exit 1
for f in step8_v11.py run_full.py builder_config.json builder_config_v10.json pipeline_v11.sh shadow.py compare_full.py protocol_check.py; do cp -p "$S/e18/scripts/$f" "scripts/$f" || exit 1; done
python3 -B patch_builder.py && python3 -B patch_harness.py && python3 -B patch_other.py && python3 -B patch_config15.py || { echo "REBUILD FAILED"; exit 1; }
python3 -B -c "import ast,sys; [ast.parse(open('scripts/'+f).read()) for f in ('step8_v11.py','run_full.py','shadow.py','compare_full.py','protocol_check.py')]; print('all five parse')"
