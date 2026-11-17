param($Cfg)
$env:LT_MODELS_DIR='E:\LiveTranslate_models'; Remove-Item Env:LT_PACKS_DIR -ErrorAction SilentlyContinue
$R='E:\LiveTranslate\results\bench'; Set-Location E:\LiveTranslate
foreach ($t in 't1','t2','t3','t4') {
  $o="$R\b013_orders\order_D-vi_v3dev-${t}_$Cfg.json"
  & bench\.venv\Scripts\python.exe bench\main.py run --input $o > "$R\b013_runs_Dvi-$t-$Cfg.json" 2>> "$R\b013_log_Dvi-$Cfg.txt"
  "$(Get-Date -f s) $t exit $LASTEXITCODE" | Add-Content "$R\b013_log_Dvi-$Cfg.txt"
}
