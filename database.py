import psycopg2
from psycopg2.extras import DictCursor
import logging
from config import DB_CONFIG

class Database:
    def __init__(self, host=None, database=None, user=None, password=None, port=None):
        """
        Конструктор класса Database.
        Принимает параметры подключения или использует значения по умолчанию из DB_CONFIG
        """
        # Если параметры переданы - используем их, иначе берем из конфигурации
        self.host = host if host is not None else DB_CONFIG['host']
        self.database = database if database is not None else DB_CONFIG['database']
        self.user = user if user is not None else DB_CONFIG['user']
        self.password = password if password is not None else DB_CONFIG['password']
        self.port = port if port is not None else DB_CONFIG['port']
        self.connection = None
        
    def connect(self):
        try:
            self.connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                connect_timeout=10
            )
            logging.info(f"Успешное подключение к базе данных: {self.database}")
            return True
        except psycopg2.OperationalError as e:
            logging.error(f"Ошибка подключения к БД: {e}")
            logging.error("Проверьте:")
            logging.error("1. Виртуальная машина запущена")
            logging.error("2. Проброс портов настроен (127.0.0.1:5433 -> VM:5432)")
            logging.error("3. PostgreSQL запущен на виртуальной машине")
            logging.error(f"4. Пользователь/пароль: {self.user}/{self.password}")
            return False
        except Exception as e:
            logging.error(f"Неизвестная ошибка: {e}")
            return False
    
    def disconnect(self):
        if self.connection and not self.connection.closed:
            self.connection.close()
            logging.info("Соединение с БД закрыто")
    
    def execute_query(self, query, params=None, fetch=False):
        try:
            with self.connection.cursor(cursor_factory=DictCursor) as cursor:
                cursor.execute(query, params or ())
                if fetch:
                    result = cursor.fetchall()
                    columns = [desc[0] for desc in cursor.description] if cursor.description else []
                    return result, columns
                else:
                    self.connection.commit()
                    return cursor.rowcount
        except Exception as e:
            self.connection.rollback()
            logging.error(f"Ошибка запроса: {e}")
            raise
    
    def get_table_data(self, table_name):
        query = f"SELECT * FROM {table_name}"
        return self.execute_query(query, fetch=True)
    
    def insert_record(self, table_name, data):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
        return self.execute_query(query, tuple(data.values()))
    
    def update_record(self, table_name, pk_columns, pk_values, data):
        set_clause = ', '.join([f"{k} = %s" for k in data.keys()])
        where_clause = ' AND '.join([f"{col} = %s" for col in pk_columns])
        query = f"UPDATE {table_name} SET {set_clause} WHERE {where_clause}"
        params = tuple(data.values()) + tuple(pk_values)
        return self.execute_query(query, params)
    
    def delete_record(self, table_name, pk_columns, pk_values):
        where_clause = ' AND '.join([f"{col} = %s" for col in pk_columns])
        query = f"DELETE FROM {table_name} WHERE {where_clause}"
        return self.execute_query(query, pk_values)
    
    def test_connection(self):
        """Тестирование подключения"""
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT version();")
                version = cursor.fetchone()
                logging.info(f"PostgreSQL версия: {version[0]}")
                return True
        except Exception as e:
            logging.error(f"Ошибка тестирования подключения: {e}")
            return False
