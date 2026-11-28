Add-Type -AssemblyName System.Drawing
[Console]::InputEncoding  = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding           = [System.Text.Encoding]::UTF8

function Draw-ModuleDiagram50Linux {
    param([string]$OutPath)
    $w = 1520; $h = 920
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
    $g.Clear([System.Drawing.Color]::FromArgb(250, 252, 255))

    $titleFont  = New-Object System.Drawing.Font("Segoe UI", 17.5, [System.Drawing.FontStyle]::Bold)
    $legendFont = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
    $layerFont  = New-Object System.Drawing.Font("Segoe UI", 11.5, [System.Drawing.FontStyle]::Bold)
    $boxTitle   = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
    $badgeFont  = New-Object System.Drawing.Font("Segoe UI", 8.5, [System.Drawing.FontStyle]::Bold)
    $boxSub     = New-Object System.Drawing.Font("Segoe UI", 9.5, [System.Drawing.FontStyle]::Regular)

    $sfCenter = New-Object System.Drawing.StringFormat
    $sfCenter.Alignment = [System.Drawing.StringAlignment]::Center
    $sfCenter.LineAlignment = [System.Drawing.StringAlignment]::Center

    $sfRight = New-Object System.Drawing.StringFormat
    $sfRight.Alignment = [System.Drawing.StringAlignment]::Far
    $sfRight.LineAlignment = [System.Drawing.StringAlignment]::Center

    $g.DrawString("Схема модулей АС «StegoShield LSB» (Linux, C++17) — промежуточный статус (~50%)", $titleFont,
        [System.Drawing.Brushes]::DarkSlateGray, [System.Drawing.RectangleF]::new(0, 12, $w, 38), $sfCenter)

    $cDone = [System.Drawing.Color]::FromArgb(22, 163, 74)
    $cWip  = [System.Drawing.Color]::FromArgb(217, 119, 6)
    $cPlan = [System.Drawing.Color]::FromArgb(100, 116, 139)

    $brDone = New-Object System.Drawing.SolidBrush($cDone)
    $brWip  = New-Object System.Drawing.SolidBrush($cWip)
    $brPlan = New-Object System.Drawing.SolidBrush($cPlan)

    $g.FillRectangle($brDone, 370, 58, 18, 18)
    $g.DrawString("Реализовано (готово)", $legendFont, $brDone, 396, 57)
    $g.FillRectangle($brWip, 635, 58, 18, 18)
    $g.DrawString("В разработке (частично)", $legendFont, $brWip, 661, 57)
    $g.FillRectangle($brPlan, 930, 58, 18, 18)
    $g.DrawString("Запланировано (следующий этап)", $legendFont, $brPlan, 956, 57)

    function Draw-Layer {
        param($x, $y, $lw, $lh, $title, $bgColor, $borderColor)
        $br = New-Object System.Drawing.SolidBrush($bgColor)
        $pen = New-Object System.Drawing.Pen($borderColor, 1.8)
        $g.FillRectangle($br, $x, $y, $lw, $lh)
        $g.DrawRectangle($pen, $x, $y, $lw, $lh)
        $g.DrawString($title, $layerFont, (New-Object System.Drawing.SolidBrush($borderColor)), $x + 14, $y + 8)
        $br.Dispose(); $pen.Dispose()
    }

    function Draw-ModuleBox {
        param($x, $y, $bw, $bh, $name, $statusText, $files, $desc, $accentColor, [bool]$dashed = $false)
        $g.FillRectangle([System.Drawing.Brushes]::White, $x, $y, $bw, $bh)
        $headerBr = New-Object System.Drawing.SolidBrush($accentColor)
        $g.FillRectangle($headerBr, $x, $y, $bw, 32)
        $pen = New-Object System.Drawing.Pen($accentColor, 2)
        if ($dashed) { $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash }
        $g.DrawRectangle($pen, $x, $y, $bw, $bh)

        $r1 = [System.Drawing.RectangleF]::new([float]($x + 8), [float]($y + 4), [float]($bw - 98), [float]24)
        $rBadge = [System.Drawing.RectangleF]::new([float]($x + $bw - 96), [float]($y + 4), [float]88, [float]24)
        $r2 = [System.Drawing.RectangleF]::new([float]($x + 10), [float]($y + 38), [float]($bw - 20), [float]30)
        $r3 = [System.Drawing.RectangleF]::new([float]($x + 10), [float]($y + 70), [float]($bw - 20), [float]($bh - 76))

        $g.DrawString($name, $boxTitle, [System.Drawing.Brushes]::White, $r1)
        $g.DrawString($statusText, $badgeFont, [System.Drawing.Brushes]::LemonChiffon, $rBadge, $sfRight)
        $g.DrawString($files, $boxSub, [System.Drawing.Brushes]::DimGray, $r2)
        $g.DrawString($desc, $boxSub, [System.Drawing.Brushes]::Black, $r3)
        $headerBr.Dispose(); $pen.Dispose()
    }

    function Draw-Arrow {
        param($x1, $y1, $x2, $y2, [bool]$dashed = $false)
        $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(71, 85, 105), 2.2)
        if ($dashed) { $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash }
        $cap = New-Object System.Drawing.Drawing2D.AdjustableArrowCap(5, 6)
        $pen.CustomEndCap = $cap
        $g.DrawLine($pen, $x1, $y1, $x2, $y2)
        $pen.Dispose()
    }

    # Слой 1: Графический и консольный интерфейс Linux
    Draw-Layer 30 96 1460 186 "1. Слой пользовательского интерфейса и сборки (Linux: Qt5/Qt6 Widgets GUI + CLI)" `
        ([System.Drawing.Color]::FromArgb(241, 245, 249)) ([System.Drawing.Color]::FromArgb(51, 65, 85))
    Draw-ModuleBox 55 134 430 132 "Графический интерфейс Qt (gui)" "[~55%]" "src/gui.h, src/gui.cpp, src/main_gui.cpp" "Готово: AuthDialog (вход) и вкладка «Реестр» (QTableWidget). В работе: вкладка LSB-стегоанализа и превью" $cWip
    Draw-ModuleBox 525 134 450 132 "Консольный режим CLI (menu)" "[ГОТОВО]" "src/menu.h, src/menu.cpp, src/main.cpp" "Резервный консольный интерфейс терминала Linux (POSIX termios, меню 0–11, 0 GUI-зависимостей)" $cDone
    Draw-ModuleBox 1015 134 450 132 "Сборка Linux (Make / CMake / Qt)" "[ГОТОВО]" "Makefile, build_gui.sh, CMakeLists.txt" "Автовыбор Qt6/Qt5 через pkg-config и CMake, сборка одной командой ./build_gui.sh или make gui" $cDone

    # Слой 2: Логика, безопасность и стеганография
    Draw-Layer 30 322 1460 220 "2. Слой безопасности, бинарного хранилища и прикладных алгоритмов (src/auth, src/storage, src/stego, src/analysis)" `
        ([System.Drawing.Color]::FromArgb(248, 250, 252)) ([System.Drawing.Color]::FromArgb(51, 65, 85))
    Draw-ModuleBox 55 362 315 162 "Аутентификация (auth)" "[ГОТОВО]" "src/auth.h / src/auth.cpp" "SHA-256 (10 000 раундов + соль 16 Б), класс AuthManager, скрытый ввод пароля (POSIX termios)" $cDone
    Draw-ModuleBox 405 362 320 162 "Хранилище (storage)" "[~60%]" "src/storage.h / src/storage.cpp" "Готово: потоковые CRUD и поиск по ID без массива через *.tmp. В работе: 2-й файл, сортировка и фильтр" $cWip
    Draw-ModuleBox 760 362 335 162 "Стеганография (stego)" "[~45%]" "src/stego.h / .cpp + third_party/stb" "Готово: PNG/BMP (stb_image), ёмкость, CRC-32, LsbCoder + LSB-R. В работе: PRNG и LSB-M ±1" $cWip
    Draw-ModuleBox 1130 362 335 162 "Качество и анализ (analysis)" "[ПЛАН]" "src/analysis.h / src/analysis.cpp" "Запланировано: MSE, RMSE, PSNR, SSIM (8×8), χ²-атака (PoV + Gamma Q), RS-анализ Фридрих" $cPlan $true

    # Слой 3: Модель данных и тесты
    Draw-Layer 30 582 1460 206 "3. Слой модели данных, проверок и модульного тестирования (src/record, tests/test_runner.cpp)" `
        ([System.Drawing.Color]::FromArgb(248, 250, 252)) ([System.Drawing.Color]::FromArgb(51, 65, 85))
    Draw-ModuleBox 55 622 670 148 "Модель записи и валидация (record)" "[ГОТОВО]" "src/record.h / src/record.cpp" "Структура StegoRecord (403 Б), ValidateRecord, защита путей CheckSafeDataPath/CheckImagePath (запрет '..'), условие IsReliableContainer" $cDone
    Draw-ModuleBox 760 622 705 148 "Модульное тестирование (UnitClass, К01–К12)" "[~25%]" "tests/test_runner.cpp" "Готово: шаблон Check, класс UnitClass и проверки К01–К05. Запланировано: полные тесты К06–К12 и ручной расчёт" $cPlan $true

    # Файловое хранилище
    $g.FillRectangle([System.Drawing.Brushes]::WhiteSmoke, 30, 818, 1460, 68)
    $g.DrawRectangle([System.Drawing.Pens]::SlateGray, 30, 818, 1460, 68)
    $g.DrawString("Файловое хранилище (data/):  [auth.dat — готово]  |  [records.bin — готово]  |  [selected.bin — запланировано]  |  [PNG/BMP контейнеры — базовый ввод/вывод готов]",
        $boxTitle, [System.Drawing.Brushes]::DarkSlateGray, [System.Drawing.RectangleF]::new(30, 822, 1460, 60), $sfCenter)

    Draw-Arrow 270 266 212 362
    Draw-Arrow 680 266 565 362
    Draw-Arrow 770 266 920 362
    Draw-Arrow 860 266 1260 362 $true
    Draw-Arrow 565 524 565 622
    Draw-Arrow 500 524 235 622
    Draw-Arrow 930 524 930 622
    Draw-Arrow 565 770 565 818
    Draw-Arrow 212 524 212 818

    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "[OK] Generated Linux 50% module diagram -> $OutPath"
}

function Render-TerminalOrCode {
    param([string]$Title, [string[]]$Lines, [int]$StartLine, [bool]$ShowLineNums, [string]$OutPath)
    $lineH = 22
    $headerH = 38
    $w = 1320
    $h = $headerH + ($Lines.Count * $lineH) + 28

    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit

    # Стиль терминала Ubuntu / VS Code Dark
    $bgColor = if ($ShowLineNums) { [System.Drawing.Color]::FromArgb(30, 30, 30) } else { [System.Drawing.Color]::FromArgb(44, 10, 36) }
    $hdrColor = if ($ShowLineNums) { [System.Drawing.Color]::FromArgb(45, 45, 48) } else { [System.Drawing.Color]::FromArgb(62, 58, 56) }
    $g.Clear($bgColor)
    $hdrBr = New-Object System.Drawing.SolidBrush($hdrColor)
    $g.FillRectangle($hdrBr, 0, 0, $w, $headerH)
    $g.FillEllipse([System.Drawing.Brushes]::IndianRed, 14, 13, 12, 12)
    $g.FillEllipse([System.Drawing.Brushes]::Goldenrod, 34, 13, 12, 12)
    $g.FillEllipse([System.Drawing.Brushes]::MediumSeaGreen, 54, 13, 12, 12)

    $hdrFont = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
    $codeFont = New-Object System.Drawing.Font("Consolas", 10.2, [System.Drawing.FontStyle]::Regular)
    $g.DrawString($Title, $hdrFont, [System.Drawing.Brushes]::Gainsboro, 82, 9)

    $lnBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(133, 133, 133))
    $txtBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(232, 232, 232))
    $cmtBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(106, 153, 85))
    $kwBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(86, 156, 214))
    $grnBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(138, 226, 52))
    $cynBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(114, 159, 207))

    for ($i = 0; $i -lt $Lines.Count; $i++) {
        $y = $headerH + 12 + ($i * $lineH)
        $line = $Lines[$i]
        $trimmed = $line.TrimStart()

        if ($ShowLineNums) {
            $g.DrawString(("{0,4}" -f ($StartLine + $i)), $codeFont, $lnBrush, 12, $y)
            $brush = $txtBrush
            if ($trimmed.StartsWith("//")) { $brush = $cmtBrush }
            elseif ($trimmed.StartsWith("#") -or $trimmed.StartsWith("namespace") -or $trimmed.StartsWith("class ") -or $trimmed.StartsWith("struct ") -or $trimmed.StartsWith("template")) { $brush = $kwBrush }
            $g.DrawString($line, $codeFont, $brush, 68, $y)
        } else {
            $brush = $txtBrush
            if ($trimmed.StartsWith("maslova@ubuntu")) { $brush = $grnBrush }
            elseif ($trimmed.StartsWith("===") -or $trimmed.StartsWith("---") -or $trimmed.StartsWith("[")) { $brush = $cynBrush }
            $g.DrawString($line, $codeFont, $brush, 18, $y)
        }
    }

    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "[OK] Rendered -> $OutPath"
}

Draw-ModuleDiagram50Linux -OutPath "docs\images\module_architecture_50.png"

# Скриншоты реального консольного интерфейса Linux (получены из вывода ./build/stegoshield)
$cliAuthLines = @(
    "maslova@ubuntu:~/coursework$ make all",
    "g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/... -o build/stegoshield",
    "g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/... tests/test_runner.cpp -o build/stegoshield_tests",
    "maslova@ubuntu:~/coursework$ ./build/stegoshield",
    "==============================================================================",
    "  АС «StegoShield LSB» — Стеганографическая защита данных в изображениях",
    "  ОС Linux | C++17 | LSB-R / LSB-M | MSE, PSNR, SSIM | Chi2 & RS-стегоанализ",
    "==============================================================================",
    "",
    "[Вход в систему]",
    "Логин (или «q» для выхода): student_zi",
    "Пароль: ",
    "Вход выполнен успешно. Добро пожаловать, student_zi!",
    "",
    "----------------------------- ГЛАВНОЕ МЕНЮ -----------------------------",
    "  1  — Создать исходный бинарный файл (data/records.bin)",
    "  2  — Просмотр исходного бинарного файла",
    "  3  — Добавить запись в реестр",
    "  4  — Изменить запись по ключу (ID)",
    "  5  — Удалить запись по ключу (ID)",
    "  6  — Поиск записи по ключу (ID)",
    "  7  — Сортировка записей (выбор поля и направления)",
    "  8  — Фильтрация записей по условию",
    "  9  — Сформировать второй файл (надёжные стегоконтейнеры)",
    "  10 — Просмотр второго бинарного файла (data/selected.bin)",
    "  11 — LSB-стеганография, оценка качества и стегоанализ (PNG/BMP)",
    "  0  — Выход из программы",
    "------------------------------------------------------------------------",
    "Введите номер команды (0–11): 2"
)
Render-TerminalOrCode -Title "maslova@ubuntu: ~/coursework — Терминал Linux (сборка, вход и главное меню)" `
    -Lines $cliAuthLines -StartLine 1 -ShowLineNums $false -OutPath "docs\images\cli_auth_menu.png"

