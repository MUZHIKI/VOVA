from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QLineEdit, QComboBox,
    QLabel, QMessageBox, QDialog, QFormLayout,
    QGroupBox, QCheckBox, QDateTimeEdit, QTimeEdit
)
from PyQt6.QtCore import Qt
import logging

class TableWidget(QWidget):
    def __init__(self, db, table_name, pk_columns):
        super().__init__()
        self.db = db
        self.table_name = table_name
        self.pk_columns = pk_columns
        self.current_sort_column = 0
        self.current_sort_order = Qt.SortOrder.AscendingOrder
        self.filter_conditions = {}
        
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Панель поиска и фильтрации
        search_panel = QHBoxLayout()
        
        self.search_field = QComboBox()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск...")
        self.search_button = QPushButton("Найти")
        self.search_button.clicked.connect(self.search)
        
        self.filter_button = QPushButton("Фильтр")
        self.filter_button.clicked.connect(self.open_filter_dialog)
        
        search_panel.addWidget(QLabel("Поле:"))
        search_panel.addWidget(self.search_field)
        search_panel.addWidget(self.search_input)
        search_panel.addWidget(self.search_button)
        search_panel.addWidget(self.filter_button)
        search_panel.addStretch()
        
        # Панель кнопок
        button_panel = QHBoxLayout()
        self.add_button = QPushButton("Добавить")
        self.edit_button = QPushButton("Редактировать")
        self.delete_button = QPushButton("Удалить")
        self.refresh_button = QPushButton("Обновить")
        
        self.add_button.clicked.connect(self.add_record)
        self.edit_button.clicked.connect(self.edit_record)
        self.delete_button.clicked.connect(self.delete_record)
        self.refresh_button.clicked.connect(self.load_data)
        
        button_panel.addWidget(self.add_button)
        button_panel.addWidget(self.edit_button)
        button_panel.addWidget(self.delete_button)
        button_panel.addWidget(self.refresh_button)
        button_panel.addStretch()
        
        # Таблица
        self.table = QTableWidget()
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().sectionClicked.connect(self.sort_table)
        
        layout.addLayout(search_panel)
        layout.addLayout(button_panel)
        layout.addWidget(self.table)
        
        self.setLayout(layout)
    
    def load_data(self):
        try:
            # Получаем данные и структуру таблицы
            query = f"SELECT * FROM {self.table_name}"
            where_clause = ""
            params = []
            
            if self.filter_conditions:
                conditions = []
                for field, (operator, value) in self.filter_conditions.items():
                    if operator == "равно":
                        conditions.append(f"{field} = %s")
                        params.append(value)
                    elif operator == "содержит":
                        conditions.append(f"{field} LIKE %s")
                        params.append(f"%{value}%")
                    elif operator == "больше":
                        conditions.append(f"{field} > %s")
                        params.append(value)
                    elif operator == "меньше":
                        conditions.append(f"{field} < %s")
                        params.append(value)
                
                where_clause = " WHERE " + " AND ".join(conditions)
                query += where_clause
            
            result, columns = self.db.execute_query(query, tuple(params), fetch=True)
            
            # Обновляем список полей для поиска
            self.search_field.clear()
            self.search_field.addItems(columns)
            
            # Заполняем таблицу
            self.table.setRowCount(len(result))
            self.table.setColumnCount(len(columns))
            self.table.setHorizontalHeaderLabels(columns)
            
            for row_idx, row in enumerate(result):
                for col_idx, col in enumerate(columns):
                    value = row[col]
                    item = QTableWidgetItem(str(value) if value is not None else "")
                    item.setData(Qt.ItemDataRole.UserRole, row)
                    self.table.setItem(row_idx, col_idx, item)
            
            self.table.resizeColumnsToContents()
            
        except Exception as e:
            logging.error(f"Ошибка загрузки данных: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {e}")
    
    def search(self):
        field = self.search_field.currentText()
        value = self.search_input.text()
        
        if not field or not value:
            return
        
        # Ищем в текущих данных
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                if self.table.horizontalHeaderItem(col).text() == field:
                    cell_value = self.table.item(row, col).text()
                    if value.lower() in cell_value.lower():
                        match = True
                        break
            
            self.table.setRowHidden(row, not match)
    
    def open_filter_dialog(self):
        dialog = FilterDialog(self.db, self.table_name)
        if dialog.exec():
            self.filter_conditions = dialog.get_conditions()
            self.load_data()
    
    def sort_table(self, column):
        if column == self.current_sort_column:
            self.current_sort_order = (
                Qt.SortOrder.DescendingOrder 
                if self.current_sort_order == Qt.SortOrder.AscendingOrder 
                else Qt.SortOrder.AscendingOrder
            )
        else:
            self.current_sort_column = column
            self.current_sort_order = Qt.SortOrder.AscendingOrder
        
        self.table.sortItems(column, self.current_sort_order)
    
    def add_record(self):
        dialog = RecordDialog(self.db, self.table_name, None)
        if dialog.exec():
            self.load_data()
    
    def edit_record(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Внимание", "Выберите запись для редактирования")
            return
        
        # Получаем значения первичного ключа
        pk_values = []
        for pk_col in self.pk_columns:
            for col in range(self.table.columnCount()):
                if self.table.horizontalHeaderItem(col).text() == pk_col:
                    pk_values.append(self.table.item(selected, col).text())
                    break
        
        dialog = RecordDialog(self.db, self.table_name, pk_values)
        if dialog.exec():
            self.load_data()
    
    def delete_record(self):
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Внимание", "Выберите запись для удаления")
            return
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Вы уверены, что хотите удалить выбранную запись?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                # Получаем значения первичного ключа
                pk_values = []
                for pk_col in self.pk_columns:
                    for col in range(self.table.columnCount()):
                        if self.table.horizontalHeaderItem(col).text() == pk_col:
                            pk_values.append(self.table.item(selected, col).text())
                            break
                
                self.db.delete_record(self.table_name, self.pk_columns, pk_values)
                self.load_data()
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {e}")

class FilterDialog(QDialog):
    def __init__(self, db, table_name):
        super().__init__()
        self.db = db
        self.table_name = table_name
        self.conditions = {}
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Фильтр")
        self.setGeometry(300, 300, 400, 300)
        
        layout = QVBoxLayout()
        
        # Получаем информацию о колонках
        query = f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{self.table_name}'"
        columns, _ = self.db.execute_query(query, fetch=True)
        
        self.filter_widgets = []
        
        for col_name, data_type in columns:
            group = QGroupBox(col_name)
            form = QFormLayout()
            
            operator_combo = QComboBox()
            operator_combo.addItems(["равно", "содержит", "больше", "меньше"])
            
            value_input = QLineEdit()
            
            if 'time' in data_type or data_type == 'time':
                value_input = QTimeEdit()
                value_input.setDisplayFormat("HH:mm:ss")
            elif 'date' in data_type:
                value_input = QDateTimeEdit()
                value_input.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
            
            form.addRow("Оператор:", operator_combo)
            form.addRow("Значение:", value_input)
            
            group.setLayout(form)
            layout.addWidget(group)
            
            self.filter_widgets.append((col_name, operator_combo, value_input))
        
        # Кнопки
        button_layout = QHBoxLayout()
        apply_button = QPushButton("Применить")
        clear_button = QPushButton("Очистить")
        cancel_button = QPushButton("Отмена")
        
        apply_button.clicked.connect(self.apply_filter)
        clear_button.clicked.connect(self.clear_filter)
        cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(apply_button)
        button_layout.addWidget(clear_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def apply_filter(self):
        self.conditions = {}
        for col_name, operator_combo, value_input in self.filter_widgets:
            if isinstance(value_input, QLineEdit):
                value = value_input.text()
            elif isinstance(value_input, (QTimeEdit, QDateTimeEdit)):
                value = value_input.time().toString("HH:mm:ss")
            else:
                value = value_input.text()
            
            if value:
                self.conditions[col_name] = (operator_combo.currentText(), value)
        
        self.accept()
    
    def clear_filter(self):
        for _, _, value_input in self.filter_widgets:
            if isinstance(value_input, QLineEdit):
                value_input.clear()
            elif isinstance(value_input, (QTimeEdit, QDateTimeEdit)):
                value_input.setTime(QTime(0, 0, 0))
        
        self.conditions = {}
        self.accept()
    
    def get_conditions(self):
        return self.conditions

class RecordDialog(QDialog):
    def __init__(self, db, table_name, pk_values=None):
        super().__init__()
        self.db = db
        self.table_name = table_name
        self.pk_values = pk_values
        self.is_edit = pk_values is not None
        self.init_ui()
    
    def init_ui(self):
        title = "Редактирование" if self.is_edit else "Добавление"
        self.setWindowTitle(f"{title} записи")
        self.setGeometry(300, 300, 400, 500)
        
        layout = QVBoxLayout()
        
        # Получаем информацию о колонках
        query = f"""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns 
            WHERE table_name = '{self.table_name}'
            ORDER BY ordinal_position
        """
        columns, _ = self.db.execute_query(query, fetch=True)
        
        self.input_widgets = {}
        form_layout = QFormLayout()
        
        for col_name, data_type, is_nullable, column_default in columns:
            label = QLabel(col_name)
            
            if 'serial' in data_type and not self.is_edit:
                # Для SERIAL полей при создании ничего не вводим
                widget = QLabel("(автоматически)")
            elif 'time' in data_type or data_type == 'time':
                widget = QTimeEdit()
                widget.setDisplayFormat("HH:mm:ss")
            elif 'date' in data_type:
                widget = QDateTimeEdit()
                widget.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
            elif 'bool' in data_type:
                widget = QComboBox()
                widget.addItems(["false", "true"])
            elif data_type in ['character varying', 'text', 'varchar']:
                widget = QLineEdit()
            elif data_type in ['integer', 'bigint', 'numeric']:
                widget = QLineEdit()
                widget.setValidator(QIntValidator() if 'int' in data_type else QDoubleValidator())
            else:
                widget = QLineEdit()
            
            # Если редактируем, загружаем текущие значения
            if self.is_edit and not ('serial' in data_type):
                # Нужно получить текущую запись
                pass
            
            self.input_widgets[col_name] = widget
            form_layout.addRow(label, widget)
        
        # Кнопки
        button_layout = QHBoxLayout()
        save_button = QPushButton("Сохранить")
        cancel_button = QPushButton("Отмена")
        
        save_button.clicked.connect(self.save_record)
        cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(form_layout)
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def save_record(self):
        try:
            data = {}
            for col_name, widget in self.input_widgets.items():
                if isinstance(widget, QLineEdit):
                    value = widget.text()
                elif isinstance(widget, QTimeEdit):
                    value = widget.time().toString("HH:mm:ss")
                elif isinstance(widget, QDateTimeEdit):
                    value = widget.dateTime().toString("yyyy-MM-dd HH:mm:ss")
                elif isinstance(widget, QComboBox):
                    value = widget.currentText()
                elif isinstance(widget, QLabel):
                    continue
                
                if value:
                    data[col_name] = value
            
            if self.is_edit:
                # Редактирование существующей записи
                pass
            else:
                # Добавление новой записи
                self.db.insert_record(self.table_name, data)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить запись: {e}")