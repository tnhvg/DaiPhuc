# Xuất PDF từ báo cáo (tuỳ chọn, chỉ để xem nhanh/in): xuất từng khối 10 trang rồi ghép.
# Ghi chú: với tài liệu này, lệnh xuất "toàn bộ" của Word đôi khi chạy rất lâu, nên xuất theo khối và in tiến độ.
$root = Split-Path -Parent $PSScriptRoot
$p = Join-Path $root "reports\Bao_cao_DaiPhuc.docx"
$pdf = Join-Path $root "reports\Bao_cao_DaiPhuc.pdf"
$tmp = Join-Path $env:TEMP "daiphuc_pdf"; New-Item -ItemType Directory -Force $tmp | Out-Null
Get-ChildItem $tmp -Filter "khoi_*.pdf" -ErrorAction SilentlyContinue | Remove-Item -Force -Confirm:$false
$sw = [Diagnostics.Stopwatch]::StartNew()
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($p, $false, $true)
  $np = $d.ComputeStatistics(2); "so trang: $np"
  for ($a = 1; $a -le $np; $a += 10) {
    $b = [Math]::Min($a + 9, $np)
    $d.ExportAsFixedFormat((Join-Path $tmp ("khoi_{0:D3}.pdf" -f $a)), 17, $false, 0, 3, $a, $b, 0, $false, $true, 0, $false, $true, $false)
    "khoi $a-$b xong: " + [int]$sw.Elapsed.TotalSeconds + "s"
  }
  $d.Close([ref]0)
} catch { "ERR: " + $_.Exception.Message } finally { $w.Quit([ref]0) }
& (Join-Path $root ".venv\Scripts\python.exe") -X utf8 -c "import pymupdf,glob,sys; out=pymupdf.open(); [out.insert_pdf(pymupdf.open(f)) for f in sorted(glob.glob(sys.argv[1]+'/khoi_*.pdf'))]; out.save(sys.argv[2]); print('PDF:', len(out), 'trang')" $tmp $pdf