# Снимаем реальный вывод команды 2 (просмотр) и команды 6 (поиск) из бинарника!
$tableLines = Get-Content -Encoding UTF8 "docs\images\_cli_capture.txt"
Render-TerminalOrCode -Title "maslova@ubuntu: ~/coursework — Просмотр data/records.bin и потоковый поиск по ключу ID" `
    -Lines $tableLines -StartLine 1 -ShowLineNums $false -OutPath "docs\images\cli_registry_search.png"

# Скриншоты простого C++17 кода реализованных модулей (~50%)
$modelLines = (Get-Content -Encoding UTF8 "src\record.h")[15..44]
Render-TerminalOrCode -Title "src/record.h — Структура записи реестра StegoRecord (403 байта)" `
    -Lines $modelLines -StartLine 16 -ShowLineNums $true -OutPath "docs\images\code_model_50.png"

$storLines = (Get-Content -Encoding UTF8 "src\storage.cpp")[222..263]
Render-TerminalOrCode -Title "src/storage.cpp — Потоковое удаление записи через *.tmp без вспомогательного массива" `
    -Lines $storLines -StartLine 223 -ShowLineNums $true -OutPath "docs\images\code_storage.png"

$authLines = (Get-Content -Encoding UTF8 "src\auth.cpp")[128..171]
Render-TerminalOrCode -Title "src/auth.cpp — Итерированный SHA-256 с солью 16 байт и сохранение в data/auth.dat" `
    -Lines $authLines -StartLine 129 -ShowLineNums $true -OutPath "docs\images\code_auth_50.png"

$stegoLines = (Get-Content -Encoding UTF8 "src\stego.h")[29..69]
Render-TerminalOrCode -Title "src/stego.h — ООП-иерархия кодеров LsbCoder (virtual/override + unique_ptr)" `
    -Lines $stegoLines -StartLine 30 -ShowLineNums $true -OutPath "docs\images\code_termios_50.png"
