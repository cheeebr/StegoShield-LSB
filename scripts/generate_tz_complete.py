#!/usr/bin/env python3
"""
Генератор единого идеально отформатированного документа Word:
  docs/TZ_Individual.docx
включающего:
  1. Титульный лист (шаблон НГТУ, кафедра защиты информации, без номера страницы)
  2. Лист задания на курсовую работу (с календарным планом и подписями)
  3. Полное Техническое задание по ГОСТ 34.602-2020 (разделы 1–9 + Приложение А, таблицы А.1–А.7)

Параметры оформления по ГОСТ:
  - A4 (210 × 297 мм), поля: левое 30 мм, правое 15 мм, верхнее 20 мм, нижнее 20 мм
  - Шрифт: Times New Roman 14 пт (в таблицах 12 пт), полуторный интервал, абзацный отступ 1.25 см
  - Титульный лист не нумеруется (titlePg), остальные страницы пронумерованы снизу по центру
"""

import os
import zipfile
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/word/footer_first.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
</Types>
"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer_first.xml"/>
</Relationships>
"""

FOOTER_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr><w:jc w:val="center"/></w:pPr>
    <w:r>
      <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
      <w:fldChar w:fldCharType="begin"/>
    </w:r>
    <w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:t>2</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>
"""

FOOTER_FIRST_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p/>
</w:ftr>
"""

STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="28"/>
        <w:szCs w:val="28"/>
        <w:lang w:val="ru-RU"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:line="360" w:lineRule="auto" w:before="0" w:after="0"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:pPr>
      <w:jc w:val="both"/>
      <w:ind w:firstLine="709"/>
      <w:spacing w:line="360" w:lineRule="auto"/>
    </w:pPr>
  </w:style>
</w:styles>
"""


def run(text: str, sz: int = 28, bold: bool = False, italic: bool = False,
        underline: bool = False, font: str = "Times New Roman") -> str:
    b = "<w:b/>" if bold else ""
    i = "<w:i/>" if italic else ""
    u = '<w:u w:val="single"/>' if underline else ""
    return (
        f'<w:r><w:rPr>'
        f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
        f'{b}{i}{u}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
        f'</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
    )


def para(content_xml: str, align: str = "both", first_line: int = 709,
         line: int = 360, before: int = 0, after: int = 0,
         page_break: bool = False, keep_next: bool = False) -> str:
    pb = "<w:pageBreakBefore/>" if page_break else ""
    kn = "<w:keepNext/>" if keep_next else ""
    ind = f'<w:ind w:firstLine="{first_line}"/>' if first_line > 0 else ""
    return (
        f'<w:p><w:pPr>{pb}{kn}<w:jc w:val="{align}"/>{ind}'
        f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
        f'</w:pPr>{content_xml}</w:p>'
    )


def p_text(text: str, sz: int = 28, bold: bool = False, italic: bool = False,
           align: str = "both", first_line: int = 709, line: int = 360,
           before: int = 0, after: int = 0, page_break: bool = False, keep_next: bool = False) -> str:
    return para(
        run(text, sz=sz, bold=bold, italic=italic),
        align=align, first_line=first_line, line=line,
        before=before, after=after, page_break=page_break, keep_next=keep_next,
    )


def empty_p(after: int = 120, line: int = 240) -> str:
    return f'<w:p><w:pPr><w:spacing w:before="0" w:after="{after}" w:line="{line}" w:lineRule="auto"/></w:pPr></w:p>'


def make_borderless_two_col(left_paragraphs: list[str], right_paragraphs: list[str],
                            left_w: int = 4700, right_w: int = 4655) -> str:
    no_borders = (
        '<w:tblBorders>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    total = left_w + right_w
    left_xml = "".join(left_paragraphs)
    right_xml = "".join(right_paragraphs)
    return (
        f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/>{no_borders}</w:tblPr>'
        f'<w:tr>'
        f'<w:tc><w:tcPr><w:tcW w:w="{left_w}" w:type="dxa"/></w:tcPr>{left_xml}</w:tc>'
        f'<w:tc><w:tcPr><w:tcW w:w="{right_w}" w:type="dxa"/></w:tcPr>{right_xml}</w:tc>'
        f'</w:tr></w:tbl>'
    )


def make_table(rows: list[list[str]], col_widths: list[int],
               header_rows: int = 1, center_cols: set[int] | None = None,
               font_size: int = 22) -> str:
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
        '<w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
        '</w:tblCellMar>'
    )
    xml_rows = []
    for r_idx, row in enumerate(rows):
        is_hdr = r_idx < header_rows
        tr_pr = '<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if is_hdr else '<w:trPr><w:cantSplit/></w:trPr>'
        cells = []
        for c_idx, width in enumerate(col_widths):
            val = row[c_idx] if c_idx < len(row) else ""
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="E8EEF5"/>' if is_hdr else ""
            al = "center" if (is_hdr or c_idx in center_cols) else "left"
            cell_p = p_text(val, sz=font_size, bold=is_hdr, align=al, first_line=0, line=260)
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shd}'
                f'<w:vAlign w:val="center"/></w:tcPr>{cell_p}</w:tc>'
            )
        xml_rows.append(f'<w:tr>{tr_pr}{"".join(cells)}</w:tr>')

    return (
        f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/>{borders}{cell_mar}</w:tblPr>'
        f'{"".join(xml_rows)}</w:tbl>'
        f'{empty_p(after=120, line=240)}'
    )


