import sys, hashlib, psycopg2
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QStackedWidget, QListWidget, QListWidgetItem, QComboBox, QDateEdit, QDialog, QFormLayout,
    QHeaderView, QFileDialog, QCheckBox, QFrame
)
from PyQt6.QtCore import QDate, Qt

# параметры подключения к базе данных
DB_CFG = {"dbname": "cdt_db", "user": "cdt_user", "password": "cdt_pass_2026", "host": "localhost", "port": "5432"}


def db_query(sql, params=(), fetch=None):
    with psycopg2.connect(**DB_CFG) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if fetch == 'one': return cur.fetchone()
            if fetch == 'all': return cur.fetchall()
            conn.commit()


def hash_pwd(p):
    return hashlib.sha256(p.encode()).hexdigest()


def auto_init_database():
    try:
        db_query("""
            CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, username VARCHAR(50) UNIQUE, password_hash VARCHAR(64), role VARCHAR(20));
            CREATE TABLE IF NOT EXISTS teachers (id SERIAL PRIMARY KEY, user_id INT REFERENCES users(id) ON DELETE SET NULL, full_name VARCHAR(150), phone VARCHAR(20));
            CREATE TABLE IF NOT EXISTS children (id SERIAL PRIMARY KEY, full_name VARCHAR(150), birth_date DATE, parent_phone VARCHAR(20));
            CREATE TABLE IF NOT EXISTS clubs (id SERIAL PRIMARY KEY, name VARCHAR(100), teacher_id INT REFERENCES teachers(id) ON DELETE SET NULL);
            CREATE TABLE IF NOT EXISTS groups (id SERIAL PRIMARY KEY, name VARCHAR(100), club_id INT REFERENCES clubs(id) ON DELETE CASCADE);
            CREATE TABLE IF NOT EXISTS group_students (group_id INT REFERENCES groups(id) ON DELETE CASCADE, child_id INT REFERENCES children(id) ON DELETE CASCADE, PRIMARY KEY(group_id, child_id));
            CREATE TABLE IF NOT EXISTS lessons (id SERIAL PRIMARY KEY, group_id INT REFERENCES groups(id) ON DELETE CASCADE, lesson_date DATE DEFAULT CURRENT_DATE, topic VARCHAR(255));
            CREATE TABLE IF NOT EXISTS attendance (id SERIAL PRIMARY KEY, lesson_id INT REFERENCES lessons(id) ON DELETE CASCADE, child_id INT REFERENCES children(id) ON DELETE CASCADE, is_present BOOLEAN DEFAULT FALSE, UNIQUE(lesson_id, child_id));
        """)
        if not db_query("SELECT id FROM users LIMIT 1;", fetch='one'):
            p = hash_pwd('12345')
            db_query("""
                INSERT INTO users (username, password_hash, role) VALUES ('admin',%s,'admin'), ('ivanov',%s,'teacher');
                INSERT INTO teachers (user_id, full_name, phone) VALUES (2, 'Иванов Иван Иванович', '+7 (912) 111-22-33');
                INSERT INTO children (full_name, birth_date, parent_phone) VALUES ('Смирнов Алексей', '2014-05-12', '+7 (920) 123-45-67'), ('Кузнецова Мария', '2015-08-22', '+7 (920) 987-65-43');
                INSERT INTO clubs (name, teacher_id) VALUES ('Робототехника', 1);
                INSERT INTO groups (name, club_id) VALUES ('Робо-1', 1);
                INSERT INTO group_students VALUES (1, 1), (1, 2);
                INSERT INTO lessons (group_id, lesson_date, topic) VALUES (1, CURRENT_DATE, 'Знакомство с роботами');
                INSERT INTO attendance (lesson_id, child_id, is_present) VALUES (1, 1, TRUE), (1, 2, FALSE);
            """, (p, p))
    except Exception as e:
        print("Ошибка БД при автоинициализации:", e)


