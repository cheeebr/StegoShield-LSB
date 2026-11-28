#include "gui.h"
#include "analysis.h"
#include "record.h"

#include <iomanip>
#include <sstream>
#include <stdexcept>

using namespace std;

namespace {

QString ToQStr(const string& s) {
    return QString::fromUtf8(s.c_str());
}

string FromQStr(const QString& qs) {
    return qs.toUtf8().toStdString();
}

QString FmtNum(double val, int prec) {
    ostringstream oss;
    oss << fixed << setprecision(prec) << val;
    return ToQStr(oss.str());
}

uint32_t ParseUInt(const QString& text, const string& field) {
    string s = Trim(FromQStr(text));
    if (s.empty()) throw runtime_error("Поле «" + field + "» не может быть пустым.");
    size_t pos = 0;
    unsigned long v = 0;
    try {
        v = stoul(s, &pos);
    } catch (...) {
        throw runtime_error("Поле «" + field + "»: ожидается целое неотрицательное число.");
    }
    if (pos != s.size()) {
        throw runtime_error("Поле «" + field + "»: недопустимые символы в числе.");
    }
    return static_cast<uint32_t>(v);
}

double ParseDouble(const QString& text, const string& field) {
    string s = Trim(FromQStr(text));
    for (size_t i = 0; i < s.size(); i++) {
        if (s[i] == ',') s[i] = '.';
    }
    if (s.empty()) throw runtime_error("Поле «" + field + "» не может быть пустым.");
    size_t pos = 0;
    double v = 0.0;
    try {
        v = stod(s, &pos);
    } catch (...) {
        throw runtime_error("Поле «" + field + "»: ожидается вещественное число.");
    }
    if (pos != s.size()) {
        throw runtime_error("Поле «" + field + "»: недопустимые символы в числе.");
    }
    return v;
}

} // namespace

// ============================================================================
// Окно входа и первичной настройки (AuthDialog)
// ============================================================================

AuthDialog::AuthDialog(AuthManager& authManager, QWidget* parent)
    : QDialog(parent), auth(authManager), setupMode(!authManager.HasCredentials()), confirmEdit(nullptr) {
    setWindowTitle(setupMode ? "StegoShield LSB — Первичная настройка" : "StegoShield LSB — Вход в систему");
    setMinimumWidth(420);

    QVBoxLayout* mainLay = new QVBoxLayout(this);

    QLabel* title = new QLabel("<b>АС «StegoShield LSB»</b><br>Стеганографическая защита данных в изображениях (Linux)", this);
    title->setAlignment(Qt::AlignCenter);
    mainLay->addWidget(title);

    QLabel* hint = new QLabel(
        setupMode
            ? "Первичная настройка учётных данных (логин от 3, пароль от 4 символов):"
            : "Введите логин и пароль для доступа к реестру и стегоанализу:",
        this);
    hint->setWordWrap(true);
    mainLay->addWidget(hint);

    QFormLayout* form = new QFormLayout();
    userEdit = new QLineEdit(this);
    passEdit = new QLineEdit(this);
    passEdit->setEchoMode(QLineEdit::Password);
    form->addRow("Логин:", userEdit);
    form->addRow("Пароль:", passEdit);

    if (setupMode) {
        confirmEdit = new QLineEdit(this);
        confirmEdit->setEchoMode(QLineEdit::Password);
        form->addRow("Подтверждение:", confirmEdit);
    }
    mainLay->addLayout(form);

    QHBoxLayout* btnLay = new QHBoxLayout();
    QPushButton* okBtn = new QPushButton(setupMode ? "Сохранить и войти" : "Войти", this);
    QPushButton* exitBtn = new QPushButton("Выход", this);
    okBtn->setDefault(true);
    btnLay->addStretch();
    btnLay->addWidget(okBtn);
    btnLay->addWidget(exitBtn);
    mainLay->addLayout(btnLay);

    connect(okBtn, &QPushButton::clicked, [this]() { OnSubmit(); });
    connect(exitBtn, &QPushButton::clicked, [this]() { reject(); });
}

void AuthDialog::OnSubmit() {
    try {
        string user = FromQStr(userEdit->text());
        string pass = FromQStr(passEdit->text());

        if (setupMode) {
            string confirm = FromQStr(confirmEdit->text());
            if (pass != confirm) {
                QMessageBox::warning(this, "Ошибка настройки", "Пароль и подтверждение не совпадают.");
                return;
            }
            auth.SetupCredentials(user, pass);
            QMessageBox::information(this, "Первичная настройка",
                                     "Учётные данные сохранены в защищённом виде (SHA-256 с солью).");
            accept();
        } else {
            if (auth.VerifyCredentials(user, pass)) {
                accept();
            } else {
                // По п. 4.2.9 не раскрываем хеш и служебные данные
                QMessageBox::critical(this, "Ошибка входа",
                                      "Неверные учётные данные. Доступ к записям закрыт.\nПовторите ввод или нажмите «Выход».");
                passEdit->clear();
                passEdit->setFocus();
            }
        }
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка", ToQStr(e.what()));
    }
}

// ============================================================================
// Диалог добавления / изменения записи (RecordDialog)
// ============================================================================

