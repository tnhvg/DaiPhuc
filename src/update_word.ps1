param([string]$p = "")
# Mở báo cáo bằng Word: cập nhật mục lục và số trang trong danh mục bảng/hình (PAGEREF), lưu, rồi xuất PDF.
$root = Split-Path -Parent $PSScriptRoot
if (-not $p) { $p = Join-Path (Split-Path -Parent $PSScriptRoot) "reports\Bao_cao_DaiPhuc.docx" }
$pdf = Join-Path $root "reports\Bao_cao_DaiPhuc.pdf"
$sw = [Diagnostics.Stopwatch]::StartNew()
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($p)
  $d.TablesOfContents.Item(1).Update()
  $n = 0
  foreach ($f in $d.Fields) { if ($f.Type -eq 37 -and $f.Code.Text -like '*_RefDM*') { [void]$f.Update(); $n++ } }
  $d.Save(); "da cap nhat muc luc + $n so trang danh muc, luu docx: " + [int]$sw.Elapsed.TotalSeconds + "s"
  $d.Close([ref]0)
} catch { "ERR: " + $_.Exception.Message } finally { $w.Quit([ref]0) }