# оформление окон программы
THEME_STYLE = """
QWidget {
    background-color: #f7f6fc;
    color: #1e1b4b;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}

/* Заголовок: нажатие возвращает на главный экран */
QPushButton#homeTitle {
    background-color: transparent;
    color: #312e81;
    border: none;
    padding: 4px;
    font-size: 20px;
    font-weight: bold;
}
QPushButton#homeTitle:hover {
    background-color: transparent;
    color: #4f46e5;
}

/* Боковое меню */
QListWidget#sideMenu {
    background-color: #1e1b4b;
    border: none;
    border-radius: 12px;
    padding: 10px 5px;
    outline: none;
}
QListWidget#sideMenu::item {
    color: #c7d2fe;
    padding: 12px 16px;
    margin: 3px 5px;
    border-radius: 8px;
    font-weight: 600;
}
QListWidget#sideMenu::item:hover {
    background-color: #312e81;
    color: #ffffff;
}
QListWidget#sideMenu::item:selected {
    background-color: #6366f1;
    color: #ffffff;
}

/* Поля ввода и выпадающие списки */
QLineEdit, QComboBox, QDateEdit {
    background-color: #ffffff;
    border: 1.5px solid #c7d2fe;
    border-radius: 8px;
    padding: 7px 12px;
    selection-background-color: #6366f1;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 2px solid #6366f1;
}

/* Кнопки */
QPushButton {
    background-color: #6366f1;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #4f46e5;
}
QPushButton:pressed {
    background-color: #4338ca;
}
QPushButton#btnDelete {
    background-color: #ef4444;
}
QPushButton#btnDelete:hover {
    background-color: #dc2626;
}
QPushButton#btnSecondary {
    background-color: #4f46e5;
}

/* Таблицы */
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #e0e7ff;
    border-radius: 10px;
    gridline-color: #eef2ff;
}
QHeaderView::section {
    background-color: #4f46e5;
    color: white;
    padding: 8px;
    font-weight: bold;
    border: none;
}
QTableWidget::item:selected {
    background-color: #e0e7ff;
    color: #312e81;
}

/* Checkbox */
QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 5px;
    border: 1.5px solid #a5b4fc;
}
QCheckBox::indicator:checked {
    background-color: #6366f1;
    border: 1.5px solid #4f46e5;
}
"""


# окно для входа в программу
class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авторизация")
        self.setFixedSize(360, 260)
        self.user = None
        self.setStyleSheet(THEME_STYLE)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(30, 25, 30, 25)
        lay.setSpacing(14)

        title = QLabel("Авторизация")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #1e1b4b; margin-bottom: 5px;")
        lay.addWidget(title)

        self.log = QLineEdit()
        self.log.setPlaceholderText("Имя пользователя")
        lay.addWidget(self.log)

        self.pwd = QLineEdit()
        self.pwd.setPlaceholderText("Пароль")
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        lay.addWidget(self.pwd)

        # кнопка для проверки введённых данных
        btn = QPushButton("ввести")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(self.auth)
        lay.addWidget(btn)

    def auth(self):
        login_val = self.log.text().strip()
        pwd_val = self.pwd.text().strip()
        if not login_val or not pwd_val:
            QMessageBox.warning(self, "Внимание", "Заполните все поля!")
            return

        u = db_query("SELECT id, username, role FROM users WHERE username=%s AND password_hash=%s",
                     (login_val, hash_pwd(pwd_val)), fetch='one')
        if u:
            self.user = {"id": u[0], "username": u[1], "role": u[2]}
            if u[2] == 'teacher':
                t = db_query("SELECT id FROM teachers WHERE user_id=%s", (u[0],), fetch='one')
                self.user['teacher_id'] = t[0] if t else None
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Неверное имя пользователя или пароль!")