RecordDialog::RecordDialog(StegoRecord& rec, bool isEdit, QWidget* parent)
    : QDialog(parent), record(rec), editMode(isEdit) {
    setWindowTitle(editMode ? "Изменение записи реестра" : "Добавление новой записи");
    setMinimumWidth(460);

    QVBoxLayout* mainLay = new QVBoxLayout(this);
    QFormLayout* form = new QFormLayout();

    idEdit = new QLineEdit(QString::number(rec.id), this);
    nameEdit = new QLineEdit(ToQStr(rec.containerName), this);
    srcEdit = new QLineEdit(ToQStr(rec.sourceImage), this);
    stegoEdit = new QLineEdit(ToQStr(rec.stegoImage), this);

    methodBox = new QComboBox(this);
    methodBox->addItem("1 — LSB-R (последовательный)");
    methodBox->addItem("2 — LSB-R (PRNG по ключу)");
    methodBox->addItem("3 — LSB-M (±1 Matching)");
    methodBox->setCurrentIndex((rec.method >= 1 && rec.method <= 3) ? (rec.method - 1) : 0);

    bitsBox = new QSpinBox(this);
    bitsBox->setRange(1, 4);
    bitsBox->setValue(rec.bitsPerChannel >= 1 && rec.bitsPerChannel <= 4 ? rec.bitsPerChannel : 1);

    payloadEdit = new QLineEdit(QString::number(rec.payloadBytes), this);
    capacityEdit = new QLineEdit(QString::number(rec.capacityBytes), this);
    mseEdit = new QLineEdit(FmtNum(rec.mse, 6), this);
    psnrEdit = new QLineEdit(FmtNum(rec.psnr, 2), this);
    ssimEdit = new QLineEdit(FmtNum(rec.ssim, 5), this);
    chi2Edit = new QLineEdit(FmtNum(rec.chiSquarePValue, 4), this);
    rsEdit = new QLineEdit(FmtNum(rec.rsEstimate, 4), this);

    riskBox = new QComboBox(this);
    riskBox->addItem("Низкий");
    riskBox->addItem("Средний");
    riskBox->addItem("Высокий");
    riskBox->setCurrentIndex(rec.riskLevel <= 2 ? rec.riskLevel : 0);

    form->addRow("ID (ключ, > 0):", idEdit);
    form->addRow("Имя контейнера:", nameEdit);
    form->addRow("Исходное изображение:", srcEdit);
    form->addRow("Стегоконтейнер:", stegoEdit);
    form->addRow("Метод LSB:", methodBox);
    form->addRow("Бит на канал (1..4):", bitsBox);
    form->addRow("Сообщение (байт):", payloadEdit);
    form->addRow("Ёмкость (байт):", capacityEdit);
    form->addRow("MSE (>= 0):", mseEdit);
    form->addRow("PSNR (дБ):", psnrEdit);
    form->addRow("SSIM (-1..1):", ssimEdit);
    form->addRow("Chi2 p-value (0..1):", chi2Edit);
    form->addRow("RS-оценка (0..1):", rsEdit);
    form->addRow("Уровень риска:", riskBox);
    mainLay->addLayout(form);

    QHBoxLayout* btnLay = new QHBoxLayout();
    QPushButton* saveBtn = new QPushButton(editMode ? "Сохранить изменения" : "Добавить запись", this);
    QPushButton* cancelBtn = new QPushButton("Отмена", this);
    saveBtn->setDefault(true);
    btnLay->addStretch();
    btnLay->addWidget(saveBtn);
    btnLay->addWidget(cancelBtn);
    mainLay->addLayout(btnLay);

    connect(saveBtn, &QPushButton::clicked, [this]() { OnSave(); });
    connect(cancelBtn, &QPushButton::clicked, [this]() { reject(); });
}

void RecordDialog::OnSave() {
    try {
        StegoRecord cand = record;
        cand.id = ParseUInt(idEdit->text(), "ID");
        CopyText(cand.containerName, sizeof(cand.containerName), Trim(FromQStr(nameEdit->text())));
        CopyText(cand.sourceImage, sizeof(cand.sourceImage), Trim(FromQStr(srcEdit->text())));
        CopyText(cand.stegoImage, sizeof(cand.stegoImage), Trim(FromQStr(stegoEdit->text())));
        cand.method = static_cast<uint8_t>(methodBox->currentIndex() + 1);
        cand.bitsPerChannel = static_cast<uint8_t>(bitsBox->value());
        cand.payloadBytes = ParseUInt(payloadEdit->text(), "Сообщение");
        cand.capacityBytes = ParseUInt(capacityEdit->text(), "Ёмкость");
        cand.fillRatio = cand.capacityBytes > 0
            ? static_cast<double>(cand.payloadBytes) / cand.capacityBytes : 0.0;
        cand.mse = ParseDouble(mseEdit->text(), "MSE");
        cand.psnr = ParseDouble(psnrEdit->text(), "PSNR");
        cand.ssim = ParseDouble(ssimEdit->text(), "SSIM");
        cand.chiSquarePValue = ParseDouble(chi2Edit->text(), "Chi2 p-value");
        cand.rsEstimate = ParseDouble(rsEdit->text(), "RS-оценка");
        cand.riskLevel = static_cast<uint8_t>(riskBox->currentIndex());
        if (Trim(cand.timestamp).empty()) {
            CopyText(cand.timestamp, sizeof(cand.timestamp), CurrentDateTime());
        }

        ValidateRecord(cand);

        if (editMode) {
            auto ans = QMessageBox::question(this, "Подтверждение",
                                             "Подтвердить изменение выбранной записи в бинарном файле?",
                                             QMessageBox::Yes | QMessageBox::No);
            if (ans != QMessageBox::Yes) return;
        }

        record = cand;
        accept();
    } catch (const runtime_error& e) {
        QMessageBox::warning(this, "Ошибка ввода данных", ToQStr(e.what()));
    }
}