def build_title_page() -> list[str]:
    """Страница 1: Титульный лист (по шаблону НГТУ из прикреплённого файла)."""
    b = []
    b.append(p_text("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
                    sz=24, bold=True, align="center", first_line=0, line=260))
    b.append(p_text("ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ УЧРЕЖДЕНИЕ",
                    sz=24, bold=True, align="center", first_line=0, line=260))
    b.append(p_text("ВЫСШЕГО ОБРАЗОВАНИЯ",
                    sz=24, bold=True, align="center", first_line=0, line=260))
    b.append(p_text("«НОВОСИБИРСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»",
                    sz=26, bold=True, align="center", first_line=0, line=280, before=40))
    b.append(p_text("Кафедра защиты информации",
                    sz=28, bold=False, align="center", first_line=0, line=280, before=80))

    b.append(empty_p(after=900))

    b.append(p_text("КУРСОВАЯ РАБОТА",
                    sz=36, bold=True, align="center", first_line=0, line=320))
    b.append(p_text("по дисциплине: «Программирование»",
                    sz=28, bold=False, align="center", first_line=0, line=320, before=120))
    b.append(p_text("на тему: «Разработка программного обеспечения для стеганографической защиты данных в изображениях методом LSB с оценкой качества и обнаруживаемости»",
                    sz=28, bold=True, align="center", first_line=0, line=340, before=120))
    b.append(p_text("ТЕХНИЧЕСКОЕ ЗАДАНИЕ",
                    sz=30, bold=True, align="center", first_line=0, line=320, before=260))

    b.append(empty_p(after=950))

    left_col = [
        p_text("Выполнила:", sz=26, bold=True, align="left", first_line=0, line=280),
        p_text("Студентка гр. АБ-521, АВТФ", sz=26, align="left", first_line=0, line=280),
        p_text("Маслова Анастасия Николаевна", sz=26, align="left", first_line=0, line=280),
        p_text("«___» ____________ 2026 г.", sz=26, align="left", first_line=0, line=280, before=80),
        p_text("_______________________", sz=26, align="left", first_line=0, line=260, before=120),
        p_text("              (подпись)", sz=20, italic=True, align="left", first_line=0, line=220),
    ]
    right_col = [
        p_text("Проверил:", sz=26, bold=True, align="left", first_line=0, line=280),
        p_text("доцент кафедры ЗИ, к.т.н.", sz=26, align="left", first_line=0, line=280),
        p_text("Архипова А. Б.", sz=26, align="left", first_line=0, line=280),
        p_text("«___» ____________ 2026 г.", sz=26, align="left", first_line=0, line=280, before=80),
        p_text("_______________________", sz=26, align="left", first_line=0, line=260, before=120),
        p_text("              (подпись)", sz=20, italic=True, align="left", first_line=0, line=220),
    ]
    b.append(make_borderless_two_col(left_col, right_col))

    b.append(empty_p(after=1200))
    b.append(p_text("Новосибирск 2026", sz=28, bold=False, align="center", first_line=0, line=280))
    return b


