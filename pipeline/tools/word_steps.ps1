# Word (COM) steps used with the Python pipeline on Windows. Needs Microsoft Word installed.
# Usage: powershell -File word_steps.ps1 <project folder>
#  1. Render the PMR package documents to PDF (layout check).
#  2. Build PMR_upload\04_Manuscript_with_title_page.docx: the title page inserted in front of the manuscript
#     (the manuscript is the base document, so its line numbering and double spacing are kept).
#  3. Convert the analysis-code listing (pmr\p05_code_pdf.py output) to PDF.
param([string]$Proj)
$src = Join-Path $Proj 'PMR_submission'; $up = Join-Path $Proj 'PMR_upload'; $chk = Join-Path $Proj 'pdf_check'
New-Item -ItemType Directory -Force $chk | Out-Null
$w = New-Object -ComObject Word.Application; $w.Visible = $false
foreach ($f in 'Manuscript', 'Supplementary_file_1', 'Title_page', 'Cover_letter') {
    $d = $w.Documents.Open("$src\$f.docx", $false, $true); $d.SaveAs([ref]"$chk\$f.pdf", [ref]17); $d.Close([ref]$false) }
$d = $w.Documents.Open("$src\Manuscript.docx", $false, $true)
$r = $d.Range(0, 0); $r.InsertBreak(7); $r = $d.Range(0, 0); $r.InsertFile("$src\Title_page.docx")
$d.SaveAs([ref]"$up\04_Manuscript_with_title_page.docx", [ref]16); $d.Close([ref]$false)
if (Test-Path "$chk\code.docx") {
    $d = $w.Documents.Open("$chk\code.docx", $false, $true); $d.SaveAs([ref]"$up\10_Supplementary_file_3_code.pdf", [ref]17); $d.Close([ref]$false) }
$w.Quit()