// ============================================================================
// Главное окно (MainWindow)
// ============================================================================

MainWindow::MainWindow(const string& dataFolder, RecordStorage& recStorage, QWidget* parent)
    : QMainWindow(parent), dataDir(dataFolder), storage(recStorage),
      viewingSecond(false), showLsbPlane(false), hasLastResult(false), lastResultRec(CreateEmptyRecord()) {
    setWindowTitle("АС «StegoShield LSB» — Стеганографическая защита данных (Linux, Qt)");
    resize(1180, 740);

    BuildMenus();

    tabs = new QTabWidget(this);
    tabs->addTab(BuildRegistryTab(), "Реестр стегоконтейнеров (бинарный файл)");
    tabs->addTab(BuildStegoTab(), "LSB-стеганография, оценка качества и стегоанализ");
    setCentralWidget(tabs);

    statusBar()->showMessage("Готово к работе.");

    if (storage.FileExists(storage.GetSourcePath())) {
        OnViewSourceFile();
    } else {
        statusBar()->showMessage("Исходный файл реестра ещё не создан. Нажмите «Создать файл» или добавьте запись.");
    }
}

void MainWindow::BuildMenus() {
    QMenu* fileMenu = menuBar()->addMenu("Файл");
    connect(fileMenu->addAction("Создать исходный файл..."), &QAction::triggered, [this]() { OnCreateSourceFile(); });
    connect(fileMenu->addAction("Просмотр исходного файла"), &QAction::triggered, [this]() { OnViewSourceFile(); });
    fileMenu->addSeparator();
    connect(fileMenu->addAction("Сформировать второй файл (надёжные контейнеры)"), &QAction::triggered, [this]() { OnBuildSecondFile(); });
    connect(fileMenu->addAction("Просмотр второго файла"), &QAction::triggered, [this]() { OnViewSecondFile(); });
    fileMenu->addSeparator();
    connect(fileMenu->addAction("Выход"), &QAction::triggered, [this]() { close(); });

    QMenu* recMenu = menuBar()->addMenu("Записи");
    connect(recMenu->addAction("Добавить запись..."), &QAction::triggered, [this]() { OnAddRecord(); });
    connect(recMenu->addAction("Изменить запись..."), &QAction::triggered, [this]() { OnEditRecord(); });
    connect(recMenu->addAction("Удалить запись"), &QAction::triggered, [this]() { OnDeleteRecord(); });
    recMenu->addSeparator();
    connect(recMenu->addAction("Поиск по ключу (ID)..."), &QAction::triggered, [this]() { OnSearchById(); });
    connect(recMenu->addAction("Сортировка записей..."), &QAction::triggered, [this]() { OnSortRecords(); });
    connect(recMenu->addAction("Фильтрация записей..."), &QAction::triggered, [this]() { OnFilterRecords(); });

    QMenu* stegoMenu = menuBar()->addMenu("Стегоанализ");
    connect(stegoMenu->addAction("Создать тестовый контейнер (256x256 PNG)"), &QAction::triggered, [this]() { OnGenerateTestCover(); });
    connect(stegoMenu->addAction("Встроить и оценить"), &QAction::triggered, [this]() { OnEmbedAndAnalyze(); });
    connect(stegoMenu->addAction("Извлечь сообщение"), &QAction::triggered, [this]() { OnExtractMessage(); });
    connect(stegoMenu->addAction("Сохранить результат в реестр"), &QAction::triggered, [this]() { OnSaveResultToRegistry(); });

    QMenu* helpMenu = menuBar()->addMenu("Справка");
    connect(helpMenu->addAction("О программе"), &QAction::triggered, [this]() { OnAbout(); });
}

QWidget* MainWindow::BuildRegistryTab() {
    QWidget* page = new QWidget(this);
    QVBoxLayout* lay = new QVBoxLayout(page);

    modeLabel = new QLabel("Текущий режим: Исходный бинарный файл (data/records.bin)", page);
    lay->addWidget(modeLabel);

    QHBoxLayout* bar = new QHBoxLayout();
    auto addBtn = [&](const QString& text, auto handler) {
        QPushButton* b = new QPushButton(text, page);
        connect(b, &QPushButton::clicked, handler);
        bar->addWidget(b);
    };
    addBtn("Создать файл", [this]() { OnCreateSourceFile(); });
    addBtn("Исходный", [this]() { OnViewSourceFile(); });
    addBtn("Добавить", [this]() { OnAddRecord(); });
    addBtn("Изменить", [this]() { OnEditRecord(); });
    addBtn("Удалить", [this]() { OnDeleteRecord(); });
    addBtn("Поиск по ID", [this]() { OnSearchById(); });
    addBtn("Сортировка", [this]() { OnSortRecords(); });
    addBtn("Фильтр", [this]() { OnFilterRecords(); });
    addBtn("Сформировать 2-й файл", [this]() { OnBuildSecondFile(); });
    addBtn("Просмотр 2-го", [this]() { OnViewSecondFile(); });
    lay->addLayout(bar);

    table = new QTableWidget(0, 12, page);
    QStringList headers = {
        "ID", "Контейнер", "Метод", "Бит", "Байт", "Зап.%",
        "MSE", "PSNR (дБ)", "SSIM", "Chi2 p", "RS-оц.", "Риск / Дата"
    };
    table->setHorizontalHeaderLabels(headers);
    table->setSelectionBehavior(QAbstractItemView::SelectRows);
    table->setSelectionMode(QAbstractItemView::SingleSelection);
    table->setEditTriggers(QAbstractItemView::NoEditTriggers);
    table->horizontalHeader()->setStretchLastSection(true);
    table->horizontalHeader()->setSectionResizeMode(QHeaderView::ResizeToContents);
    lay->addWidget(table);

    return page;
}

