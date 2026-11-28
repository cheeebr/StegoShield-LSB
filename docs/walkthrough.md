# Обзор реализации: АС «StegoShield LSB» (C++17, Linux)

## Состав проекта

Разработан полный программно-документационный комплекс **АС «StegoShield LSB»** на языке **C++17** для **ОС Linux** в соответствии с Техническим заданием кафедры «Защита информации» НГТУ (ГОСТ 34.602-2020):

### 1. Исходный код (`src/`)
- [record.h](../src/record.h) / [record.cpp](../src/record.cpp) — структура `StegoRecord` (403 байта), валидация полей `ValidateRecord`, проверка путей (`CheckSafeDataPath`, `CheckImagePath` с запретом `..`), условие отбора во второй файл `IsReliableContainer`.
- [auth.h](../src/auth.h) / [auth.cpp](../src/auth.cpp) — реализация SHA-256 (FIPS 180-4), класс `AuthManager` (соль 16 байт + 10 000 раундов, `data/auth.dat` без открытого пароля) и скрытый ввод пароля `ReadPasswordHidden` (POSIX `termios`).
- [storage.h](../src/storage.h) / [storage.cpp](../src/storage.cpp) — класс `RecordStorage`: потоковое чтение, поиск по ID, добавление, изменение и удаление строго **без вспомогательного массива** (через временный файл `*.tmp` + `remove`/`rename`), второй файл `data/selected.bin`, сортировка и фильтрация через `vector<StegoRecord>`.
- [stego.h](../src/stego.h) / [stego.cpp](../src/stego.cpp) — загрузка/сохранение PNG и BMP без потерь (`third_party/stb`), `CalcCapacityBytes`, `CalcCrc32` и ООП-иерархия `LsbCoder` (`LSB-R посл.`, `LSB-R PRNG`, `LSB-M ±1`) с `unique_ptr`.
- [analysis.h](../src/analysis.h) / [analysis.cpp](../src/analysis.cpp) — оценка визуального качества (`MSE`, `RMSE`, `PSNR`, `SSIM` 8×8) и статистический стегоанализ ($\chi^2$-атака и `RS`-анализ Фридрих).
- [gui.h](../src/gui.h) / [gui.cpp](../src/gui.cpp) / [main_gui.cpp](../src/main_gui.cpp) — графический интерфейс Linux на **Qt5 / Qt6 Widgets** (`AuthDialog`, `RecordDialog`, `MainWindow`, таблица `QTableWidget` и 3 визуальных превью `QPixmap`).
- [menu.h](../src/menu.h) / [menu.cpp](../src/menu.cpp) / [main.cpp](../src/main.cpp) — резервный консольный интерфейс (меню `0–11`).

### 2. Тестирование и документация
- [test_runner.cpp](../tests/test_runner.cpp) — автотесты К01–К12 на базе `UnitClass` и шаблона `Check` (0 ошибок, 100% прохождение).
- [TZ_Individual.docx](TZ_Individual.docx) / [TZ_Individual.md](TZ_Individual.md) — Титульный лист + Лист задания + ТЗ по ГОСТ 34.602-2020 + Приложение А.
- [Explanatory_Note.docx](Explanatory_Note.docx) / [Explanatory_Note.md](Explanatory_Note.md) / [Explanatory_Note.tex](Explanatory_Note.tex) — Пояснительная записка с теоретическим обоснованием, нативными формулами Word OMML, руководствами и контрольным примером.
- [По курсовой работе выполнено.docx](По%20курсовой%20работе%20выполнено.docx) — Отчёт о промежуточном выполнении (~50%).
