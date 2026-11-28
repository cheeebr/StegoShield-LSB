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
    $lineH = 24
    $headerH = 38
    $w = 1220
    $h = $headerH + ($Lines.Count * $lineH) + 30

    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit

    if ($ShowLineNums) {
        # Светлая простая тема для кода (удобно читать в Word и печатать)
        $bgColor  = [System.Drawing.Color]::FromArgb(252, 253, 255)
        $hdrColor = [System.Drawing.Color]::FromArgb(236, 241, 248)
        $g.Clear($bgColor)
        $hdrBr = New-Object System.Drawing.SolidBrush($hdrColor)
        $g.FillRectangle($hdrBr, 0, 0, $w, $headerH)
        $borderPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(196, 206, 220), 1.5)
        $g.DrawRectangle($borderPen, 0, 0, $w - 1, $h - 1)
        $g.DrawLine($borderPen, 0, $headerH, $w, $headerH)

        $hdrFont  = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
        $codeFont = New-Object System.Drawing.Font("Consolas", 10.8, [System.Drawing.FontStyle]::Regular)
        $g.DrawString($Title, $hdrFont, [System.Drawing.Brushes]::DarkSlateGray, 16, 9)

        $lnBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(135, 145, 160))
        $txtBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 35, 45))
        $cmtBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(28, 125, 62))
        $kwBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(15, 82, 186))

        for ($i = 0; $i -lt $Lines.Count; $i++) {
            $y = $headerH + 12 + ($i * $lineH)
            $line = $Lines[$i]
            $trimmed = $line.TrimStart()
            $g.DrawString(("{0,4}" -f ($StartLine + $i)), $codeFont, $lnBrush, 10, $y)
            $brush = $txtBrush
            if ($trimmed.StartsWith("//")) { $brush = $cmtBrush }
            elseif ($trimmed.StartsWith("#") -or $trimmed.StartsWith("struct ") -or $trimmed.StartsWith("class ") -or $trimmed.StartsWith("using ")) { $brush = $kwBrush }
            $g.DrawString($line, $codeFont, $brush, 68, $y)
        }
        $hdrBr.Dispose(); $borderPen.Dispose()
    } else {
        # Аккуратный терминал Linux
        $bgColor  = [System.Drawing.Color]::FromArgb(36, 24, 42)
        $hdrColor = [System.Drawing.Color]::FromArgb(58, 54, 62)
        $g.Clear($bgColor)
        $hdrBr = New-Object System.Drawing.SolidBrush($hdrColor)
        $g.FillRectangle($hdrBr, 0, 0, $w, $headerH)
        $g.FillEllipse([System.Drawing.Brushes]::IndianRed, 14, 13, 12, 12)
        $g.FillEllipse([System.Drawing.Brushes]::Goldenrod, 34, 13, 12, 12)
        $g.FillEllipse([System.Drawing.Brushes]::MediumSeaGreen, 54, 13, 12, 12)

        $hdrFont  = New-Object System.Drawing.Font("Segoe UI", 10.5, [System.Drawing.FontStyle]::Bold)
        $codeFont = New-Object System.Drawing.Font("Consolas", 10.5, [System.Drawing.FontStyle]::Regular)
        $g.DrawString($Title, $hdrFont, [System.Drawing.Brushes]::Gainsboro, 82, 9)

        $txtBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(236, 236, 236))
        $grnBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(138, 226, 52))
        $cynBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(130, 185, 235))

        for ($i = 0; $i -lt $Lines.Count; $i++) {
            $y = $headerH + 12 + ($i * $lineH)
            $line = $Lines[$i]
            $trimmed = $line.TrimStart()
            $brush = $txtBrush
            if ($trimmed.StartsWith("user@linux")) { $brush = $grnBrush }
            elseif ($trimmed.StartsWith("===") -or $trimmed.StartsWith("---") -or $trimmed.StartsWith("[")) { $brush = $cynBrush }
            $g.DrawString($line, $codeFont, $brush, 18, $y)
        }
        $hdrBr.Dispose()
    }

    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "[OK] Rendered -> $OutPath"
}

Draw-ModuleDiagram50Linux -OutPath "docs\images\module_architecture_50.png"