QWidget* MainWindow::BuildStegoTab() {
    QWidget* page = new QWidget(this);
    QVBoxLayout* root = new QVBoxLayout(page);

    QHBoxLayout* topHalf = new QHBoxLayout();

    // Левая колонка — параметры встраивания
    QVBoxLayout* leftCol = new QVBoxLayout();
    QFormLayout* form = new QFormLayout();

    QHBoxLayout* inRow = new QHBoxLayout();
    coverPathEdit = new QLineEdit(ToQStr(dataDir + "/test_cover.png"), page);
    QPushButton* browseInBtn = new QPushButton("Обзор...", page);
    QPushButton* genBtn = new QPushButton("Создать тест", page);
    inRow->addWidget(coverPathEdit);
    inRow->addWidget(browseInBtn);
    inRow->addWidget(genBtn);
    form->addRow("Исходное PNG/BMP:", inRow);

    QHBoxLayout* outRow = new QHBoxLayout();
    stegoPathEdit = new QLineEdit(ToQStr(dataDir + "/test_stego.png"), page);
    QPushButton* browseOutBtn = new QPushButton("Сохранить как...", page);
    outRow->addWidget(stegoPathEdit);
    outRow->addWidget(browseOutBtn);
    form->addRow("Стегоконтейнер:", outRow);

    QHBoxLayout* optRow = new QHBoxLayout();
    stegoMethodBox = new QComboBox(page);
    stegoMethodBox->addItem("1 — LSB-R (последовательный)");
    stegoMethodBox->addItem("2 — LSB-R (PRNG по ключу)");
    stegoMethodBox->addItem("3 — LSB-M (±1 Matching)");
    stegoBitsBox = new QSpinBox(page);
    stegoBitsBox->setRange(1, 4);
    stegoBitsBox->setValue(1);
    prngKeyEdit = new QLineEdit("nstu-zi-2026", page);
    optRow->addWidget(stegoMethodBox, 2);
    optRow->addWidget(new QLabel("Бит:", page));
    optRow->addWidget(stegoBitsBox);
    optRow->addWidget(new QLabel("Ключ:", page));
    optRow->addWidget(prngKeyEdit, 1);
    form->addRow("Метод и параметры:", optRow);

    leftCol->addLayout(form);
    leftCol->addWidget(new QLabel("Секретное сообщение (для встраивания или извлечённый текст):", page));
    messageEdit = new QTextEdit(page);
    messageEdit->setPlainText("Конфиденциальное сообщение для проверки АС StegoShield LSB (НГТУ, кафедра ЗИ).");
    messageEdit->setMaximumHeight(95);
    leftCol->addWidget(messageEdit);

    QHBoxLayout* actions = new QHBoxLayout();
    QPushButton* embedBtn = new QPushButton("Встроить и оценить", page);
    QPushButton* extractBtn = new QPushButton("Извлечь сообщение", page);
    QPushButton* saveRecBtn = new QPushButton("Сохранить в реестр", page);
    togglePreviewBtn = new QPushButton("3-е превью: Карта разности ×64", page);
    actions->addWidget(embedBtn);
    actions->addWidget(extractBtn);
    actions->addWidget(saveRecBtn);
    actions->addWidget(togglePreviewBtn);
    leftCol->addLayout(actions);

    // Правая колонка — отчёт метрик
    QVBoxLayout* rightCol = new QVBoxLayout();
    rightCol->addWidget(new QLabel("Отчёт оценки качества и обнаруживаемости:", page));
    reportEdit = new QTextEdit(page);
    reportEdit->setReadOnly(true);
    reportEdit->setFont(QFont("Monospace", 9));
    reportEdit->setPlainText("Нажмите «Создать тест» (или выберите PNG/BMP) и затем «Встроить и оценить».");
    rightCol->addWidget(reportEdit);

    topHalf->addLayout(leftCol, 3);
    topHalf->addLayout(rightCol, 2);
    root->addLayout(topHalf, 2);

    // Нижняя область — 3 визуальных превью
    QHBoxLayout* previews = new QHBoxLayout();
    auto makePreviewCard = [&](const QString& title, QLabel*& imgLabel) {
        QVBoxLayout* box = new QVBoxLayout();
        QLabel* cap = new QLabel("<b>" + title + "</b>", page);
        cap->setAlignment(Qt::AlignCenter);
        imgLabel = new QLabel("Нет изображения", page);
        imgLabel->setAlignment(Qt::AlignCenter);
        imgLabel->setMinimumSize(280, 260);
        imgLabel->setFrameStyle(QFrame::Box | QFrame::Plain);
        box->addWidget(cap);
        box->addWidget(imgLabel, 1);
        previews->addLayout(box, 1);
    };
    makePreviewCard("1. Исходное изображение", previewOrigLabel);
    makePreviewCard("2. Стегоконтейнер (после LSB)", previewStegoLabel);
    makePreviewCard("3. Карта разности (×64) / LSB-плоскость", previewDiffLabel);
    root->addLayout(previews, 3);

    connect(browseInBtn, &QPushButton::clicked, [this]() { OnBrowseCover(); });
    connect(browseOutBtn, &QPushButton::clicked, [this]() { OnBrowseStego(); });
    connect(genBtn, &QPushButton::clicked, [this]() { OnGenerateTestCover(); });
    connect(embedBtn, &QPushButton::clicked, [this]() { OnEmbedAndAnalyze(); });
    connect(extractBtn, &QPushButton::clicked, [this]() { OnExtractMessage(); });
    connect(saveRecBtn, &QPushButton::clicked, [this]() { OnSaveResultToRegistry(); });
    connect(togglePreviewBtn, &QPushButton::clicked, [this]() { OnTogglePreview(); });

    return page;
}