def build_assignment_sheet() -> list[str]:
    """Страница 2: Лист задания на курсовую работу (из прикреплённого файла)."""
    b = []
    b.append(p_text("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ РОССИЙСКОЙ ФЕДЕРАЦИИ",
                    sz=22, bold=True, align="center", first_line=0, line=240, page_break=True))
    b.append(p_text("ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ УЧРЕЖДЕНИЕ",
                    sz=22, bold=True, align="center", first_line=0, line=240))
    b.append(p_text("ВЫСШЕГО ОБРАЗОВАНИЯ",
                    sz=22, bold=True, align="center", first_line=0, line=240))
    b.append(p_text("«НОВОСИБИРСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»",
                    sz=24, bold=True, align="center", first_line=0, line=260))

    b.append(para(
        run("Кафедра ", sz=24) + run("Защита информации", sz=24, bold=True, underline=True),
        align="center", first_line=0, line=260, before=100
    ))
    b.append(p_text("(полное название кафедры)", sz=18, italic=True, align="center", first_line=0, line=200))

    # Блок УТВЕРЖДАЮ справа
    b.append(make_borderless_two_col(
        [empty_p(after=0, line=200)],
        [
            p_text("УТВЕРЖДАЮ", sz=24, bold=True, align="left", first_line=0, line=240, before=60),
            p_text("Зав. кафедрой  Иванов А. В.", sz=24, align="left", first_line=0, line=240),
            p_text("___________________________", sz=24, align="left", first_line=0, line=240, before=40),
            p_text("         (подпись, дата)", sz=18, italic=True, align="left", first_line=0, line=200),
        ],
        left_w=5400, right_w=3955,
    ))

    b.append(p_text("ЗАДАНИЕ НА КУРСОВУЮ РАБОТУ",
                    sz=28, bold=True, align="center", first_line=0, line=280, before=140, after=100))

    def field_line(label: str, value: str, hint: str) -> None:
        b.append(para(
            run(label + " ", sz=24) + run(value, sz=24, bold=True, underline=True),
            align="left", first_line=0, line=260, before=40
        ))
        b.append(p_text(hint, sz=18, italic=True, align="center", first_line=0, line=200))

    field_line("Студенту:", "Масловой Анастасии Николаевне", "(фамилия, имя, отчество)")
    field_line("Направление подготовки:", "10.03.01 «Информационная безопасность»",
               "(код и наименование направления подготовки бакалавра)")
    field_line("Факультет:", "Факультет автоматики и вычислительной техники (АВТФ)",
               "(полное название факультета)")
    field_line(
        "Тема:",
        "Разработка программного обеспечения для стеганографической защиты данных в изображениях методом LSB с оценкой качества и обнаруживаемости",
        "(наименование темы курсовой работы)"
    )

    b.append(p_text("Календарный план", sz=26, bold=True, align="center",
                    first_line=0, line=280, before=120, after=60, keep_next=True))

    cal_rows = [
        ["Наименование задач (мероприятий), составляющих задание",
         "Дата выполнения задачи (мероприятия)",
         "Подпись руководителя"],
        ["1", "2", "3"],
        ["Развернутая постановка задачи, изучение необходимой научно-технической литературы", "15.10.2026 г.", ""],
        ["Разработка структуры данных и алгоритма решения задачи", "01.11.2026 г.", ""],
        ["Написание текста задачи", "20.11.2026 г.", ""],
        ["Тестирование и отладка программного продукта", "01.12.2026 г.", ""],
        ["Оформление отчета о проделанной работе", "10.12.2026 г.", ""],
        ["Сдача работы руководителю и ее защита", "15.12.2026 г.", ""],
    ]
    b.append(make_table(cal_rows, [5355, 2200, 1800], header_rows=2, center_cols={1, 2}, font_size=21))

    b.append(p_text("Задание согласовано и принято к исполнению.",
                    sz=24, bold=True, align="left", first_line=0, line=260, before=40, after=80))

    sig_left = [
        p_text("Руководитель от НГТУ", sz=24, bold=True, align="left", first_line=0, line=260),
        para(run("Архипова Анастасия Борисовна", sz=24, underline=True), align="left", first_line=0, line=260, before=40),
        p_text("(фамилия, имя, отчество)", sz=18, italic=True, align="left", first_line=0, line=200),
        para(run("доцент кафедры ЗИ, к.т.н.", sz=24, underline=True), align="left", first_line=0, line=260, before=40),
        p_text("(ученая степень, ученое звание)", sz=18, italic=True, align="left", first_line=0, line=200),
        p_text("______________________________", sz=24, align="left", first_line=0, line=260, before=80),
        p_text("(подпись, дата)", sz=18, italic=True, align="left", first_line=0, line=200),
    ]
    sig_right = [
        p_text("Студент", sz=24, bold=True, align="left", first_line=0, line=260),
        para(run("Маслова Анастасия Николаевна", sz=24, underline=True), align="left", first_line=0, line=260, before=40),
        p_text("(фамилия, имя, отчество)", sz=18, italic=True, align="left", first_line=0, line=200),
        para(run("АВТФ, АБ-521", sz=24, underline=True), align="left", first_line=0, line=260, before=40),
        p_text("(факультет, группа)", sz=18, italic=True, align="left", first_line=0, line=200),
        p_text("______________________________", sz=24, align="left", first_line=0, line=260, before=80),
        p_text("(подпись, дата)", sz=18, italic=True, align="left", first_line=0, line=200),
    ]
    b.append(make_borderless_two_col(sig_left, sig_right))
    return b


def h1(text: str, page_break: bool = False) -> str:
    return p_text(text, sz=28, bold=True, align="left", first_line=0, line=360,
                  before=200, after=100, page_break=page_break, keep_next=True)


def h2(text: str) -> str:
    return p_text(text, sz=28, bold=True, align="left", first_line=0, line=360,
                  before=140, after=60, keep_next=True)


def body(text: str) -> str:
    return p_text(text, sz=28, align="both", first_line=709, line=360)


def bullet(text: str) -> str:
    return p_text("— " + text, sz=28, align="both", first_line=709, line=360)