# Упрощённый скриншот терминала Linux (актуальные команды сборки и входа)
$cliAuthLines = @(
    "user@linux:~/StegoShield-LSB$ make all",
    "g++ -std=c++17 -O2 -Wall -Wextra src/... -o build/stegoshield_cli",
    "g++ -std=c++17 -O2 -Wall -Wextra src/... tests/test_runner.cpp -o build/stegoshield_tests",
    "user@linux:~/StegoShield-LSB$ ./build/stegoshield_cli",
    "========================================================================",
    "  АС «StegoShield LSB» — Стеганографическая защита данных (Linux, C++17)",
    "========================================================================",
    "",
    "[Вход в систему]",
    "Логин (или «q» для выхода): student_zi",
    "Пароль: ",
    "Вход выполнен успешно. Добро пожаловать, student_zi!",
    "",
    "  1 — Создать исходный файл      |  7 — Сортировка записей",
    "  2 — Просмотр исходного файла   |  8 — Фильтрация записей",
    "  3 — Добавить запись            |  9 — Сформировать 2-й файл",
    "  4 — Изменить запись по ID      | 10 — Просмотр 2-го файла",
    "  5 — Удалить запись по ID       | 11 — LSB-стегоанализ (PNG/BMP)",
    "  6 — Поиск записи по ID         |  0 — Выход из программы",
    "Введите номер команды (0-11): 2"
)
Render-TerminalOrCode -Title "Терминал Linux — сборка, скрытый ввод пароля (termios) и меню" `
    -Lines $cliAuthLines -StartLine 1 -ShowLineNums $false -OutPath "docs\images\cli_auth_menu.png"

# Аккуратный просмотр и поиск по ключу ID=3
$tableLines = @(
    "user@linux:~/StegoShield-LSB$ ./build/stegoshield_cli",
    "[Исходный бинарный файл: data/records.bin]",
    "ID  Контейнер       Метод         Бит  Байт   Зап.%   PSNR   SSIM    Риск",
    "---------------------------------------------------------------------------",
    "1   Exp_LSBM_Low    LSB-M (±1)    1    1200   4.90    56.40  0.9994  Низкий",
    "2   Exp_LSBR_High   LSB-R (посл.) 1    12000  48.98   51.10  0.9960  Высокий",
    "3   Exp_PRNG_Low    LSB-R (PRNG)  1    900    3.67    58.20  0.9997  Низкий",
    "4   Exp_LSBR_4bit   LSB-R (посл.) 4    20000  81.63   32.50  0.9410  Высокий",
    "Всего записей: 4",
    "",
    "[Потоковый поиск по ключу ID=3 (без вспомогательного массива)]",
    "3   Exp_PRNG_Low    LSB-R (PRNG)  1    900    3.67    58.20  0.9997  Низкий"
)
Render-TerminalOrCode -Title "Терминал Linux — просмотр data/records.bin и поиск по ID" `
    -Lines $tableLines -StartLine 1 -ShowLineNums $false -OutPath "docs\images\cli_registry_search.png"

# Простые, полностью законченные фрагменты кода (светлая тема, 18-36 строк каждый)
$mainGuiLines = Get-Content -Encoding UTF8 "src\main_gui.cpp"
Render-TerminalOrCode -Title "src/main_gui.cpp — Точка входа графического приложения (Qt5/Qt6 Widgets)" `
    -Lines $mainGuiLines -StartLine 1 -ShowLineNums $true -OutPath "docs\images\code_main_gui.png"

$modelLines = (Get-Content -Encoding UTF8 "src\record.h")[15..35]
Render-TerminalOrCode -Title "src/record.h — Структура записи StegoRecord фиксированного размера (403 байта)" `
    -Lines $modelLines -StartLine 16 -ShowLineNums $true -OutPath "docs\images\code_model_50.png"

$recCppAll = Get-Content -Encoding UTF8 "src\record.cpp"
$pathLines = $recCppAll[57..81]
Render-TerminalOrCode -Title "src/record.cpp — Проверка безопасности путей (запрет '..') и формата PNG/BMP" `
    -Lines $pathLines -StartLine 58 -ShowLineNums $true -OutPath "docs\images\code_validation.png"

$storAll = Get-Content -Encoding UTF8 "src\storage.cpp"
$findLines = $storAll[183..200]
Render-TerminalOrCode -Title "src/storage.cpp — Потоковый поиск записи по ключу ID без вспомогательного массива" `
    -Lines $findLines -StartLine 184 -ShowLineNums $true -OutPath "docs\images\code_find.png"

$delLines = $storAll[284..319]
Render-TerminalOrCode -Title "src/storage.cpp — Потоковое удаление записи через *.tmp без вспомогательного массива" `
    -Lines $delLines -StartLine 285 -ShowLineNums $true -OutPath "docs\images\code_storage.png"

$authLines = (Get-Content -Encoding UTF8 "src\auth.cpp")[128..148]
Render-TerminalOrCode -Title "src/auth.cpp — Итерированное хеширование пароля SHA-256 с солью (10 000 раундов)" `
    -Lines $authLines -StartLine 129 -ShowLineNums $true -OutPath "docs\images\code_auth_50.png"

$stegoLines = (Get-Content -Encoding UTF8 "src\stego.cpp")[273..301]
Render-TerminalOrCode -Title "src/stego.cpp — Карта разности, LSB-плоскость и расчёт ёмкости контейнера" `
    -Lines $stegoLines -StartLine 274 -ShowLineNums $true -OutPath "docs\images\code_stego_simple.png"