void MainWindow::AddRowToTable(const StegoRecord& r) {
    int row = table->rowCount();
    table->insertRow(row);
    table->setItem(row, 0, new QTableWidgetItem(QString::number(r.id)));
    table->setItem(row, 1, new QTableWidgetItem(ToQStr(r.containerName)));
    table->setItem(row, 2, new QTableWidgetItem(ToQStr(MethodToString(r.method))));
    table->setItem(row, 3, new QTableWidgetItem(QString::number(r.bitsPerChannel)));
    table->setItem(row, 4, new QTableWidgetItem(QString::number(r.payloadBytes)));
    table->setItem(row, 5, new QTableWidgetItem(FmtNum(r.fillRatio * 100.0, 2)));
    table->setItem(row, 6, new QTableWidgetItem(FmtNum(r.mse, 5)));
    table->setItem(row, 7, new QTableWidgetItem(FmtNum(r.psnr, 2)));
    table->setItem(row, 8, new QTableWidgetItem(FmtNum(r.ssim, 4)));
    table->setItem(row, 9, new QTableWidgetItem(FmtNum(r.chiSquarePValue, 4)));
    table->setItem(row, 10, new QTableWidgetItem(FmtNum(r.rsEstimate, 4)));
    table->setItem(row, 11, new QTableWidgetItem(ToQStr(RiskToString(r.riskLevel) + " | " + r.timestamp)));
}

void MainWindow::LoadTableFromFile(const string& path, const QString& title) {
    table->setRowCount(0);
    modeLabel->setText(title);

    // Потоковое чтение по одной записи без вспомогательного массива
    int total = storage.CountRecords(path);
    for (int i = 0; i < total; i++) {
        StegoRecord rec = {};
        if (storage.ReadRecordAt(path, i, rec)) {
            AddRowToTable(rec);
        }
    }

    if (total == 0) {
        statusBar()->showMessage("Файл пуст: записей не найдено.");
        QMessageBox::information(this, "Просмотр файла", "Выбранный бинарный файл не содержит записей (файл пуст).");
    } else {
        statusBar()->showMessage("Потоково загружено записей: " + QString::number(total));
    }
}

void MainWindow::ShowVectorInTable(const vector<StegoRecord>& list, const QString& title) {
    table->setRowCount(0);
    modeLabel->setText(title);
    for (size_t i = 0; i < list.size(); i++) {
        AddRowToTable(list[i]);
    }
    statusBar()->showMessage("Отображено записей: " + QString::number(list.size()));
}

bool MainWindow::GetSelectedId(uint32_t& outId) const {
    int row = table->currentRow();
    if (row >= 0 && table->item(row, 0)) {
        outId = table->item(row, 0)->text().toUInt();
        return true;
    }
    return false;
}

QPixmap MainWindow::ImageToPixmap(const Image& img, int maxW, int maxH) {
    if (img.IsEmpty()) return QPixmap();
    QImage qimg(img.pixels.data(), img.width, img.height, img.width * 3, QImage::Format_RGB888);
    return QPixmap::fromImage(qimg.copy()).scaled(maxW, maxH, Qt::KeepAspectRatio, Qt::SmoothTransformation);
}

void MainWindow::UpdatePreviews() {
    int w = 310, h = 250;
    if (!coverImg.IsEmpty()) previewOrigLabel->setPixmap(ImageToPixmap(coverImg, w, h));
    if (!stegoImg.IsEmpty()) previewStegoLabel->setPixmap(ImageToPixmap(stegoImg, w, h));
    const Image& third = showLsbPlane ? lsbImg : diffImg;
    if (!third.IsEmpty()) previewDiffLabel->setPixmap(ImageToPixmap(third, w, h));
}

void MainWindow::OnCreateSourceFile() {
    try {
        if (storage.FileExists(storage.GetSourcePath())) {
            auto ans = QMessageBox::warning(this, "Подтверждение",
                                            "Исходный файл уже существует. Пересоздать его пустым?",
                                            QMessageBox::Yes | QMessageBox::No);
            if (ans != QMessageBox::Yes) return;
        }
        storage.CreateEmptyFile(storage.GetSourcePath());
        viewingSecond = false;
        table->setRowCount(0);
        modeLabel->setText("Текущий режим: Исходный бинарный файл (data/records.bin)");
        statusBar()->showMessage("Исходный бинарный файл успешно создан (0 записей).");
        QMessageBox::information(this, "Создание файла", "Исходный бинарный файл успешно создан.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка", ToQStr(e.what()));
    }
}

void MainWindow::OnViewSourceFile() {
    try {
        viewingSecond = false;
        tabs->setCurrentIndex(0);
        LoadTableFromFile(storage.GetSourcePath(), "Текущий режим: Исходный бинарный файл (data/records.bin)");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка чтения", ToQStr(e.what()));
    }
}