# основное окно программы
class MainWindow(QMainWindow):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.setWindowTitle("Центр детского творчества — ЦДТ-Учёт")
        self.resize(1100, 700)
        self.setStyleSheet(THEME_STYLE)

        main_w = QWidget()
        self.setCentralWidget(main_w)
        layout = QHBoxLayout(main_w)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # меню слева
        self.menu = QListWidget()
        self.menu.setObjectName("sideMenu")
        self.menu.setFixedWidth(190)
        self.menu.itemClicked.connect(lambda item: self.switch_page(self.menu.row(item)))

        # область для работы
        right = QWidget()
        r_lay = QVBoxLayout(right)
        r_lay.setContentsMargins(10, 0, 10, 10)

        # заголовок окна
        top_header = QVBoxLayout()
        # по нажатию на название можно вернуться к сводке
        self.lbl_title = QPushButton("Центр детского творчества")
        self.lbl_title.setObjectName("homeTitle")
        self.lbl_title.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_title.clicked.connect(self.show_home)
        top_header.addWidget(self.lbl_title)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #e0e7ff; margin-bottom: 10px;")
        top_header.addWidget(sep)

        r_lay.addLayout(top_header)

        self.stack = QStackedWidget()
        r_lay.addWidget(self.stack)

        layout.addWidget(self.menu)
        layout.addWidget(right)

        self.init_pages()
        self.update_summary()

    # выводит сводные данные для текущей роли
    def update_summary(self):
        try:
            if self.user['role'] == 'admin':
                c = db_query("SELECT COUNT(*) FROM children", fetch='one')[0]
                cl = db_query("SELECT COUNT(*) FROM clubs", fetch='one')[0]
                g = db_query("SELECT COUNT(*) FROM groups", fetch='one')[0]
                self.lbl_stats.setText(f"всего детей: {c}\n\nкружков: {cl}\n\nгрупп: {g}")
            else:
                tid = self.user.get('teacher_id')
                g = \
                db_query("SELECT COUNT(*) FROM groups g JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s", (tid,),
                         fetch='one')[0]
                l = db_query(
                    "SELECT COUNT(*) FROM lessons l JOIN groups g ON l.group_id=g.id JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s",
                    (tid,), fetch='one')[0]
                ch = db_query(
                    "SELECT COUNT(DISTINCT gs.child_id) FROM group_students gs JOIN groups g ON gs.group_id=g.id JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s",
                    (tid,), fetch='one')[0]
                self.lbl_stats.setText(f"мои группы: {g}\n\nмои занятия: {l}\n\nдетей в группах: {ch}")
        except Exception:
            self.lbl_stats.setText("Сводка временно недоступна")

    # создание стандартной формы со списком записей
    # создаёт форму со списком и кнопками для работы с записями
    def make_crud_page(self, headers, sql_fn, add_btn_text=None, add_fn=None, edit_fn=None, del_tbl=None,
                       search_ph="поиск"):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setSpacing(12)

        # сверху находятся поиск и кнопка добавления
        top = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText(search_ph)
        top.addWidget(search, stretch=3)

        if add_fn and add_btn_text:
            b_add = QPushButton(add_btn_text)
            b_add.clicked.connect(lambda: (add_fn(), load(), self.update_summary()))
            top.addWidget(b_add, stretch=1)
        l.addLayout(top)

        tbl = QTableWidget()
        tbl.setColumnCount(len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.setColumnHidden(0, True)  # внутренний номер записи не показывается
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tbl.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        l.addWidget(tbl)

        def load(txt=""):
            tbl.setRowCount(0)
            rows = db_query(*sql_fn(txt), fetch='all') or []
            for r, row in enumerate(rows):
                tbl.insertRow(r)
                for c, v in enumerate(row):
                    item = QTableWidgetItem(str(v if v is not None else ""))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter if c != 1 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                    tbl.setItem(r, c, item)

        search.textChanged.connect(load)
        load()

        # кнопки изменения и удаления находятся под таблицей
        if edit_fn or del_tbl:
            bot = QHBoxLayout()
            bot.addStretch()
            if edit_fn:
                b_edit = QPushButton("изменить")
                b_edit.setObjectName("btnSecondary")
                b_edit.clicked.connect(lambda: tbl.currentRow() >= 0 and (
                    edit_fn(tbl.item(tbl.currentRow(), 0).text(),
                            [tbl.item(tbl.currentRow(), i).text() for i in range(len(headers))]),
                    load(), self.update_summary()))
                bot.addWidget(b_edit)

            if del_tbl:
                b_del = QPushButton("удалить")
                b_del.setObjectName("btnDelete")

                def do_del():
                    if tbl.currentRow() < 0:
                        QMessageBox.warning(self, "Внимание", "Выберите запись для удаления!")
                        return
                    if QMessageBox.question(self, "Подтверждение",
                                            "Вы уверены, что хотите удалить выбранную запись?") == QMessageBox.StandardButton.Yes:
                        db_query(f"DELETE FROM {del_tbl} WHERE id=%s", (tbl.item(tbl.currentRow(), 0).text(),))
                        load()
                        self.update_summary()

                b_del.clicked.connect(do_del)
                bot.addWidget(b_del)
            l.addLayout(bot)

        return p

    # открывает главный экран со сводными данными
    def show_home(self):
        # возвращение на главный экран со сводными данными
        self.menu.blockSignals(True)
        self.menu.setCurrentRow(-1)
        self.menu.blockSignals(False)
        self.stack.setCurrentWidget(self.home_page)
        self.update_summary()

    # переключает форму при выборе пункта меню
    def switch_page(self, i):
        if i < 0:
            self.stack.setCurrentWidget(self.home_page)
        else:
            # сначала в списке расположен главный экран, затем формы разделов
            self.stack.setCurrentIndex(i + 1)
        self.update_summary()

    # добавляет в окно главный экран и формы разделов
    def init_pages(self):
        # на главном экране выводятся сводные данные пользователя
        home = QWidget()
        home_layout = QVBoxLayout(home)
        home_layout.setContentsMargins(70, 20, 20, 20)
        home_layout.addStretch(1)

        self.lbl_stats = QLabel()
        self.lbl_stats.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_stats.setStyleSheet("font-size: 19px; font-weight: bold; color: #1e1b4b; line-height: 1.7;")
        home_layout.addWidget(self.lbl_stats, alignment=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        home_layout.addStretch(2)
        self.home_page = home
        self.stack.addWidget(self.home_page)

        if self.user['role'] == 'admin':
            items = [
                ("дети", self.ui_children),
                ("педагоги", self.ui_teachers),
                ("кружки", self.ui_clubs),
                ("группы", self.ui_groups),
                ("занятия", self.ui_lessons),
                ("посещаемость", self.ui_attendance),
                ("отчеты", self.ui_reports),
                ("пользователи", self.ui_users)
            ]
        else:
            items = [
                ("мои группы", self.ui_t_groups),
                ("мои занятия", self.ui_t_lessons),
                ("посещаемость", self.ui_attendance),
                ("отчеты", self.ui_reports)
            ]
        # пункты меню добавляются без переключения страницы
        self.menu.blockSignals(True)
        for title, fn in items:
            self.menu.addItem(title)
            self.stack.addWidget(fn())
        self.menu.setCurrentRow(-1)
        self.menu.blockSignals(False)
        self.stack.setCurrentWidget(self.home_page)

    # форма со списком детей
    def ui_children(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить ребенка");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            fio, bd, ph = QLineEdit(), QDateEdit(calendarPopup=True), QLineEdit()
            bd.setDate(QDate(2015, 1, 1))
            f.addRow("ФИО:", fio);
            f.addRow("Дата рождения:", bd);
            f.addRow("Телефон родителя:", ph)
            b = QPushButton("Сохранить")
            b.clicked.connect(
                lambda: (db_query("INSERT INTO children (full_name, birth_date, parent_phone) VALUES (%s,%s,%s)",
                                  (fio.text(), bd.date().toPyDate(), ph.text())), d.accept()))
            f.addRow(b);
            d.exec()

        def edit(cid, vals):
            d = QDialog(self);
            d.setWindowTitle("Изменить ребенка");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            fio = QLineEdit(vals[1])
            bd = QDateEdit(calendarPopup=True)
            bd.setDate(QDate.fromString(vals[2], "yyyy-MM-dd") if vals[2] else QDate.currentDate())
            ph = QLineEdit(vals[3])
            f.addRow("ФИО:", fio);
            f.addRow("Дата рождения:", bd);
            f.addRow("Телефон родителя:", ph)
            b = QPushButton("Сохранить")
            b.clicked.connect(
                lambda: (db_query("UPDATE children SET full_name=%s, birth_date=%s, parent_phone=%s WHERE id=%s",
                                  (fio.text(), bd.date().toPyDate(), ph.text(), cid)), d.accept()))
            f.addRow(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "ФИО", "Дата рождения", "телефон родителя"],
            lambda t: (
                "SELECT id, full_name, birth_date, parent_phone FROM children WHERE full_name ILIKE %s ORDER BY id",
                (f"%{t}%",)),
            "добавить ребенка", add, edit, "children"
        )

    # форма со списком педагогов
    def ui_teachers(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить педагога");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            fio, ph = QLineEdit(), QLineEdit()
            f.addRow("ФИО:", fio);
            f.addRow("Телефон:", ph)
            b = QPushButton("Сохранить")
            b.clicked.connect(
                lambda: (db_query("INSERT INTO teachers (full_name, phone) VALUES (%s,%s)", (fio.text(), ph.text())),
                         d.accept()))
            f.addRow(b);
            d.exec()

        def edit(tid, vals):
            d = QDialog(self);
            d.setWindowTitle("Изменить педагога");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            fio, ph = QLineEdit(vals[1]), QLineEdit(vals[3])
            f.addRow("ФИО:", fio);
            f.addRow("Телефон:", ph)
            b = QPushButton("Сохранить")
            b.clicked.connect(lambda: (
                db_query("UPDATE teachers SET full_name=%s, phone=%s WHERE id=%s", (fio.text(), ph.text(), tid)),
                d.accept()))
            f.addRow(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "ФИО", "кружок", "телефон"],
            lambda t: (
                "SELECT t.id, t.full_name, COALESCE(string_agg(c.name, ', '), 'Нет'), t.phone FROM teachers t LEFT JOIN clubs c ON c.teacher_id=t.id WHERE t.full_name ILIKE %s GROUP BY t.id, t.full_name, t.phone ORDER BY t.id",
                (f"%{t}%",)),
            "добавить педагога", add, edit, "teachers"
        )

    # форма со списком кружков
    def ui_clubs(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить кружок");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            n, cb = QLineEdit(), QComboBox()
            for tid, tname in db_query("SELECT id, full_name FROM teachers", fetch='all') or []:
                cb.addItem(tname, tid)
            f.addRow("Название:", n);
            f.addRow("Педагог:", cb)
            b = QPushButton("Сохранить")
            b.clicked.connect(
                lambda: (db_query("INSERT INTO clubs (name, teacher_id) VALUES (%s,%s)", (n.text(), cb.currentData())),
                         d.accept()))
            f.addRow(b);
            d.exec()

        def edit(cid, vals):
            d = QDialog(self);
            d.setWindowTitle("Изменить кружок");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            n, cb = QLineEdit(vals[1]), QComboBox()
            for tid, tname in db_query("SELECT id, full_name FROM teachers", fetch='all') or []:
                cb.addItem(tname, tid)
            f.addRow("Название:", n);
            f.addRow("Педагог:", cb)
            b = QPushButton("Сохранить")
            b.clicked.connect(lambda: (
                db_query("UPDATE clubs SET name=%s, teacher_id=%s WHERE id=%s", (n.text(), cb.currentData(), cid)),
                d.accept()))
            f.addRow(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "название", "педагог", "группа"],
            lambda t: (
                "SELECT c.id, c.name, COALESCE(t.full_name, 'Не назначен'), COALESCE(string_agg(g.name, ', '), 'Нет') FROM clubs c LEFT JOIN teachers t ON c.teacher_id=t.id LEFT JOIN groups g ON g.club_id=c.id WHERE c.name ILIKE %s GROUP BY c.id, c.name, t.full_name ORDER BY c.id",
                (f"%{t}%",)),
            "добавить кружок", add, edit, "clubs"
        )

    # форма со списком групп
    def ui_groups(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить группу");
            d.setFixedWidth(380);
            f = QFormLayout(d)
            n, cb = QLineEdit(), QComboBox()
            for cid, cname in db_query("SELECT id, name FROM clubs", fetch='all') or []:
                cb.addItem(cname, cid)
            f.addRow("Название группы:", n);
            f.addRow("Кружок:", cb)
            b = QPushButton("Сохранить")
            b.clicked.connect(
                lambda: (db_query("INSERT INTO groups (name, club_id) VALUES (%s,%s)", (n.text(), cb.currentData())),
                         d.accept()))
            f.addRow(b);
            d.exec()

        def edit(gid, vals):
            d = QDialog(self);
            d.setWindowTitle("Редактировать группу и состав");
            d.setFixedWidth(420);
            f = QVBoxLayout(d)
            top = QFormLayout()
            n = QLineEdit(vals[1])
            top.addRow("Название группы:", n)
            f.addLayout(top)

            f.addWidget(QLabel("Зачисление детей в группу:"))
            kids_list = QListWidget()
            current_kids = [r[0] for r in (
                        db_query("SELECT child_id FROM group_students WHERE group_id=%s", (gid,), fetch='all') or [])]

            for ch_id, ch_name in db_query("SELECT id, full_name FROM children ORDER BY full_name", fetch='all') or []:
                item = QListWidgetItem(ch_name)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if ch_id in current_kids else Qt.CheckState.Unchecked)
                item.setData(Qt.ItemDataRole.UserRole, ch_id)
                kids_list.addItem(item)
            f.addWidget(kids_list)

            b = QPushButton("Сохранить")

            def save_group():
                db_query("UPDATE groups SET name=%s WHERE id=%s", (n.text(), gid))
                db_query("DELETE FROM group_students WHERE group_id=%s", (gid,))
                for i in range(kids_list.count()):
                    it = kids_list.item(i)
                    if it.checkState() == Qt.CheckState.Checked:
                        db_query("INSERT INTO group_students VALUES (%s, %s)", (gid, it.data(Qt.ItemDataRole.UserRole)))
                d.accept()

            b.clicked.connect(save_group)
            f.addWidget(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "название", "список детей", "кружок"],
            lambda t: (
                "SELECT g.id, g.name, COALESCE(string_agg(ch.full_name, '; '), 'Нет детей'), c.name FROM groups g JOIN clubs c ON g.club_id=c.id LEFT JOIN group_students gs ON g.id=gs.group_id LEFT JOIN children ch ON gs.child_id=ch.id WHERE g.name ILIKE %s GROUP BY g.id, g.name, c.name ORDER BY g.id",
                (f"%{t}%",)),
            "добавить группу", add, edit, "groups"
        )

    # форма со списком занятий
    def ui_lessons(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить занятие");
            d.setFixedWidth(380);
            f = QFormLayout(d)
            cb = QComboBox()
            dt = QDateEdit(calendarPopup=True, date=QDate.currentDate())
            tp = QLineEdit()
            for gid, gn in db_query("SELECT id, name FROM groups", fetch='all') or []:
                cb.addItem(gn, gid)
            f.addRow("Группа:", cb);
            f.addRow("Дата:", dt);
            f.addRow("Тема занятия:", tp)
            b = QPushButton("Сохранить")
            b.clicked.connect(lambda: (db_query("INSERT INTO lessons (group_id, lesson_date, topic) VALUES (%s,%s,%s)",
                                                (cb.currentData(), dt.date().toPyDate(), tp.text())), d.accept()))
            f.addRow(b);
            d.exec()

        def edit(lid, vals):
            d = QDialog(self);
            d.setWindowTitle("Изменить занятие");
            d.setFixedWidth(380);
            f = QFormLayout(d)
            dt = QDateEdit(calendarPopup=True)
            dt.setDate(QDate.fromString(vals[1], "yyyy-MM-dd") if vals[1] else QDate.currentDate())
            tp = QLineEdit(vals[4] if len(vals) > 4 else "")
            f.addRow("Дата:", dt);
            f.addRow("Тема занятия:", tp)
            b = QPushButton("Сохранить")
            b.clicked.connect(lambda: (db_query("UPDATE lessons SET lesson_date=%s, topic=%s WHERE id=%s",
                                                (dt.date().toPyDate(), tp.text(), lid)), d.accept()))
            f.addRow(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "дата", "группа", "кружок", "тема"],
            lambda t: (
                "SELECT l.id, l.lesson_date, g.name, c.name, l.topic FROM lessons l JOIN groups g ON l.group_id=g.id JOIN clubs c ON g.club_id=c.id WHERE l.topic ILIKE %s OR g.name ILIKE %s ORDER BY l.lesson_date DESC",
                (f"%{t}%", f"%{t}%")),
            "добавить занятие", add, edit, "lessons"
        )

    # форма учёта посещаемости
    def ui_attendance(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setSpacing(12)

        bar = QHBoxLayout()
        cb_g, cb_l = QComboBox(), QComboBox()
        b_load = QPushButton("запустить")
        bar.addWidget(QLabel("группа:"))
        bar.addWidget(cb_g, stretch=1)
        bar.addWidget(QLabel("занятие:"))
        bar.addWidget(cb_l, stretch=2)
        bar.addWidget(b_load)
        l.addLayout(bar)

        tbl = QTableWidget()
        tbl.setColumnCount(3)
        tbl.setHorizontalHeaderLabels(["ID", "ФИО", "Присутствовал"])
        tbl.setColumnHidden(0, True)
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tbl.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        tbl.setColumnWidth(2, 140)
        l.addWidget(tbl)

        bot = QHBoxLayout()
        b_save = QPushButton("сохранить")
        b_all = QPushButton("отметить всех")
        b_all.setObjectName("btnSecondary")
        bot.addWidget(b_save)
        bot.addWidget(b_all)
        bot.addStretch()
        l.addLayout(bot)

        def up_g():
            cb_g.clear()
            q = "SELECT id, name FROM groups" if self.user[
                                                     'role'] == 'admin' else "SELECT g.id, g.name FROM groups g JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s"
            params = () if self.user['role'] == 'admin' else (self.user.get('teacher_id'),)
            for gid, gn in db_query(q, params, fetch='all') or []:
                cb_g.addItem(gn, gid)

        def up_l():
            cb_l.clear()
            if cb_g.currentData():
                for lid, ld, tp in db_query(
                        "SELECT id, lesson_date, topic FROM lessons WHERE group_id=%s ORDER BY lesson_date DESC",
                        (cb_g.currentData(),), fetch='all') or []:
                    cb_l.addItem(f"{ld} — {tp}", lid)

        cb_g.currentIndexChanged.connect(up_l)
        up_g()

        def load_att():
            lid, gid = cb_l.currentData(), cb_g.currentData()
            if not lid or not gid: return
            db_query(
                "INSERT INTO attendance (lesson_id, child_id) SELECT %s, child_id FROM group_students WHERE group_id=%s ON CONFLICT DO NOTHING",
                (lid, gid))
            tbl.setRowCount(0)
            for r, (cid, fn, pres) in enumerate(db_query(
                    "SELECT c.id, c.full_name, a.is_present FROM attendance a JOIN children c ON a.child_id=c.id WHERE a.lesson_id=%s ORDER BY c.full_name",
                    (lid,), fetch='all') or []):
                tbl.insertRow(r)
                tbl.setItem(r, 0, QTableWidgetItem(str(cid)))
                tbl.setItem(r, 1, QTableWidgetItem(fn))
                chk = QCheckBox()
                chk.setChecked(bool(pres))
                w = QWidget()
                wh = QHBoxLayout(w);
                wh.addWidget(chk);
                wh.setAlignment(Qt.AlignmentFlag.AlignCenter);
                wh.setContentsMargins(0, 0, 0, 0)
                tbl.setCellWidget(r, 2, w)

        b_load.clicked.connect(load_att)
        b_all.clicked.connect(lambda: [
            tbl.cellWidget(r, 2).findChild(QCheckBox).setChecked(True)
            for r in range(tbl.rowCount()) if tbl.cellWidget(r, 2)
        ])

        def save():
            lid = cb_l.currentData()
            if not lid or tbl.rowCount() == 0: return
            for r in range(tbl.rowCount()):
                chk = tbl.cellWidget(r, 2).findChild(QCheckBox)
                db_query("UPDATE attendance SET is_present=%s WHERE lesson_id=%s AND child_id=%s",
                         (chk.isChecked(), lid, int(tbl.item(r, 0).text())))
            QMessageBox.information(self, "Успех", "Отметки посещаемости успешно сохранены!")

        b_save.clicked.connect(save)
        return p

    # форма для формирования отчётов
    def ui_reports(self):
        p = QWidget()
        l = QVBoxLayout(p)
        l.setSpacing(12)

        bar = QHBoxLayout()
        cb = QComboBox()
        cb.addItems(["кол-во детей / Состав группы", "Посещаемость ребёнка"])
        b_gen = QPushButton("сформировать")
        bar.addWidget(QLabel("параметр:"))
        bar.addWidget(cb, stretch=1)
        bar.addWidget(b_gen)
        bar.addStretch()
        l.addLayout(bar)

        tbl = QTableWidget()
        l.addWidget(tbl)

        bot = QHBoxLayout()
        bot.addStretch()
        b_exp = QPushButton("экспорт в exel")
        bot.addWidget(b_exp)
        l.addLayout(bot)

        def gen():
            tbl.clear()
            teacher_id = self.user.get('teacher_id')
            is_admin = self.user['role'] == 'admin'

            if cb.currentIndex() == 0:
                tbl.setColumnCount(3)
                tbl.setHorizontalHeaderLabels(["Группа", "Кружок", "ФИО Ребёнка"])
                if is_admin:
                    rows = db_query(
                        "SELECT g.name, c.name, ch.full_name FROM group_students gs JOIN groups g ON gs.group_id=g.id JOIN clubs c ON g.club_id=c.id JOIN children ch ON gs.child_id=ch.id ORDER BY g.name, ch.full_name",
                        fetch='all')
                else:
                    rows = db_query(
                        "SELECT g.name, c.name, ch.full_name FROM group_students gs JOIN groups g ON gs.group_id=g.id JOIN clubs c ON g.club_id=c.id JOIN children ch ON gs.child_id=ch.id WHERE c.teacher_id=%s ORDER BY g.name, ch.full_name",
                        (teacher_id,), fetch='all')
            else:
                tbl.setColumnCount(4)
                tbl.setHorizontalHeaderLabels(["Ребёнок", "Группа", "Дата", "Статус"])
                if is_admin:
                    rows = db_query(
                        "SELECT ch.full_name, g.name, l.lesson_date, CASE WHEN a.is_present THEN 'Был' ELSE 'Н/Б' END FROM attendance a JOIN children ch ON a.child_id=ch.id JOIN lessons l ON a.lesson_id=l.id JOIN groups g ON l.group_id=g.id JOIN clubs c ON g.club_id=c.id ORDER BY ch.full_name, l.lesson_date DESC",
                        fetch='all')
                else:
                    rows = db_query(
                        "SELECT ch.full_name, g.name, l.lesson_date, CASE WHEN a.is_present THEN 'Был' ELSE 'Н/Б' END FROM attendance a JOIN children ch ON a.child_id=ch.id JOIN lessons l ON a.lesson_id=l.id JOIN groups g ON l.group_id=g.id JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s ORDER BY ch.full_name, l.lesson_date DESC",
                        (teacher_id,), fetch='all')
            tbl.setRowCount(0)
            tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            for r, row in enumerate(rows or []):
                tbl.insertRow(r)
                for c, v in enumerate(row):
                    tbl.setItem(r, c, QTableWidgetItem(str(v or "")))

        def exp():
            if tbl.rowCount() == 0:
                QMessageBox.warning(self, "Внимание", "Сначала сформируйте отчет!")
                return
            path, _ = QFileDialog.getSaveFileName(self, "Экспорт отчета", "Отчет.csv", "CSV/Excel Files (*.csv)")
            if path:
                with open(path, "w", encoding="utf-8-sig") as f:
                    f.write(";".join([tbl.horizontalHeaderItem(i).text() for i in range(tbl.columnCount())]) + "\n")
                    for r in range(tbl.rowCount()):
                        f.write(";".join(
                            [tbl.item(r, c).text() if tbl.item(r, c) else "" for c in range(tbl.columnCount())]) + "\n")
                QMessageBox.information(self, "Успех", "Отчёт успешно экспортирован!")

        b_gen.clicked.connect(gen)
        b_exp.clicked.connect(exp)
        return p

    # форма управления пользователями
    def ui_users(self):
        def add():
            d = QDialog(self);
            d.setWindowTitle("Добавить пользователя");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            u, p, r = QLineEdit(), QLineEdit(), QComboBox()
            p.setEchoMode(QLineEdit.EchoMode.Password)
            r.addItems(["teacher", "admin"])
            f.addRow("Логин:", u);
            f.addRow("Пароль:", p);
            f.addRow("Роль:", r)
            b = QPushButton("Сохранить")
            b.clicked.connect(lambda: (db_query("INSERT INTO users (username, password_hash, role) VALUES (%s,%s,%s)",
                                                (u.text(), hash_pwd(p.text()), r.currentText())), d.accept()))
            f.addRow(b);
            d.exec()

        def edit(uid, vals):
            d = QDialog(self);
            d.setWindowTitle("Изменить пользователя");
            d.setFixedWidth(350);
            f = QFormLayout(d)
            u = QLineEdit(vals[1])
            p = QLineEdit();
            p.setPlaceholderText("Оставьте пустым, если не меняется")
            p.setEchoMode(QLineEdit.EchoMode.Password)
            r = QComboBox();
            r.addItems(["teacher", "admin"])
            r.setCurrentText(vals[2])
            f.addRow("Логин:", u);
            f.addRow("Новый пароль:", p);
            f.addRow("Роль:", r)
            b = QPushButton("Сохранить")

            def save_u():
                if p.text().strip():
                    db_query("UPDATE users SET username=%s, password_hash=%s, role=%s WHERE id=%s",
                             (u.text(), hash_pwd(p.text().strip()), r.currentText(), uid))
                else:
                    db_query("UPDATE users SET username=%s, role=%s WHERE id=%s", (u.text(), r.currentText(), uid))
                d.accept()

            b.clicked.connect(save_u)
            f.addRow(b);
            d.exec()

        return self.make_crud_page(
            ["ID", "Логин", "Роль"],
            lambda t: ("SELECT id, username, role FROM users WHERE username ILIKE %s ORDER BY id", (f"%{t}%",)),
            "добавить пользователя", add, edit, "users"
        )

    # формы для работы педагога
    def ui_t_groups(self):
        return self.make_crud_page(
            ["ID", "название", "кружок", "кол-во детей"],
            lambda t: (
                "SELECT g.id, g.name, c.name, COUNT(gs.child_id) FROM groups g JOIN clubs c ON g.club_id=c.id LEFT JOIN group_students gs ON g.id=gs.group_id WHERE c.teacher_id=%s AND g.name ILIKE %s GROUP BY g.id, g.name, c.name",
                (self.user.get('teacher_id'), f"%{t}%"))
        )

    def ui_t_lessons(self):
        return self.make_crud_page(
            ["ID", "дата", "группа", "тема"],
            lambda t: (
                "SELECT l.id, l.lesson_date, g.name, l.topic FROM lessons l JOIN groups g ON l.group_id=g.id JOIN clubs c ON g.club_id=c.id WHERE c.teacher_id=%s AND l.topic ILIKE %s ORDER BY l.lesson_date DESC",
                (self.user.get('teacher_id'), f"%{t}%"))
        )


if __name__ == "__main__":
    auto_init_database()
    app = QApplication(sys.argv)
    dlg = LoginDialog()
    if dlg.exec() == QDialog.DialogCode.Accepted:
        win = MainWindow(dlg.user)
        win.show_home()
        win.show()
        sys.exit(app.exec())
