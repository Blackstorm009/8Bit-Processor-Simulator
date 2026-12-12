# setup.ps1 — install dependencies for coa-lab-group02
# Run from the project root:  powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
cd "$PSScriptRoot/.."
python -m pip install -r requirements.txt
Write-Host "Setup complete. Run the app with:  streamlit run app.py"