void MainWindow::OnAddRecord() {
    try {
        StegoRecord rec = CreateEmptyRecord();
        rec.id = storage.NextFreeId();
        CopyText(rec.containerName, sizeof(rec.containerName), "Container_" + to_string(rec.id));
        CopyText(rec.sourceImage, sizeof(rec.sourceImage), "cover.png");
        CopyText(rec.stegoImage, sizeof(rec.stegoImage), "stego.png");
        rec.capacityBytes = 24500;
        rec.payloadBytes = 1024;
        rec.fillRatio = 1024.0 / 24500.0;
        rec.mse = 0.02; rec.psnr = 65.12; rec.ssim = 0.9995;
        rec.chiSquarePValue = 0.12; rec.rsEstimate = 0.03;

        RecordDialog dlg(rec, false, this);
        if (dlg.exec() == QDialog::Accepted) {
            storage.AddRecord(rec);
            OnViewSourceFile();
            statusBar()->showMessage("Запись ID=" + QString::number(rec.id) + " добавлена.");
        }
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка добавления", ToQStr(e.what()));
    }
}

void MainWindow::OnEditRecord() {
    try {
        uint32_t id = 0;
        if (!GetSelectedId(id)) {
            bool ok = false;
            int val = QInputDialog::getInt(this, "Выбор записи", "Введите ID записи для изменения:", 1, 1, 1000000, 1, &ok);
            if (!ok) return;
            id = static_cast<uint32_t>(val);
        }
        StegoRecord cur = {};
        if (!storage.FindById(id, cur)) {
            QMessageBox::warning(this, "Изменение записи", "Запись с указанным ID не найдена.");
            return;
        }
        StegoRecord edited = cur;
        RecordDialog dlg(edited, true, this);
        if (dlg.exec() == QDialog::Accepted) {
            storage.UpdateRecord(id, edited);
            OnViewSourceFile();
            statusBar()->showMessage("Запись ID=" + QString::number(edited.id) + " изменена.");
        } else {
            statusBar()->showMessage("Изменение отменено. Файл не изменён.");
        }
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка изменения", ToQStr(e.what()));
    }
}

void MainWindow::OnDeleteRecord() {
    try {
        uint32_t id = 0;
        if (!GetSelectedId(id)) {
            bool ok = false;
            int val = QInputDialog::getInt(this, "Выбор записи", "Введите ID записи для удаления:", 1, 1, 1000000, 1, &ok);
            if (!ok) return;
            id = static_cast<uint32_t>(val);
        }
        StegoRecord cur = {};
        if (!storage.FindById(id, cur)) {
            QMessageBox::warning(this, "Удаление записи", "Запись с указанным ID не найдена.");
            return;
        }
        auto ans = QMessageBox::question(this, "Подтверждение удаления",
                                         "Удалить запись ID=" + QString::number(id) + " («" + ToQStr(cur.containerName) + "»)?",
                                         QMessageBox::Yes | QMessageBox::No);
        if (ans != QMessageBox::Yes) {
            statusBar()->showMessage("Удаление отменено. Файл не изменён.");
            return;
        }
        storage.DeleteRecord(id);
        OnViewSourceFile();
        statusBar()->showMessage("Запись ID=" + QString::number(id) + " удалена.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка удаления", ToQStr(e.what()));
    }
}

void MainWindow::OnSearchById() {
    try {
        bool ok = false;
        int val = QInputDialog::getInt(this, "Поиск по ключу", "Введите ключ поиска (ID > 0):", 1, 1, 1000000, 1, &ok);
        if (!ok) return;
        StegoRecord found = {};
        if (!storage.FindById(static_cast<uint32_t>(val), found)) {
            QMessageBox::information(this, "Поиск", "Запись с ключом ID=" + QString::number(val) + " не найдена.");
            return;
        }
        vector<StegoRecord> one = {found};
        ShowVectorInTable(one, "Результат потокового поиска по ключу ID=" + QString::number(val));
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка поиска", ToQStr(e.what()));
    }
}

void MainWindow::OnSortRecords() {
    try {
        QStringList fields = {"ID", "Контейнер", "Метод", "Размер (байт)", "PSNR", "SSIM", "Chi2 p-val", "RS-оценка", "Риск"};
        bool ok1 = false;
        QString fieldStr = QInputDialog::getItem(this, "Сортировка", "Выберите поле сортировки:", fields, 0, false, &ok1);
        if (!ok1) return;

        QStringList dirs = {"По возрастанию", "По убыванию"};
        bool ok2 = false;
        QString dirStr = QInputDialog::getItem(this, "Сортировка", "Выберите направление:", dirs, 0, false, &ok2);
        if (!ok2) return;

        string path = viewingSecond ? storage.GetSecondPath() : storage.GetSourcePath();
        vector<StegoRecord> sorted = storage.GetSorted(path, fields.indexOf(fieldStr), dirStr == "По возрастанию");
        ShowVectorInTable(sorted, "Отсортировано по полю «" + fieldStr + "» (" + dirStr + ")");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка сортировки", ToQStr(e.what()));
    }
}

