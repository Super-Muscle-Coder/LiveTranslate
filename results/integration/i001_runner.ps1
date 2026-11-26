$T='E:\LiveTranslate_g11\75fc1e9857479077cc58078a0cb67680289ef9ea'; $L='E:\LiveTranslate\results\integration'; Set-Location $T
$env:LT_MODELS_DIR='E:\LiveTranslate_models'
$py='E:\LiveTranslate\engine\.venv\Scripts\python.exe'; $bp='E:\LiveTranslate\bench\.venv\Scripts\python.exe'
$env:LT_PACKS_DIR='E:\LiveTranslate_models\packs'
& $py -m pytest engine\tests -q -rs -p no:cacheprovider *> "$L\i001_engine_packs.log"
$env:LT_PACKS_DIR='E:\LiveTranslate_models\packs_v5'
& $py -m pytest engine\tests -q -rs -p no:cacheprovider *> "$L\i001_engine_packs_v5.log"
Remove-Item Env:LT_PACKS_DIR
Set-Location $T\ui
npm test --silent *> "$L\i001_ui_test.log"
npm run lint *> "$L\i001_ui_lint.log"
npm run build *> "$L\i001_ui_build.log"
Set-Location $T
& $bp -m pytest bench\tests -q -rs -p no:cacheprovider *> "$L\i001_bench_all.log"
$env:LT_PACKS_DIR='E:\LiveTranslate_g11\packs_release_v5_extracted'
& $bp -m pytest bench\tests\models\test_installed_packs.py -q -rs -p no:cacheprovider *> "$L\i001_bench_installed_packs.log"
Remove-Item Env:LT_PACKS_DIR
& $py -m pytest scripts\punct_survey\tests -q -rs -p no:cacheprovider *> "$L\i001_scripts_punct.log"
& $py -m pytest scripts\log_tools -q -rs -p no:cacheprovider *> "$L\i001_scripts_logtools.log"
& $py -m pytest scripts\a0_data\tests -q -rs -p no:cacheprovider *> "$L\i001_scripts_a0.log"
& $py -m pytest packaging\tests -q -rs -p no:cacheprovider *> "$L\i001_packaging.log"
& $py -m pytest .reviews\tools\test_check_scope.py -q -rs -p no:cacheprovider *> "$L\i001_scope.log"
& $py .contracts\tools\check_contract.py .contracts *> "$L\i001_contract.log"
"done" | Out-File "$L\i001_done.flag"