def build_tz_body() -> list[str]:
    """Страница 3 и далее: Полное Техническое задание по ГОСТ 34.602-2020 + Приложение А."""
    b = []

    # Заголовок ТЗ с новой страницы
    b.append(p_text("ТЕХНИЧЕСКОЕ ЗАДАНИЕ", sz=30, bold=True, align="center",
                    first_line=0, line=320, page_break=True))
    b.append(p_text("на разработку автоматизированной системы «StegoShield LSB»",
                    sz=28, bold=True, align="center", first_line=0, line=320, after=160))

    # Карточка индивидуального варианта
    b.append(h2("Карточка индивидуального варианта"))
    card_rows = [
        ["Параметр", "Значение"],
        ["Полное наименование АС", "Автоматизированная система стеганографической защиты данных в изображениях методом LSB с оценкой качества и обнаруживаемости"],
        ["Условное обозначение АС", "АС «StegoShield LSB»"],
        ["Разработчик (студент)", "Маслова Анастасия Николаевна, факультет АВТФ, гр. АБ-521"],
        ["Руководитель работы", "Архипова Анастасия Борисовна, доцент кафедры «Защита информации», к.т.н."],
        ["Срок сдачи и защиты", "15.12.2026 г."],
        ["Язык и стандарт разработки", "C++17 (ISO/IEC 14882:2017)"],
        ["Компилятор и сборка", "GCC (g++) C++17 (ОС Linux), GNU Make, build_gui.sh, CMake"],
        ["Тип интерфейса", "Графический интерфейс для ОС Linux (Qt5 / Qt6 Widgets) + резервный консольный режим CLI"],
        ["Сторонние библиотеки", "stb_image.h, stb_image_write.h (лицензия MIT / Public Domain) — чтение/запись PNG и BMP без потерь"],
        ["Предметная область", "Ведение реестра стеганографических контейнеров и оценка качества и обнаруживаемости LSB-встраивания"],
        ["Ключ поиска", "Уникальный целочисленный идентификатор записи id (uint32_t, точное совпадение, id > 0)"],
        ["Условие отбора во второй файл", "Надёжные стегоконтейнеры: PSNR ≥ 40,0 дБ, SSIM ≥ 0,98 и уровень риска обнаружения «Низкий» (χ² p-value < 0,50 и RS-оценка < 0,15)"],
        ["Прикладная операция (п. 4.2.8)", "LSB-встраивание (LSB-R последовательный, LSB-R PRNG по ключу, LSB-M ±1) и извлечение сообщений в PNG/BMP с контролем CRC-32, расчётом MSE, RMSE, PSNR, SSIM, χ²-атаки (PoV) и RS-анализа Фридрих"],
        ["Алгоритм хеширования пароля", "Итерированный SHA-256 (10 000 раундов) с криптографической солью 128 бит (16 байт), постоянное время сравнения"],
    ]
    b.append(make_table(card_rows, [3100, 6255], header_rows=1, font_size=21))

    # Раздел 1
    b.append(h1("1 Общие сведения"))
    b.append(h2("1.1 Полное наименование и условное обозначение системы"))
    b.append(body("Полное наименование: Автоматизированная система стеганографической защиты данных в изображениях методом LSB с оценкой качества и обнаруживаемости. Условное обозначение: АС «StegoShield LSB»."))

    b.append(h2("1.2 Основание для разработки"))
    b.append(body("Основанием для разработки служат индивидуальное задание на курсовую работу кафедры «Защита информации» НГТУ и методические указания по дисциплине «Программирование» (рассмотрены кафедрой «Защита информации», протокол № 1 от 30.08.2020). Техническое задание оформлено в соответствии с ГОСТ 34.602-2020."))

    b.append(h2("1.3 Организация и разработчик"))
    b.append(body("Разработку выполняет студентка гр. АБ-521 АВТФ НГТУ Маслова Анастасия Николаевна. Согласование проектных материалов и приёмку работы осуществляет руководитель — доцент кафедры «Защита информации», к.т.н. Архипова Анастасия Борисовна."))

    b.append(h2("1.4 Плановые сроки выполнения работ"))
    b.append(body("Сроки выполнения этапов разработки приведены в таблице 1. Окончательная сдача и защита работы назначены на 15.12.2026 г."))

    b.append(p_text("Таблица 1 — Состав и содержание работ по созданию системы", sz=24, bold=False,
                    align="left", first_line=0, line=280, before=80, after=40, keep_next=True))
    t1_rows = [
        ["Этап", "Содержание работ", "Результат этапа", "Срок"],
        ["1 Анализ задания", "Изучение ТЗ, методических указаний, методов LSB-стеганографии, метрик качества и стегоанализа", "Постановка задачи и перечень требований", "15.10.2026"],
        ["2 Проектирование", "Описание структуры StegoRecord, форматов бинарных файлов, модулей, алгоритмов и макетов Приложения А", "Карточка варианта, архитектура, макеты", "01.11.2026"],
        ["3 Разработка", "Реализация модулей common, security, model, storage, service, stego и консольного интерфейса Linux на C++17 (stb_image)", "Исходные файлы и сценарии сборки", "20.11.2026"],
        ["4 Испытания и отладка", "Проведение проверок К01–К12, автотесты, контрольный пример с ручным расчётом, устранение дефектов", "Протокол испытаний и контрольные данные", "01.12.2026"],
        ["5 Оформление", "Подготовка ТЗ, пояснительной записки, руководств пользователя и системного программиста", "Комплект документации по разделу 9", "10.12.2026"],
        ["6 Сдача и защита", "Представление комплекта и демонстрация работы программы на контрольном примере", "Результат защиты", "15.12.2026"],
    ]
    b.append(make_table(t1_rows, [1750, 3905, 2400, 1300], header_rows=1, center_cols={3}, font_size=20))

    # Раздел 2
    b.append(h1("2 Цели и назначение создания автоматизированной системы"))
    b.append(h2("2.1 Цели создания АС"))
    b.append(body("Целью создания АС «StegoShield LSB» является разработка локального консольного программного обеспечения для ОС Linux для ведения и обработки записей реестра стеганографических контейнеров в бинарных файлах, а также выполнения прикладной задачи скрытой передачи данных в изображениях PNG и BMP методом LSB с объективной оценкой визуального качества и статистической обнаруживаемости. При приёмке проверяются функции подраздела 4.2, сохранность данных после перезапуска и обработка ошибок по подразделу 7.2."))

    b.append(h2("2.2 Назначение АС"))
    b.append(body("Система предназначена для защищённого ввода, хранения, потокового поиска, сортировки, фильтрации и анализа записей стеганографических экспериментов, а также непосредственного встраивания и извлечения секретных сообщений в растровых изображениях без потерь. Доступ к данным открывается после проверки учётных данных."))

    # Раздел 3
    b.append(h1("3 Характеристика объектов автоматизации"))
    b.append(body("Программу используют при выполнении и проверке курсовой работы на кафедре «Защита информации» НГТУ. Студент формирует и анализирует стегоконтейнеры и ведёт реестр записей, преподаватель проверяет корректность работы на контрольном примере и автоматических тестах К01–К12. Рабочим местом служит персональный компьютер под управлением ОС Linux (Ubuntu / Debian / Astra Linux / Alt Linux) без специальных требований к условиям эксплуатации."))

    # Раздел 4
    b.append(h1("4 Требования к автоматизированной системе"))
    b.append(h2("4.1 Требования к структуре АС в целом"))
    b.append(body("Программа имеет модульную многофайловую структуру и разделена на подпрограммы с явно определёнными интерфейсами:"))
    b.append(bullet("модуль графического интерфейса Linux на Qt Widgets (src/main_gui.cpp, src/gui.h/.cpp) и резервный консольный интерфейс (src/main.cpp, src/menu.h/.cpp);"))
    b.append(bullet("модуль описания, валидации записей и проверки путей (src/record.h/.cpp);"))
    b.append(bullet("модуль проверки учётных данных и SHA-256 (src/auth.h/.cpp);"))
    b.append(bullet("модуль потокового хранения и обработки бинарных файлов (src/storage.h/.cpp — добавление, изменение, удаление, поиск без массива, 2-й файл, сортировка и фильтрация);"))
    b.append(bullet("модуль LSB-стеганографии и работы с PNG/BMP (src/stego.h/.cpp — иерархия LsbCoder и stb_image);"))
    b.append(bullet("модуль оценки качества и стегоанализа (src/analysis.h/.cpp — MSE, RMSE, PSNR, SSIM, χ² и RS-анализ)."))
    b.append(body("Программа работает локально в интерактивном режиме для одного пользователя. Клиент-серверная архитектура, отдельная СУБД и сетевой обмен не предусмотрены."))

    b.append(h2("4.2 Требования к функциям (задачам), выполняемым АС"))
    funcs = [
        ("4.2.1 Запуск и взаимодействие с пользователем. ", "При запуске программа выводит своё название и запрос аутентификации (или первичной настройки). После успешного входа отображается нумерованное главное меню (команды 0–11). При вводе неизвестной команды выводится сообщение об ошибке и повторяется запрос."),
        ("4.2.2 Ввод данных и создание исходного файла. ", "Пользователь создаёт исходный бинарный файл data/records.bin (команда 1) и вводит записи вручную (команда 3) либо сохраняет результаты стегоанализа. Каждое поле проходит проверку; при ошибке указывается конкретное неверное поле и предлагается повторить ввод или отменить операцию («q»)."),
        ("4.2.3 Чтение и отображение исходного файла. ", "Программа потоково читает записи из data/records.bin (команда 2) и отображает их в табличном виде в терминале. Для пустого файла выводится отдельное сообщение. При отсутствии файла, отказе в доступе или нарушении формата операция прерывается с информативным сообщением."),
        ("4.2.4 Добавление, удаление и изменение записей. ", "Операции (команды 3–5) выполняются строго без вспомогательного массива записей (добавление — дописыванием в конец файла; изменение и удаление — потоковой перезаписью по одной записи во временный файл *.tmp с атомарной заменой). Перед изменением или удалением требуется выбор записи по ID и подтверждение (д/н)."),
        ("4.2.5 Поиск и обработка данных по ключу. ", "Поиск по целочисленному ключу id (команда 6, точное совпадение) выполняется потоковым чтением файла по одной записи без загрузки в массив. Программа выводит найденную запись либо сообщает об отсутствии совпадений."),
        ("4.2.6 Формирование и просмотр второго файла. ", "Программа отбирает надёжные стегоконтейнеры (команда 9: PSNR ≥ 40,0 дБ, SSIM ≥ 0,98, риск обнаружения «Низкий») и сохраняет их во второй бинарный файл data/selected.bin. Исходный файл сохраняется без изменений. Обеспечен отдельный просмотр второго файла (команда 10)."),
        ("4.2.7 Сортировка и фильтрация. ", "Пользователь выбирает поле сортировки (команда 7) и направление (по возрастанию/убыванию), а для фильтрации (команда 8) — метод, минимальный PSNR и максимальный уровень риска. Исходный файл на диске не изменяется."),
        ("4.2.8 Основная прикладная обработка данных. ", "Подменю команды 11: генерация тестового контейнера (256×256 PNG), встраивание и извлечение сообщений в PNG и BMP без потерь методами LSB-R (последовательный, 1–4 бита), LSB-R (PRNG по SHA-256 ключа) и LSB-M (±1, 1 бит) с контролем CRC-32; расчёт метрик качества (MSE, RMSE, PSNR, SSIM) и обнаруживаемости (χ²-атака Вестфельда–Пфитцмана и RS-анализ Фридрих); сохранение карт диагностики (карта разности ×64 и LSB-плоскость в PNG)."),
        ("4.2.9 Проверка учётных данных. ", "Пароль вводится скрыто (POSIX termios) и проверяется итерированным SHA-256 (10 000 раундов) со случайной 16-байтной солью. Хранение пароля в открытом виде запрещено. При неверных данных операции с записями недоступны, а сообщение об ошибке не раскрывает хеш и служебные поля. Первичная настройка выполняется через интерфейс при отсутствии data/auth.dat."),
        ("4.2.10 Завершение работы. ", "Завершение выполняется командой «0» главного меню с корректным завершением всех файловых операций."),
    ]
    for prefix, txt in funcs:
        b.append(para(run(prefix, bold=True) + run(txt), align="both", first_line=709, line=360))

    b.append(h2("4.3 Требования к видам обеспечения АС"))
    b.append(body("Математическое обеспечение включает алгоритмы LSB-R, LSB-R PRNG (Фишер–Йетс + mt19937_64), LSB-M (±1), CRC-32, MSE, RMSE, PSNR, SSIM (8×8), χ²-тест с аналитической верхней неполной гамма-функцией Q, RS-анализ Фридрих и SHA-256 (FIPS 180-4)."))
    b.append(body("Информационное обеспечение: фиксированная бинарная структура StegoRecord (403 байта, поля на базе std::array), 16-байтный заголовок файлов реестра «STGR», файл учётных данных data/auth.dat (124 байта, сигнатура «STGA»). При ошибке открытия/чтения исходный файл не перезаписывается пустым."))
    b.append(body("Лингвистическое обеспечение: весь интерфейс, меню, подсказки и сообщения оформлены на русском языке в кодировке UTF-8 в единой терминологии."))
    b.append(body("Программное обеспечение: чистый стандартный C++17 (без <cstring>), GCC (g++) для ОС Linux, POSIX termios, header-only библиотеки stb_image.h и stb_image_write.h (включены в third_party/stb/ вместе с LICENSE). Используются контейнеры STL (std::vector, std::array, std::string) при соблюдении ограничений п. 4.2.4 и 4.2.5; обработка ошибок выполнена через иерархию исключений C++."))
    b.append(body("Техническое, организационное и методическое обеспечение: ПК под управлением ОС Linux с правами чтения/записи в рабочем каталоге; нормативная база включает ГОСТ 34.602-2020, ГОСТ 7.32-2017 и FIPS PUB 180-4. Метрологическая экспертиза не требуется."))

    b.append(h2("4.4 Общие технические требования к АС"))
    b.append(body("Система обеспечивает устойчивую обработку неверного ввода, отсутствующих и повреждённых файлов без аварийного завершения (п. 4.4.3). Для защиты информации от несанкционированного доступа (п. 4.4.8) реализованы аутентификация SHA-256 и валидация путей (PathValidator блокирует сегменты «..» и выход за пределы каталога данных). Для сохранности информации при авариях (п. 4.4.9) модификация файлов выполняется через временный файл *.tmp с принудительным сбросом буфера flush() и последующей заменой."))

    # Разделы 5–6
    b.append(h1("5 Состав и содержание работ и порядок разработки АС"))
    b.append(body("Работы выполняются индивидуально студенткой Масловой А. Н. под руководством доцента Архиповой А. Б. в соответствии с календарным планом (раздел 1.4, таблица 1). До начала реализации согласованы структура записи, ключ поиска, форматы бинарных файлов, стек C++17 (Linux) и макеты интерфейса Приложения А. Изменения требований оформляются дополнением к ТЗ."))

    # Раздел 7
    b.append(h1("6 Порядок контроля и приёмки автоматизированной системы"))
    b.append(body("Испытания включают модульную и интеграционную проверку программой ./build/stegoshield_tests и демонстрацию работы ./build/stegoshield в терминале Linux на контрольном примере с ручным расчётом. Обязательный состав контрольных проверок:"))
    checks = [
        "К01. Первый запуск: отображение названия программы и первичная настройка учётных данных (SHA-256 с солью).",
        "К02. Вход: открытие главного меню при верных данных; отказ в доступе без раскрытия хеша при неверных.",
        "К03. Создание файла: сохранение корректных записей в data/records.bin и их последующее чтение.",
        "К04. Просмотр: отображение записей исходного файла и отдельное сообщение для пустого файла.",
        "К05. Добавление, изменение, удаление и отмена: операции без вспомогательного массива, сохранение нетронутых записей, отсутствие изменений при отмене.",
        "К06. Поиск: потоковый поиск по ключу id (вывод найденной записи или сообщение об отсутствии совпадений).",
        "К07. Формирование второго файла: отбор надёжных контейнеров в data/selected.bin без изменения исходного файла.",
        "К08. Просмотр второго файла: повторное открытие и отображение записей data/selected.bin.",
        "К09. Сортировка и фильтрация: соответствие порядка и состава записей выбранным параметрам.",
        "К10. Ошибки ввода и файловых операций: корректная обработка неверных значений, path traversal, отсутствующих и повреждённых файлов без сбоя.",
        "К11. Выход и повторный запуск: сохранность записей и повторный вход с ранее настроенными учётными данными.",
        "К12. Прикладная операция по варианту: точное встраивание/извлечение PNG и BMP (LSB-R и LSB-M), совпадение MSE/PSNR с ручным расчётом, статистическая оценка χ² и RS-анализом.",
    ]
    for c in checks:
        b.append(bullet(c))

    # Разделы 8–9
    b.append(h1("7 Требования к вводу в действие и документированию"))
    b.append(body("Для ввода в действие требуется ПК под управлением ОС Linux с компилятором g++ (C++17) и правами чтения/записи в каталоге проекта; собранный исполняемый файл build/stegoshield не требует установки сторонних GUI-библиотек. В комплект сдачи входят: настоящее ТЗ с титульным листом, листом задания и макетами Приложения А; пояснительная записка с теоретическим обоснованием, руководствами, протоколом испытаний К01–К12, контрольным примером и листингом; исходный код C++17; сценарии сборки (Makefile, build.sh, CMakeLists.txt); библиотеки third_party/stb/ и автотесты."))

    # Приложение А
    b.append(h1("Приложение А. Макеты пользовательского интерфейса", page_break=True))

    app_tables = [
        ("Таблица А.1 — Вход в программу (п. 4.2.1, 4.2.9; проверки К01, К02)", [
            ["Элемент", "Содержание в АС «StegoShield LSB» (Linux, Qt Widgets GUI + CLI)"],
            ["Название программы", "АС «StegoShield LSB» — Стеганографическая защита данных в изображениях (Linux, Qt)"],
            ["Первичная настройка (при отсутствии data/auth.dat)", "Диалог AuthDialog («Первичная настройка»): поля «Логин» (3–63 симв.), «Пароль» (QLineEdit::Password, 4–128 симв.), «Подтверждение», кнопка «Сохранить и войти» (CLI: POSIX termios)"],
            ["Запрос учётных данных", "Диалог AuthDialog («Вход в систему»): поля «Логин» и «Пароль», кнопки «Войти» и «Выход»"],
            ["Сообщение при неверных данных", "Неверные учётные данные. Доступ к записям закрыт. Повторите ввод или нажмите «Выход». (Хеш и соль не раскрываются)"],
            ["Действие после успешного входа", "Открытие главного окна MainWindow с верхним меню и 2 вкладками (в CLI — главное меню 0–11)"],
            ["Действие при повторном вводе или выходе", "Очистка поля пароля и возврат фокуса; кнопка «Выход» (или «q» в CLI) завершает программу"],
        ]),
        ("Таблица А.2 — Меню и просмотр исходного файла (п. 4.2.1–4.2.3, 4.2.10; проверки К03, К04, К10, К11)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Пункты меню и их обозначения", "Верхнее меню MainWindow: Файл (Создать файл, Просмотр исходного, Сформировать 2-й файл, Просмотр 2-го, Выход); Записи (Добавить, Изменить, Удалить, Поиск по ID, Сортировка, Фильтрация); Стегоанализ (Создать тест, Встроить и оценить, Извлечь, Сохранить в реестр); Справка (О программе). В CLI — команды 0–11"],
            ["Команда создания файла", "Меню «Файл → Создать исходный файл...» или кнопка «Создать файл» (CLI: команда «1»)"],
            ["Команда просмотра записей", "Меню «Файл → Просмотр исходного файла» или кнопка «Исходный» (CLI: команда «2»)"],
            ["Заголовки полей при просмотре", "ID | Контейнер | Метод | Бит | Байт | Зап.% | MSE | PSNR (дБ) | SSIM | Chi2 p | RS-оц. | Риск / Дата"],
            ["Строка вывода записи", "1 | Exp_LSBM_Low | LSB-M (±1) | 1 | 1200 | 4.90 | 0.01490 | 56.40 | 0.9994 | 0.1400 | 0.0400 | Низкий | 2026-11-28 02:00:00"],
            ["Сообщение при неверном вводе / команде", "Диалог QMessageBox::warning с указанием ошибочного поля (CLI: «Ошибка: неизвестная команда...»)"],
            ["Команда выхода", "Меню «Файл → Выход» / закрытие окна (CLI: команда «0»)"],
        ]),
        ("Таблица А.3 — Добавление, изменение и удаление записи (п. 4.2.2, 4.2.4; проверки К03, К05, К10)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Поля и подсказки при добавлении", "Диалог RecordDialog: ID (>0), Имя контейнера, Исходное (.png/.bmp), Стегоконтейнер, Метод (1..3), Бит (1..4), Сообщение, Ёмкость, MSE, PSNR, SSIM, Chi2 p-value, RS-оценка, Риск"],
            ["Выбор записи при изменении или удалении", "Выделение строки в таблице QTableWidget либо диалог ввода ID (QInputDialog::getInt)"],
            ["Запрос подтверждения", "Диалог QMessageBox::question («Да / Нет»): «Подтвердить изменение выбранной записи?» / «Удалить запись ID=N?»"],
            ["Сообщение при неверном значении поля", "Ошибка поля «<Имя поля>»: <причина и допустимый диапазон>."],
            ["Сообщения после выполнения операций", "Строка статуса statusBar() и обновление таблицы: «Запись ID=N добавлена / изменена / удалена.»"],
            ["Сообщение при отмене", "«Изменение / удаление отменено. Файл не изменён.»"],
        ]),
        ("Таблица А.4 — Поиск, сортировка и фильтрация (п. 4.2.5, 4.2.7; проверки К06, К09)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Запрос ключа поиска", "Диалог «Поиск по ключу»: «Введите ключ поиска (ID > 0):» (CLI: команда «6»)"],
            ["Формат вывода найденных записей", "Отображение найденной записи в таблице QTableWidget (CLI: табличный вывод)"],
            ["Сообщение при отсутствии совпадений", "Запись с ключом ID=N не найдена."],
            ["Запрос поля и направления сортировки", "Диалоги выбора поля (ID, Контейнер, Метод, Размер, PSNR, SSIM, Chi2, RS, Риск) и направления (По возрастанию / По убыванию)"],
            ["Запрос условия фильтрации", "Диалог с флажками: «Фильтровать по методу LSB», «Минимальный PSNR (дБ)», «Максимальный уровень риска»"],
            ["Формат вывода результатов", "Обновление таблицы QTableWidget без изменения исходного файла на диске"],
        ]),
        ("Таблица А.5 — Формирование и просмотр второго файла (п. 4.2.6; проверки К07, К08)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Команда формирования второго файла", "Меню «Файл → Сформировать второй файл» или кнопка «Сформировать 2-й файл» (CLI: команда «9»)"],
            ["Условие отбора по варианту", "PSNR ≥ 40,0 дБ, SSIM ≥ 0,98 и Риск обнаружения = «Низкий»"],
            ["Сообщение о результате формирования", "Второй бинарный файл (data/selected.bin) успешно сформирован. Отобрано записей: K. Исходный файл не изменён."],
            ["Команда просмотра второго файла", "Меню «Файл → Просмотр второго файла» или кнопка «Просмотр 2-го» (CLI: команда «10»)"],
            ["Формат вывода записей", "Табличный формат QTableWidget с заголовком «Второй файл — надёжные стегоконтейнеры (data/selected.bin)»"],
        ]),
        ("Таблица А.6 — Прикладная обработка по варианту (п. 4.2.8; проверка К12)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Команда запуска операции", "Вкладка «LSB-стеганография, оценка качества и стегоанализ» → кнопки «Встроить и оценить» / «Извлечь сообщение» (CLI: команда «11»)"],
            ["Запрашиваемые данные", "Путь к исходному PNG/BMP (QFileDialog), путь стегоконтейнера, метод (1..3), бит/канал (1..4), ключ PRNG, текст сообщения"],
            ["Формат результата", "Текстовый отчёт (размер, ёмкость, заполнение %, MSE, RMSE, PSNR, SSIM, макс. откл., χ², df, p-value, RS-оценка, риск, отбор во 2-й файл) + 3 визуальных превью (QPixmap: Оригинал, Стегоконтейнер, Карта разности ×64 / LSB-плоскость)"],
            ["Возврат в меню и сохранение", "Кнопка «Сохранить в реестр» добавляет результат в data/records.bin; переключение на вкладку «Реестр» доступно в любой момент"],
        ]),
        ("Таблица А.7 — Пустой набор и ошибки файловых операций (п. 4.2.3, 4.4.9; проверки К04, К10)", [
            ["Элемент", "Содержание в АС «StegoShield LSB»"],
            ["Сообщение для пустого файла", "Выбранный бинарный файл не содержит записей (файл пуст)."],
            ["Сообщение при отсутствии файла", "Файл не найден или нет доступа: <путь>"],
            ["Сообщение при ошибке чтения / формата", "Файл не соответствует формату StegoShield... / Файл повреждён..."],
            ["Сообщение при ошибке записи", "Не удалось создать файл... / Ошибка записи... (исходный файл не повреждается)"],
            ["Действие после сообщения", "Завершается только текущая операция, программа продолжает работу без аварийного завершения"],
        ]),
    ]

    for caption, rows in app_tables:
        b.append(p_text(caption, sz=24, bold=True, align="left", first_line=0,
                        line=280, before=120, after=40, keep_next=True))
        b.append(make_table(rows, [3150, 6205], header_rows=1, font_size=20))

    return b


