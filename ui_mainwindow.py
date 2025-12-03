from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QMessageBox,
    QDialog, QFormLayout, QLineEdit, QComboBox,
    QTimeEdit, QTableWidget, QTableWidgetItem,
    QGroupBox  # ДОБАВЛЕНО
)
from PyQt6.QtCore import Qt
from ui_tablewidget import TableWidget
from ui_reports import ReportsWidget
import logging

class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Система управления железнодорожным вокзалом")
        self.setGeometry(100, 100, 1200, 800)
        
        # Центральный виджет с вкладками
        self.tab_widget = QTabWidget()
        
        # Вкладки для каждой таблицы
        self.tables = {
            "Станции": ("stations", ["station_code"]),
            "Типы поездов": ("train_types", ["type_code"]),
            "Поезда": ("trains", ["station_code", "train_code"]),
            "Бригады": ("brigades", ["brigade_code"]),
            "Должности": ("positions", ["position_code"]),
            "Персонал": ("staff", ["station_code", "person_inn"]),
            "Маршруты": ("routes", ["route_code"]),
            "Данные маршрутов": ("route_data", ["route_code", "stop_number"])
        }
        
        for name, (table_name, pk_columns) in self.tables.items():
            widget = TableWidget(self.db, table_name, pk_columns)
            self.tab_widget.addTab(widget, name)
        
        # Вкладка для формы 1:М (Станция -> Поезда)
        self.one_to_many_tab = self.create_one_to_many_tab()
        self.tab_widget.addTab(self.one_to_many_tab, "Станция → Поезда")
        
        # Вкладка для отчетов
        self.reports_tab = ReportsWidget(self.db)
        self.tab_widget.addTab(self.reports_tab, "Отчеты")
        
        self.setCentralWidget(self.tab_widget)
        
        # Статус бар
        self.statusBar().showMessage("Готово")
    
    def create_one_to_many_tab(self):
        """Форма для ввода данных в две таблицы с отношением 1:М"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Верхняя часть: выбор станции
        station_group = QGroupBox("Выбор станции")
        station_layout = QFormLayout()
        
        self.station_combo = QComboBox()
        self.load_stations()
        self.station_combo.currentIndexChanged.connect(self.load_trains_for_station)
        
        station_layout.addRow("Станция:", self.station_combo)
        station_group.setLayout(station_layout)
        
        # Таблица поездов для выбранной станции
        self.trains_table = QTableWidget()
        self.trains_table.setColumnCount(4)
        self.trains_table.setHorizontalHeaderLabels(["Код", "Название", "Тип", "Действия"])
        
        # Форма для добавления нового поезда
        add_group = QGroupBox("Добавить новый поезд")
        add_layout = QFormLayout()
        
        self.train_name_input = QLineEdit()
        self.train_code_input = QLineEdit()
        self.train_type_combo = QComboBox()
        self.load_train_types()
        
        add_layout.addRow("Название поезда:", self.train_name_input)
        add_layout.addRow("Код поезда:", self.train_code_input)
        add_layout.addRow("Тип поезда:", self.train_type_combo)
        
        add_button = QPushButton("Добавить поезд")
        add_button.clicked.connect(self.add_train_to_station)
        
        add_layout.addRow(add_button)
        add_group.setLayout(add_layout)
        
        layout.addWidget(station_group)
        layout.addWidget(self.trains_table)
        layout.addWidget(add_group)
        
        widget.setLayout(layout)
        return widget
    
    def load_stations(self):
        try:
            stations, _ = self.db.execute_query(
                "SELECT station_code, name FROM stations ORDER BY name",
                fetch=True
            )
            self.station_combo.clear()
            for station in stations:
                self.station_combo.addItem(
                    f"{station['name']} ({station['station_code']})",
                    station['station_code']
                )
        except Exception as e:
            logging.error(f"Ошибка загрузки станций: {e}")
    
    def load_train_types(self):
        try:
            types, _ = self.db.execute_query(
                "SELECT type_code, type_name FROM train_types ORDER BY type_name",
                fetch=True
            )
            self.train_type_combo.clear()
            for type_ in types:
                self.train_type_combo.addItem(
                    type_['type_name'],
                    type_['type_code']
                )
        except Exception as e:
            logging.error(f"Ошибка загрузки типов поездов: {e}")
    
    def load_trains_for_station(self):
        station_id = self.station_combo.currentData()
        if not station_id:
            return
        
        try:
            query = """
                SELECT t.train_code, t.train_name, tt.type_name
                FROM trains t
                JOIN train_types tt ON t.type_code = tt.type_code
                WHERE t.station_code = %s
                ORDER BY t.train_code
            """
            trains, _ = self.db.execute_query(query, (station_id,), fetch=True)
            
            self.trains_table.setRowCount(len(trains))
            for row_idx, train in enumerate(trains):
                self.trains_table.setItem(row_idx, 0, QTableWidgetItem(str(train['train_code'])))
                self.trains_table.setItem(row_idx, 1, QTableWidgetItem(train['train_name']))
                self.trains_table.setItem(row_idx, 2, QTableWidgetItem(train['type_name']))
                
                # Кнопка удаления
                delete_btn = QPushButton("Удалить")
                delete_btn.clicked.connect(lambda checked, r=row_idx: self.delete_train(station_id, r))
                self.trains_table.setCellWidget(row_idx, 3, delete_btn)
            
            self.trains_table.resizeColumnsToContents()
            
        except Exception as e:
            logging.error(f"Ошибка загрузки поездов: {e}")
    
    def add_train_to_station(self):
        station_id = self.station_combo.currentData()
        train_name = self.train_name_input.text()
        train_code = self.train_code_input.text()
        type_code = self.train_type_combo.currentData()
        
        if not all([station_id, train_name, train_code, type_code]):
            QMessageBox.warning(self, "Внимание", "Заполните все поля")
            return
        
        try:
            data = {
                'station_code': station_id,
                'train_code': train_code,
                'type_code': type_code,
                'train_name': train_name
            }
            
            self.db.insert_record('trains', data)
            
            # Очистка полей и обновление таблицы
            self.train_name_input.clear()
            self.train_code_input.clear()
            self.load_trains_for_station()
            
            QMessageBox.information(self, "Успех", "Поезд успешно добавлен")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось добавить поезд: {e}")
    
    def delete_train(self, station_id, row_idx):
        train_code = self.trains_table.item(row_idx, 0).text()
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить поезд {train_code}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_record('trains', ['station_code', 'train_code'], [station_id, train_code])
                self.load_trains_for_station()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить поезд: {e}")
