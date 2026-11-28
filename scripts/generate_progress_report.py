#!/usr/bin/env python3
"""
Генератор отчёта о промежуточном выполнении курсовой работы (~50% готовности, ОС Linux):
  docs/По курсовой работе выполнено.docx
"""

import os
import struct
import zipfile
from xml.sax.saxutils import escape

W_NS   = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS   = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS  = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS   = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"


def png_dimensions(path: str) -> tuple[int, int]:
    with open(path, "rb") as f:
        header = f.read(24)
    if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", header[16:24])
        return w, h
    return (1200, 700)


def run(text: str, sz: int = 28, bold: bool = False, italic: bool = False,
        font: str = "Times New Roman") -> str:
    b = "<w:b/>" if bold else ""
    i = "<w:i/>" if italic else ""
    return (
        f'<w:r><w:rPr>'
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
        f'{b}{i}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
        f'</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
    )


def p_text(text: str, sz: int = 28, bold: bool = False, italic: bool = False,
           align: str = "both", first_line: int = 709, line: int = 360,
           before: int = 0, after: int = 0, page_break: bool = False, keep_next: bool = False) -> str:
    pb = "<w:pageBreakBefore/>" if page_break else ""
    kn = "<w:keepNext/>" if keep_next else ""
    ind = f'<w:ind w:firstLine="{first_line}"/>' if first_line > 0 else ""
    return (
        f'<w:p><w:pPr>{pb}{kn}<w:jc w:val="{align}"/>{ind}'
        f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
        f'</w:pPr>{run(text, sz=sz, bold=bold, italic=italic)}</w:p>'
    )


def make_table(rows: list[list[str]], col_widths: list[int], center_cols: set[int] | None = None, font_size: int = 22) -> str:
    center_cols = center_cols or set()
    total = sum(col_widths)
    borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
    )
    cell_mar = (
        '<w:tblCellMar>'
        '<w:top w:w="60" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/>'
        '<w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
        '</w:tblCellMar>'
    )
    xml_rows = []
    for r_idx, row in enumerate(rows):
        is_hdr = (r_idx == 0)
        tr_pr = '<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if is_hdr else '<w:trPr><w:cantSplit/></w:trPr>'
        cells = []
        for c_idx, width in enumerate(col_widths):
            val = row[c_idx] if c_idx < len(row) else ""
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="E8EEF5"/>' if is_hdr else ""
            al = "center" if (is_hdr or c_idx in center_cols) else "left"
            cell_p = p_text(val, sz=font_size, bold=is_hdr, align=al, first_line=0, line=260)
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>{cell_p}</w:tc>'
            )
        xml_rows.append(f'<w:tr>{tr_pr}{"".join(cells)}</w:tr>')

    return (
        f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/>{borders}{cell_mar}</w:tblPr>'
        f'{"".join(xml_rows)}</w:tbl>'
        f'<w:p><w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr></w:p>'
    )


def make_image_paragraph(rel_id: str, doc_pr_id: int, img_name: str,
                         width_px: int, height_px: int, max_width_mm: float = 162.0) -> str:
    max_cx = int(max_width_mm * 36000)
    max_cy = int(195.0 * 36000)
    cx = max_cx
    cy = int(cx * (height_px / max(1, width_px)))
    if cy > max_cy:
        cy = max_cy
        cx = int(cy * (width_px / max(1, height_px)))

    return (
        f'<w:p><w:pPr><w:jc w:val="center"/><w:keepNext/>'
        f'<w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/></w:pPr>'
        f'<w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{escape(img_name)}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic>'
        f'<pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{escape(img_name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic>'
        f'</a:graphicData></a:graphic>'
        f'</wp:inline></w:drawing></w:r></w:p>'
    )