def generate_tz_docx(out_path: str) -> None:
    blocks = []
    blocks.extend(build_title_page())
    blocks.extend(build_assignment_sheet())
    blocks.extend(build_tz_body())

    # Поля по ГОСТ: левое 30 мм (1701), правое 15 мм (850), верхнее 20 мм (1134), нижнее 20 мм (1134)
    # titlePg отключает нумерацию на титульной странице (используется пустой footer_first.xml)
    sect_pr = (
        '<w:sectPr>'
        '<w:footerReference w:type="default" r:id="rId2"/>'
        '<w:footerReference w:type="first" r:id="rId3"/>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/>'
        '<w:titlePg/>'
        '</w:sectPr>'
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}">'
        f'<w:body>{"".join(blocks)}{sect_pr}</w:body></w:document>'
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", DOC_RELS_XML)
        zf.writestr("word/styles.xml", STYLES_XML)
        zf.writestr("word/footer1.xml", FOOTER_XML)
        zf.writestr("word/footer_first.xml", FOOTER_FIRST_XML)
        zf.writestr("word/document.xml", doc_xml)
    print(f"[OK] Сформирован единый документ ТЗ (Титульный лист + Лист задания + ТЗ): {out_path}")


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate_tz_docx(os.path.join(root, "docs", "TZ_Individual.docx"))
