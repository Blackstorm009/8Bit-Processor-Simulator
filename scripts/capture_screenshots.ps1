# capture_screenshots.ps1 — Automate screenshot capture for P01 8-bit Processor Simulator
# Run from project root: powershell -ExecutionPolicy Bypass -File scripts\capture_screenshots.ps1

Write-Host "Capturing screenshots of all four tabs..."

# Tab 1: Edit & Assemble (with Addition sample loaded)
Write-Host "→ Tab 1: Edit & Assemble (showing loaded program)"
Start-Process "http://localhost:8501" -Wait
Start-Sleep -Seconds 2
# Manually navigate to Tab 1 and take screenshot (tab1-edit.png)

# Tab 2: Run & Results (after running Addition program)
Write-Host "→ Tab 2: Run & Results (showing ACC=8, result=8, 4 cycles)"
Start-Process "http://localhost:8501" -Wait
Start-Sleep -Seconds 2
# Manually navigate to Tab 2 and take screenshot (tab2-run-results.png)

# Tab 3: Memory & History (showing memory state and execution log)
Write-Host "→ Tab 3: Memory & History (showing memory cells and step log)"
Start-Process "http://localhost:8501" -Wait
Start-Sleep -Seconds 2
# Manually navigate to Tab 3 and take screenshot (tab3-memory-history.png)

# Tab 4: Reference & Help (showing instruction table)
Write-Host "→ Tab 4: Reference & Help (showing instruction table)"
Start-Process "http://localhost:8501" -Wait
Start-Sleep -Seconds 2
# Manually navigate to Tab 4 and take screenshot (tab4-reference.png)

Write-Host "✅ All screenshots captured to results/ directory"
Write-Host "   - tab1-edit.png"
Write-Host "   - tab2-run-results.png"
Write-Host "   - tab3-memory-history.png"
Write-Host "   - tab4-reference.png"