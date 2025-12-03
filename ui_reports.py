from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QComboBox, QLabel,
    QLineEdit, QGroupBox, QFormLayout, QDateEdit,
    QMessageBox, QTimeEdit
)
from PyQt6.QtCore import QDate, QTime
import logging

class ReportsWidget(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Выбор отчета
        report_group = QGroupBox("Выбор отчета")
        report_layout = QFormLayout()
        
        self.report_combo = QComboBox()
        self.report_combo.addItems([
            "1. Маршруты по станциям",
            "2. Статистика по персоналу",
            "3. Расписание поездов",
            "4. Движение бригад"
        ])
        self.report_combo.currentIndexChanged.connect(self.update_report_params)
        
        report_layout.addRow("Отчет:", self.report_combo)
        report_group.setLayout(report_layout)
        
        # Параметры отчета
        self.params_group = QGroupBox("Параметры отчета")
        self.params_layout = QFormLayout()
        self.params_group.setLayout(self.params_layout)
        self.params_group.setVisible(False)
        
        self.param_widgets = {}
        
        # Кнопки
        button_layout = QHBoxLayout()
        self.generate_button = QPushButton("Сформировать отчет")
        self.export_button = QPushButton("Экспорт в CSV")
        
        self.generate_button.clicked.connect(self.generate_report)
        self.export_button.clicked.connect(self.export_report)
        self.export_button.setEnabled(False)
        
        button_layout.addWidget(self.generate_button)
        button_layout.addWidget(self.export_button)
        button_layout.addStretch()
        
        # Таблица результатов
        self.result_table = QTableWidget()
        
        layout.addWidget(report_group)
        layout.addWidget(self.params_group)
        layout.addLayout(button_layout)
        layout.addWidget(self.result_table)
        
        self.setLayout(layout)
    
    def update_report_params(self):
        # Очищаем предыдущие параметры
        while self.params_layout.rowCount() > 0:
            self.params_layout.removeRow(0)
        
        self.param_widgets.clear()
        
        report_type = self.report_combo.currentText()
        
        if report_type == "1. Маршруты по станциям":  # Исправлено
            self.params_group.setVisible(True)
            
            station_combo = QComboBox()
            stations = self.db.execute_query("SELECT station_code, name FROM stations", fetch=True)[0]
            station_combo.addItem("Все станции", None)
            for station in stations:
                station_combo.addItem(f"{station['name']} ({station['station_code']})", station['station_code'])
            
            date_from = QDateEdit()
            date_from.setDate(QDate.currentDate().addMonths(-1))
            date_to = QDateEdit()
            date_to.setDate(QDate.currentDate())
            
            sort_combo = QComboBox()
            sort_combo.addItems(["Название станции", "Количество маршрутов", "Время отправления"])
            
            self.param_widgets['station'] = station_combo
            self.param_widgets['date_from'] = date_from
            self.param_widgets['date_to'] = date_to
            self.param_widgets['sort'] = sort_combo
            
            self.params_layout.addRow("Станция:", station_combo)
            self.params_layout.addRow("Дата с:", date_from)
            self.params_layout.addRow("Дата по:", date_to)
            self.params_layout.addRow("Сортировка:", sort_combo)
        
        elif report_type == "2. Статистика по персоналу":
            self.params_group.setVisible(True)
            
            position_combo = QComboBox()
            positions = self.db.execute_query("SELECT position_code, position_name FROM positions", fetch=True)[0]
            position_combo.addItem("Все должности", None)
            for position in positions:
                position_combo.addItem(position['position_name'], position['position_code'])
            
            brigade_combo = QComboBox()
            brigades = self.db.execute_query("SELECT brigade_code, brigade_name FROM brigades", fetch=True)[0]
            brigade_combo.addItem("Все бригады", None)
            for brigade in brigades:
                brigade_combo.addItem(brigade['brigade_name'], brigade['brigade_code'])
            
            group_combo = QComboBox()
            group_combo.addItems(["По должности", "По бригаде", "По станции"])
            
            self.param_widgets['position'] = position_combo
            self.param_widgets['brigade'] = brigade_combo
            self.param_widgets['group'] = group_combo
            
            self.params_layout.addRow("Должность:", position_combo)
            self.params_layout.addRow("Бригада:", brigade_combo)
            self.params_layout.addRow("Группировка:", group_combo)
        
        elif report_type == "3. Расписание поездов":
            self.params_group.setVisible(True)
            
            train_combo = QComboBox()
            trains = self.db.execute_query("""
                SELECT t.train_code, t.train_name, s.name as station_name 
                FROM trains t 
                JOIN stations s ON t.station_code = s.station_code
            """, fetch=True)[0]
            train_combo.addItem("Все поезда", None)
            for train in trains:
                train_combo.addItem(f"{train['train_name']} ({train['station_name']})", train['train_code'])
            
            time_from = QTimeEdit()
            time_from.setTime(QTime(0, 0, 0))
            time_to = QTimeEdit()
            time_to.setTime(QTime(23, 59, 59))
            
            self.param_widgets['train'] = train_combo
            self.param_widgets['time_from'] = time_from
            self.param_widgets['time_to'] = time_to
            
            self.params_layout.addRow("Поезд:", train_combo)
            self.params_layout.addRow("Время с:", time_from)
            self.params_layout.addRow("Время по:", time_to)
        
        elif report_type == "4. Движение бригад":
            self.params_group.setVisible(True)
            
            brigade_combo = QComboBox()
            brigades = self.db.execute_query("SELECT brigade_code, brigade_name FROM brigades", fetch=True)[0]
            brigade_combo.addItem("Все бригады", None)
            for brigade in brigades:
                brigade_combo.addItem(brigade['brigade_name'], brigade['brigade_code'])
            
            date_from = QDateEdit()
            date_from.setDate(QDate.currentDate().addMonths(-1))
            date_to = QDateEdit()
            date_to.setDate(QDate.currentDate())
            
            show_details = QComboBox()
            show_details.addItems(["Только сводка", "С детализацией по маршрутам"])
            
            self.param_widgets['brigade'] = brigade_combo
            self.param_widgets['date_from'] = date_from
            self.param_widgets['date_to'] = date_to
            self.param_widgets['details'] = show_details
            
            self.params_layout.addRow("Бригада:", brigade_combo)
            self.params_layout.addRow("Дата с:", date_from)
            self.params_layout.addRow("Дата по:", date_to)
            self.params_layout.addRow("Детализация:", show_details)
    
    def generate_report(self):
        report_type = self.report_combo.currentText()
        
        try:
            if report_type == "1. Маршруты по станциям":  # Исправлено
                self.generate_station_routes_report()
            elif report_type == "2. Статистика по персоналу":
                self.generate_staff_statistics_report()
            elif report_type == "3. Расписание поездов":
                self.generate_schedule_report()
            elif report_type == "4. Движение бригад":
                self.generate_brigade_movement_report()
            
            self.export_button.setEnabled(True)
            
        except Exception as e:
            logging.error(f"Ошибка формирования отчета: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось сформировать отчет: {e}")
    
    def generate_station_routes_report(self):
        """Отчет 1: Маршруты по станциям с группировкой"""
        station_id = self.param_widgets['station'].currentData()
        date_from = self.param_widgets['date_from'].date().toString("yyyy-MM-dd")
        date_to = self.param_widgets['date_to'].date().toString("yyyy-MM-dd")
        
        query = """
            SELECT 
                s.station_code,
                s.name as station_name,
                COUNT(DISTINCT r.route_code) as total_routes,
                COUNT(DISTINCT t.train_code) as total_trains,
                MIN(r.departure_time) as first_departure,
                MAX(r.arrival_time) as last_arrival,
                COUNT(DISTINCT st.person_inn) as staff_count
            FROM stations s
            LEFT JOIN routes r ON s.station_code IN (r.departure_station, r.arrival_station)
            LEFT JOIN trains t ON s.station_code = t.station_code
            LEFT JOIN staff st ON s.station_code = st.station_code
            WHERE 1=1
        """
        
        params = []
        if station_id:
            query += " AND s.station_code = %s"
            params.append(station_id)
        
        query += """
            GROUP BY s.station_code, s.name
            HAVING COUNT(DISTINCT r.route_code) > 0
            ORDER BY total_routes DESC
        """
        
        result, columns = self.db.execute_query(query, tuple(params), fetch=True)
        self.display_report(result, columns)
    
    def generate_staff_statistics_report(self):
        """Отчет 2: Статистика по персоналу с вычисляемыми полями"""
        position_id = self.param_widgets['position'].currentData()
        brigade_id = self.param_widgets['brigade'].currentData()
        group_by = self.param_widgets['group'].currentText()
        
        if group_by == "По должности":
            group_field = "p.position_name"
            group_label = "Должность"
        elif group_by == "По бригаде":
            group_field = "b.brigade_name"
            group_label = "Бригада"
        else:
            group_field = "s2.name"
            group_label = "Станция"
        
        query = f"""
            SELECT 
                {group_field} as {group_label},
                COUNT(DISTINCT st.person_inn) as staff_count,
                STRING_AGG(DISTINCT st.person_inn, ', ') as inn_list,
                COUNT(DISTINCT st.station_code) as stations_count,
                STRING_AGG(DISTINCT s2.name, ', ') as station_list
            FROM staff st
            JOIN positions p ON st.position_code = p.position_code
            LEFT JOIN brigades b ON st.brigade_code = b.brigade_code
            JOIN stations s2 ON st.station_code = s2.station_code
            WHERE 1=1
        """
        
        params = []
        if position_id:
            query += " AND st.position_code = %s"
            params.append(position_id)
        
        if brigade_id:
            query += " AND st.brigade_code = %s"
            params.append(brigade_id)
        
        query += f" GROUP BY {group_field} ORDER BY staff_count DESC"
        
        result, columns = self.db.execute_query(query, tuple(params), fetch=True)
        self.display_report(result, columns)
    
    def generate_schedule_report(self):
        """Отчет 3: Расписание поездов с промежуточными остановками"""
        train_code = self.param_widgets['train'].currentData()
        time_from = self.param_widgets['time_from'].time().toString("HH:mm:ss")
        time_to = self.param_widgets['time_to'].time().toString("HH:mm:ss")
        
        query = """
            SELECT 
                r.route_code,
                t.train_name,
                s1.name as departure_station,
                s2.name as arrival_station,
                r.departure_time,
                r.arrival_time,
                EXTRACT(EPOCH FROM (r.arrival_time - r.departure_time))/60 as duration_minutes,
                b.brigade_name,
                COUNT(rd.stop_number) as stops_count,
                STRING_AGG(s3.name || ' (' || rd.arrival_time || ')', ' -> ') as route_stops
            FROM routes r
            JOIN trains t ON r.owner_station_code = t.station_code AND r.train_code = t.train_code
            JOIN stations s1 ON r.departure_station = s1.station_code
            JOIN stations s2 ON r.arrival_station = s2.station_code
            JOIN brigades b ON r.brigade_code = b.brigade_code
            LEFT JOIN route_data rd ON r.route_code = rd.route_code
            LEFT JOIN stations s3 ON rd.station_code = s3.station_code
            WHERE r.departure_time BETWEEN %s AND %s
        """
        
        params = [time_from, time_to]
        
        if train_code:
            query += " AND t.train_code = %s"
            params.append(train_code)
        
        query += """
            GROUP BY r.route_code, t.train_name, s1.name, s2.name, r.departure_time, 
                     r.arrival_time, b.brigade_name
            ORDER BY r.departure_time
        """
        
        result, columns = self.db.execute_query(query, tuple(params), fetch=True)
        self.display_report(result, columns)
    
    def generate_brigade_movement_report(self):
        """Отчет 4: Движение бригад"""
        brigade_id = self.param_widgets['brigade'].currentData()
        date_from = self.param_widgets['date_from'].date().toString("yyyy-MM-dd")
        date_to = self.param_widgets['date_to'].date().toString("yyyy-MM-dd")
        show_details = self.param_widgets['details'].currentText()
        
        if show_details == "Только сводка":
            query = """
                SELECT 
                    b.brigade_code,
                    b.brigade_name,
                    COUNT(DISTINCT r.route_code) as total_routes,
                    COUNT(DISTINCT s.station_code) as stations_served,
                    MIN(r.departure_time) as earliest_departure,
                    MAX(r.arrival_time) as latest_arrival,
                    COUNT(DISTINCT st.person_inn) as staff_count,
                    STRING_AGG(DISTINCT p.position_name, ', ') as positions
                FROM brigades b
                LEFT JOIN routes r ON b.brigade_code = r.brigade_code
                LEFT JOIN staff st ON b.brigade_code = st.brigade_code
                LEFT JOIN positions p ON st.position_code = p.position_code
                LEFT JOIN stations s ON r.departure_station = s.station_code OR r.arrival_station = s.station_code
                WHERE 1=1
            """
        else:
            query = """
                SELECT 
                    b.brigade_name,
                    r.route_code,
                    t.train_name,
                    s1.name as departure_station,
                    s2.name as arrival_station,
                    r.departure_time,
                    r.arrival_time,
                    EXTRACT(EPOCH FROM (r.arrival_time - r.departure_time))/60 as duration_minutes,
                    COUNT(DISTINCT st.person_inn) as brigade_staff_count,
                    STRING_AGG(DISTINCT st.full_name, ', ') as staff_list
                FROM brigades b
                LEFT JOIN routes r ON b.brigade_code = r.brigade_code
                LEFT JOIN trains t ON r.owner_station_code = t.station_code AND r.train_code = t.train_code
                LEFT JOIN stations s1 ON r.departure_station = s1.station_code
                LEFT JOIN stations s2 ON r.arrival_station = s2.station_code
                LEFT JOIN staff st ON b.brigade_code = st.brigade_code
                WHERE 1=1
            """
        
        params = []
        
        if brigade_id:
            query += " AND b.brigade_code = %s"
            params.append(brigade_id)
        
        if show_details == "Только сводка":
            query += " GROUP BY b.brigade_code, b.brigade_name ORDER BY total_routes DESC"
        else:
            query += " GROUP BY b.brigade_name, r.route_code, t.train_name, s1.name, s2.name, r.departure_time, r.arrival_time ORDER BY b.brigade_name, r.departure_time"
        
        result, columns = self.db.execute_query(query, tuple(params), fetch=True)
        self.display_report(result, columns)
    
    def display_report(self, data, columns):
        self.result_table.setRowCount(len(data))
        self.result_table.setColumnCount(len(columns))
        self.result_table.setHorizontalHeaderLabels(columns)
        
        for row_idx, row in enumerate(data):
            for col_idx, col in enumerate(columns):
                value = row[col]
                item = QTableWidgetItem(str(value) if value is not None else "")
                self.result_table.setItem(row_idx, col_idx, item)
        
        self.result_table.resizeColumnsToContents()
    
    def export_report(self):
        # Экспорт в CSV (заглушка)
        QMessageBox.information(self, "Экспорт", "Экспорт в CSV еще не реализован")