void MainWindow::OnFilterRecords() {
    try {
        QDialog dlg(this);
        dlg.setWindowTitle("Фильтрация записей");
        QVBoxLayout* lay = new QVBoxLayout(&dlg);

        QCheckBox* chkMethod = new QCheckBox("Фильтровать по методу LSB:", &dlg);
        QComboBox* cbMethod = new QComboBox(&dlg);
        cbMethod->addItems({"1 — LSB-R (посл.)", "2 — LSB-R (PRNG)", "3 — LSB-M (±1)"});

        QCheckBox* chkPsnr = new QCheckBox("Минимальный PSNR (дБ):", &dlg);
        QDoubleSpinBox* spPsnr = new QDoubleSpinBox(&dlg);
        spPsnr->setRange(0.0, 150.0);
        spPsnr->setValue(40.0);

        QCheckBox* chkRisk = new QCheckBox("Максимальный уровень риска:", &dlg);
        QComboBox* cbRisk = new QComboBox(&dlg);
        cbRisk->addItems({"Низкий", "Средний", "Высокий"});

        lay->addWidget(chkMethod); lay->addWidget(cbMethod);
        lay->addWidget(chkPsnr);   lay->addWidget(spPsnr);
        lay->addWidget(chkRisk);   lay->addWidget(cbRisk);

        QDialogButtonBox* btns = new QDialogButtonBox(QDialogButtonBox::Ok | QDialogButtonBox::Cancel, &dlg);
        connect(btns, &QDialogButtonBox::accepted, &dlg, &QDialog::accept);
        connect(btns, &QDialogButtonBox::rejected, &dlg, &QDialog::reject);
        lay->addWidget(btns);

        if (dlg.exec() != QDialog::Accepted) return;

        string path = viewingSecond ? storage.GetSecondPath() : storage.GetSourcePath();
        vector<StegoRecord> filtered = storage.GetFiltered(
            path,
            chkMethod->isChecked(), static_cast<uint8_t>(cbMethod->currentIndex() + 1),
            chkPsnr->isChecked(), spPsnr->value(),
            chkRisk->isChecked(), static_cast<uint8_t>(cbRisk->currentIndex()));
        ShowVectorInTable(filtered, "Результат фильтрации (найдено: " + QString::number(filtered.size()) + ")");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка фильтрации", ToQStr(e.what()));
    }
}

void MainWindow::OnBuildSecondFile() {
    try {
        int cnt = storage.BuildSecondFile();
        QMessageBox::information(this, "Второй файл сформирован",
                                 "Второй бинарный файл (data/selected.bin) успешно сформирован.\n"
                                 "Условие: PSNR >= 40.0 дБ, SSIM >= 0.98, Риск = Низкий.\n"
                                 "Отобрано записей: " + QString::number(cnt) + ".\nИсходный файл не изменён.");
        statusBar()->showMessage("Второй файл сформирован: " + QString::number(cnt) + " записей.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка", ToQStr(e.what()));
    }
}

void MainWindow::OnViewSecondFile() {
    try {
        viewingSecond = true;
        tabs->setCurrentIndex(0);
        LoadTableFromFile(storage.GetSecondPath(), "Текущий режим: Второй файл — надёжные стегоконтейнеры (data/selected.bin)");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка чтения второго файла", ToQStr(e.what()));
    }
}

void MainWindow::OnBrowseCover() {
    QString path = QFileDialog::getOpenFileName(this, "Выбрать исходное изображение", ToQStr(dataDir), "PNG и BMP (*.png *.bmp)");
    if (!path.isEmpty()) {
        coverPathEdit->setText(path);
        try {
            coverImg = LoadImageRgb(FromQStr(path));
            stegoImg = Image();
            diffImg = Image();
            lsbImg = MakeLsbPlane(coverImg);
            UpdatePreviews();
        } catch (const runtime_error& e) {
            QMessageBox::critical(this, "Ошибка загрузки", ToQStr(e.what()));
        }
    }
}

void MainWindow::OnBrowseStego() {
    QString path = QFileDialog::getSaveFileName(this, "Сохранить стегоконтейнер", ToQStr(dataDir + "/stego_out.png"), "PNG (*.png);;BMP (*.bmp)");
    if (!path.isEmpty()) {
        stegoPathEdit->setText(path);
    }
}

void MainWindow::OnGenerateTestCover() {
    try {
        tabs->setCurrentIndex(1);
        string p = dataDir + "/test_cover.png";
        coverImg = GenerateTestCover(256, 256);
        SaveImageRgb(p, coverImg);
        coverPathEdit->setText(ToQStr(p));
        stegoPathEdit->setText(ToQStr(dataDir + "/test_stego.png"));
        lsbImg = MakeLsbPlane(coverImg);
        UpdatePreviews();
        statusBar()->showMessage("Сгенерирован тестовый контейнер 256x256 PNG.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка", ToQStr(e.what()));
    }
}