def build_report(root_dir: str, out_path: str) -> None:
    img_dir = os.path.join(root_dir, "docs", "images")
    media_entries: list[tuple[str, str, str]] = []

    def add_figure(blocks: list[str], filename: str, caption: str, max_w_mm: float = 162.0) -> None:
        disk_path = os.path.join(img_dir, filename)
        if not os.path.exists(disk_path):
            blocks.append(p_text(f"[Изображение {filename} не найдено]", sz=24, italic=True, align="center", first_line=0))
            return
        idx = len(media_entries) + 1
        rel_id = f"rIdImg{idx}"
        arch_name = f"media/img{idx}.png"
        media_entries.append((rel_id, arch_name, disk_path))
        w_px, h_px = png_dimensions(disk_path)
        blocks.append(make_image_paragraph(rel_id, 100 + idx, filename, w_px, h_px, max_width_mm=max_w_mm))
        blocks.append(p_text(caption, sz=24, italic=False, align="center", first_line=0, line=260, before=20, after=160))

    b: list[str] = []

    b.append(p_text("ФГБОУ ВО «Новосибирский государственный технический университет»",
                    sz=24, bold=True, align="center", first_line=0, line=260))
    b.append(p_text("Кафедра «Защита информации»", sz=24, align="center", first_line=0, line=260, after=120))
    b.append(p_text("ПО КУРСОВОЙ РАБОТЕ ВЫПОЛНЕНО", sz=32, bold=True, align="center",
                    first_line=0, line=320, before=60, after=60))
    b.append(p_text("(Отчёт о промежуточных результатах выполнения — готовность ~50%, ОС Linux)", sz=26, italic=True, align="center",
                    first_line=0, line=280, after=160))

    meta_rows = [
        ["Поле", "Значение"],
        ["Тема курсовой работы", "Разработка программного обеспечения для стеганографической защиты данных в изображениях методом LSB с оценкой качества и обнаруживаемости (АС «StegoShield LSB»)"],
        ["Исполнитель", "Маслова Анастасия Николаевна, студентка гр. АБ-521, факультет АВТФ"],
        ["Руководитель", "Архипова Анастасия Борисовна, доцент кафедры ЗИ, к.т.н."],
        ["Целевая ОС и стек", "ОС Linux, C++17 (GCC g++ -Wall -Wextra), Qt5/Qt6 Widgets (GUI) + CLI, GNU Make / CMake, stb_image (PNG, BMP)"],
        ["Общая готовность", "≈ 50% (выполнены проектирование, подсистема аутентификации SHA-256, бинарное хранилище без массива, консольное меню и базовый ввод/вывод изображений; в разработке — LSB-M/PRNG, метрики качества, стегоанализ и тесты К06–К12)"],
    ]
    b.append(make_table(meta_rows, [2800, 6555], font_size=21))

    # Раздел 1
    b.append(p_text("1. Промежуточный статус выполнения по календарному плану (~50%)",
                    sz=28, bold=True, align="left", first_line=0, before=140, after=80, keep_next=True))
    b.append(p_text(
        "На текущий момент полностью завершены этапы постановки задачи и проектирования модульной архитектуры "
        "под ОС Linux, а также выполнена примерно половина программной реализации на C++17: работают подсистема "
        "аутентификации (итерированный SHA-256 с солью и скрытый ввод пароля через POSIX termios), потоковое "
        "бинарное хранилище записей без вспомогательного массива, стартовое окно входа и таблица реестра Qt Widgets, "
        "консольный режим и базовый ввод/вывод изображений PNG/BMP. Детализация прогресса приведена в таблице 1."
    ))

    status_rows = [
        ["Этап календарного плана", "Выполнено", "Что сделано / что осталось"],
        ["1. Постановка задачи и анализ литературы", "100%", "Изучены требования ТЗ, методы LSB-R/LSB-M, метрики MSE/PSNR/SSIM, χ²-атака и RS-анализ Фридрих"],
        ["2. Структура данных и архитектура модулей", "100%", "Спроектированы StegoRecord (403 Б), форматы auth.dat и records.bin, схема модулей Linux и макеты Приложения А"],
        ["3. Написание кода программы (C++17, Linux)", "~55%", "Готово: record, auth (SHA-256), storage (потоковые CRUD и поиск без массива), базовые окна Qt (main_gui, вход и реестр), консольное меню и базовый LSB-R (stb_image). Осталось: LSB-M ±1, PRNG, метрики качества, χ²/RS-стегоанализ, 2-й файл, сортировка/фильтр"],
        ["4. Тестирование и отладка", "~20%", "Проверены базовые сценарии К01–К05. Предстоят автоматические проверки К06–К12 в UnitClass"],
        ["5. Оформление отчёта (пояснительная записка)", "~25%", "Оформлено ТЗ с титульником и листом задания, готов черновик теоретического раздела. Остались разделы испытаний и контрольный пример"],
        ["6. Сдача и защита (15.12.2026 г.)", "0%", "Запланировано после завершения разработки и полного цикла испытаний"],
    ]
    b.append(make_table(status_rows, [2750, 1250, 5355], center_cols={1}, font_size=20))

    # Раздел 2: Схема модулей
    b.append(p_text("2. Схема модулей проекта и статус их реализации",
                    sz=28, bold=True, align="left", first_line=0, before=120, after=80, page_break=True, keep_next=True))
    b.append(p_text(
        "Архитектура АС «StegoShield LSB» для ОС Linux разделена на 3 слоя (п. 4.1 ТЗ). "
        "На рисунке 1 зелёным цветом выделены уже завершённые модули, оранжевым — модули в активной "
        "разработке, серым пунктиром — запланированные модули оценки качества, стегоанализа и итогового тестирования."
    ))
    add_figure(b, "module_architecture_50.png", "Рисунок 1 — Схема модулей АС «StegoShield LSB» (Linux, C++17) с промежуточным статусом (~50%)")

    # Раздел 3: Скриншоты работы программы в Linux
    b.append(p_text("3. Демонстрация сборки и работы базовых функций (ОС Linux)",
                    sz=28, bold=True, align="left", first_line=0, before=120, after=80, page_break=True, keep_next=True))
    b.append(p_text(
        "К текущему контрольному сроку проект собирается в ОС Linux без предупреждений (g++ -std=c++17 -O2 -Wall -Wextra): "
        "работают аутентификация с проверкой SHA-256 и скрытым вводом пароля (рисунок 2), табличный потоковый просмотр "
        "бинарного файла data/records.bin и поиск записи по ключу ID без вспомогательного массива (рисунок 3)."
    ))

    add_figure(b, "cli_auth_menu.png", "Рисунок 2 — Сборка проекта, вход в систему (POSIX termios) и меню операций АС «StegoShield LSB» в Linux")
    add_figure(b, "cli_registry_search.png", "Рисунок 3 — Потоковый просмотр исходного файла data/records.bin и поиск записи по ключу ID=3")

    # Раздел 4: Простые и законченные фрагменты исходного кода (C++17)
    b.append(p_text("4. Фрагменты исходного кода реализованных модулей (C++17)",
                    sz=28, bold=True, align="left", first_line=0, before=120, after=80, page_break=True, keep_next=True))
    b.append(p_text(
        "Ниже приведены ключевые законченные фрагменты исходного кода проекта: точка входа графического приложения "
        "Qt (src/main_gui.cpp), фиксированная бинарная структура StegoRecord (src/record.h), проверка безопасности "
        "путей и условия отбора надёжных контейнеров (src/record.cpp), потоковый поиск и удаление записи через "
        "временный файл *.tmp без вспомогательного массива (src/storage.cpp), итерированное хеширование пароля "
        "SHA-256 с солью (src/auth.cpp), а также базовые функции расчёта ёмкости и визуализации LSB (src/stego.cpp)."
    ))

    add_figure(b, "code_main_gui.png", "Рисунок 4 — Точка входа src/main_gui.cpp: запуск диалога входа AuthDialog и главного окна MainWindow")
    add_figure(b, "code_model_50.png", "Рисунок 5 — Фрагмент src/record.h: фиксированная структура записи StegoRecord (403 байта)")
    add_figure(b, "code_validation.png", "Рисунок 6 — Фрагмент src/record.cpp: проверка безопасности путей (запрет '..') и формата PNG/BMP")
    add_figure(b, "code_find.png", "Рисунок 7 — Фрагмент src/storage.cpp: потоковый поиск записи по ключу ID без вспомогательного массива")
    add_figure(b, "code_storage.png", "Рисунок 8 — Фрагмент src/storage.cpp: потоковое удаление записи через *.tmp без вспомогательного массива")
    add_figure(b, "code_auth_50.png", "Рисунок 9 — Фрагмент src/auth.cpp: итерированное хеширование пароля SHA-256 с солью (10 000 раундов)")
    add_figure(b, "code_stego_simple.png", "Рисунок 10 — Фрагмент src/stego.cpp: расчёт ёмкости контейнера, карта разности и LSB-плоскость")

    # Раздел 5: План оставшихся ~50% работ
    b.append(p_text("5. Перечень оставшихся работ (~50%) до защиты 15.12.2026 г.",
                    sz=28, bold=True, align="left", first_line=0, before=160, after=80, keep_next=True))
    b.append(p_text("— Завершить реализацию модуля src/stego.cpp: добавить псевдослучайное распределение пикселей (LsbReplacePrng по SHA-256 ключа) и метод LsbMatchingPm1 (±1), а также извлечение с проверкой CRC-32."))
    b.append(p_text("— Реализовать модуль оценки визуального качества и стегоанализа src/analysis.cpp (MSE, RMSE, PSNR, оконный SSIM 8×8, χ²-атака Вестфельда–Пфитцмана с неполной гамма-функцией Q и RS-анализ Фридрих)."))
    b.append(p_text("— Доработать графический интерфейс src/gui.cpp (Qt5/Qt6 Widgets): подключить вторую вкладку LSB-стегоанализа с 3 визуальными превью (оригинал, стегоконтейнер, карта разности ×64 / LSB-плоскость), диалоги сортировки, фильтрации и формирования второго файла data/selected.bin."))
    b.append(p_text("— Дополнить набор автоматических проверок К01–К12 в tests/test_runner.cpp (класс UnitClass), выполнить контрольный пример с ручным расчётом MSE/PSNR и завершить оформление пояснительной записки по ГОСТ."))

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
        '</Types>'
    )
    rels_root = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    img_rels = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{arch}"/>'
        for rid, arch, _ in media_entries
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
        f'{img_rels}'
        '</Relationships>'
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W_NS}">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
        '<w:sz w:val="28"/><w:szCs w:val="28"/><w:lang w:val="ru-RU"/>'
        '</w:rPr></w:rPrDefault></w:docDefaults></w:styles>'
    )
    footer = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:ftr xmlns:w="{W_NS}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
        '<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/></w:rPr>'
        '<w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
    )
    sect_pr = (
        '<w:sectPr>'
        '<w:footerReference w:type="default" r:id="rId2"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/>'
        '</w:sectPr>'
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
        f'<w:body>{"".join(b)}{sect_pr}</w:body></w:document>'
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels_root)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", styles)
        zf.writestr("word/footer1.xml", footer)
        zf.writestr("word/document.xml", doc_xml)
        for _, arch_name, disk_path in media_entries:
            zf.write(disk_path, f"word/{arch_name}")

    print(f"[OK] Сформирован Linux-отчёт (~50%, {len(media_entries)} изображений): {out_path}")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build_report(root, os.path.join(root, "docs", "По курсовой работе выполнено.docx"))