void MainWindow::OnEmbedAndAnalyze() {
    try {
        tabs->setCurrentIndex(1);
        string inPath = Trim(FromQStr(coverPathEdit->text()));
        string outPath = Trim(FromQStr(stegoPathEdit->text()));
        uint8_t method = static_cast<uint8_t>(stegoMethodBox->currentIndex() + 1);
        uint8_t bits = static_cast<uint8_t>(stegoBitsBox->value());
        string key = FromQStr(prngKeyEdit->text());
        string msg = FromQStr(messageEdit->toPlainText());

        coverImg = LoadImageRgb(inPath);
        unique_ptr<LsbCoder> coder = CreateLsbCoder(method);
        Image embedded = coder->Embed(coverImg, msg, bits, key);
        SaveImageRgb(outPath, embedded);

        stegoImg = LoadImageRgb(outPath);
        QualityResult q = EvaluateQuality(coverImg, stegoImg);
        AnalysisResult a = RunSteganalysis(stegoImg);

        diffImg = MakeDifferenceMap(coverImg, stegoImg, 64);
        lsbImg = MakeLsbPlane(stegoImg);
        UpdatePreviews();

        uint32_t cap = CalcCapacityBytes(coverImg, bits);
        double fill = cap > 0 ? static_cast<double>(msg.size()) / cap : 0.0;

        StegoRecord rec = CreateEmptyRecord();
        rec.id = storage.NextFreeId();
        CopyText(rec.containerName, sizeof(rec.containerName), "Stego_" + to_string(rec.id));
        CopyText(rec.sourceImage, sizeof(rec.sourceImage), inPath);
        CopyText(rec.stegoImage, sizeof(rec.stegoImage), outPath);
        rec.method = method;
        rec.bitsPerChannel = bits;
        rec.payloadBytes = static_cast<uint32_t>(msg.size());
        rec.capacityBytes = cap;
        rec.fillRatio = fill;
        rec.mse = q.mse;
        rec.psnr = q.psnr;
        rec.ssim = q.ssim;
        rec.chiSquarePValue = a.chiSquarePValue;
        rec.rsEstimate = a.rsEstimate;
        rec.riskLevel = a.riskLevel;
        lastResultRec = rec;
        hasLastResult = true;

        ostringstream oss;
        oss << fixed
            << "=== ПАРАМЕТРЫ ===\n"
            << "Размер:        " << coverImg.width << " x " << coverImg.height << " (RGB)\n"
            << "Метод:         " << MethodToString(method) << " (" << static_cast<int>(bits) << " бит/кан.)\n"
            << "Сообщение:     " << rec.payloadBytes << " / " << cap << " Б (" << setprecision(2) << fill * 100.0 << "%)\n\n"
            << "=== КАЧЕСТВО ===\n"
            << "MSE / RMSE:    " << setprecision(6) << q.mse << " / " << q.rmse << "\n"
            << "PSNR / SSIM:   " << setprecision(2) << q.psnr << " дБ / " << setprecision(5) << q.ssim << "\n"
            << "Макс. откл.:   " << q.maxDiff << "\n\n"
            << "=== СТЕГОАНАЛИЗ ===\n"
            << "Chi2 стат.:    " << setprecision(2) << a.chiSquareStat << " (df=" << a.chiSquareDf << ")\n"
            << "Chi2 p-value:  " << setprecision(4) << a.chiSquarePValue << "\n"
            << "RS-оценка:     " << setprecision(4) << a.rsEstimate << " (" << setprecision(1) << a.rsEstimate * 100.0 << "%)\n"
            << "Риск:          " << RiskToString(a.riskLevel) << "\n"
            << "Вывод:         " << a.verdict << "\n"
            << "Отбор во 2-й:  " << (IsReliableContainer(rec) ? "ДА (надёжный)" : "НЕТ");

        reportEdit->setPlainText(ToQStr(oss.str()));
        statusBar()->showMessage("Встраивание и оценка выполнены успешно.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка стеганографии", ToQStr(e.what()));
    }
}

void MainWindow::OnExtractMessage() {
    try {
        tabs->setCurrentIndex(1);
        string path = Trim(FromQStr(stegoPathEdit->text()));
        uint8_t method = static_cast<uint8_t>(stegoMethodBox->currentIndex() + 1);
        uint8_t bits = static_cast<uint8_t>(stegoBitsBox->value());
        string key = FromQStr(prngKeyEdit->text());

        stegoImg = LoadImageRgb(path);
        unique_ptr<LsbCoder> coder = CreateLsbCoder(method);
        string text = coder->Extract(stegoImg, bits, key);

        messageEdit->setPlainText(ToQStr(text));
        lsbImg = MakeLsbPlane(stegoImg);
        UpdatePreviews();
        QMessageBox::information(this, "Извлечение сообщения",
                                 "Сообщение успешно извлечено (" + QString::number(text.size()) + " байт, CRC-32 корректен).");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка извлечения", ToQStr(e.what()));
    }
}

void MainWindow::OnSaveResultToRegistry() {
    if (!hasLastResult) {
        QMessageBox::warning(this, "Сохранение", "Сначала выполните «Встроить и оценить».");
        return;
    }
    try {
        lastResultRec.id = storage.NextFreeId();
        storage.AddRecord(lastResultRec);
        statusBar()->showMessage("Результат сохранён в реестр с ID=" + QString::number(lastResultRec.id));
        QMessageBox::information(this, "Реестр", "Запись ID=" + QString::number(lastResultRec.id) + " добавлена в бинарный реестр.");
    } catch (const runtime_error& e) {
        QMessageBox::critical(this, "Ошибка сохранения", ToQStr(e.what()));
    }
}

void MainWindow::OnTogglePreview() {
    showLsbPlane = !showLsbPlane;
    togglePreviewBtn->setText(showLsbPlane ? "3-е превью: LSB-плоскость" : "3-е превью: Карта разности ×64");
    UpdatePreviews();
}

void MainWindow::OnAbout() {
    QMessageBox::information(this, "О программе StegoShield LSB",
                             "АС «StegoShield LSB» (ОС Linux, C++17 + Qt Widgets)\n"
                             "Курсовая работа по дисциплине «Программирование» (НГТУ, кафедра ЗИ).\n\n"
                             "• Методы: LSB-R (посл.), LSB-R (PRNG), LSB-M (±1), CRC-32\n"
                             "• Качество: MSE, RMSE, PSNR, SSIM\n"
                             "• Стегоанализ: Хи-квадрат (PoV) и RS-анализ Фридрих\n"
                             "• Бинарное хранилище без вспомогательного массива, SHA-256 с солью.");
}
