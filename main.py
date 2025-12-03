import sys
import logging
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QTranslator, QLibraryInfo

from database import Database
from ui_mainwindow import MainWindow

def test_db_connection(db):
    """Функция тестирования подключения к БД"""
    if not db.connect():
        return False
    
    try:
        # Тестируем подключение
        success = db.test_connection()
        if success:
            logging.info("Подключение к БД успешно установлено")
            return True
        else:
            logging.error("Не удалось выполнить тестовый запрос к БД")
            return False
    except Exception as e:
        logging.error(f"Ошибка тестирования БД: {e}")
        return False

def main():
    # Настройка логирования
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('railway_app.log'),
            logging.StreamHandler()
        ]
    )
    
    # Создание приложения
    app = QApplication(sys.argv)
    
    # Подключение к базе данных на виртуальной машине
    logging.info("Попытка подключения к базе данных...")
    
    # ВАРИАНТ 1: Без параметров (использует настройки из config.py)
    db = Database()
    
    # ВАРИАНТ 2: С параметрами (если нужно переопределить)
    # db = Database(
    #     host='127.0.0.1',
    #     port=5433,
    #     database='station_db',
    #     user='postgres',
    #     password='password'  # Замените на ваш пароль
    # )
    
    # Тестируем подключение
    if not test_db_connection(db):
        QMessageBox.critical(
            None, 
            "Ошибка подключения",
            "Не удалось подключиться к базе данных на виртуальной машине.\n\n"
            "Проверьте:\n"
            "1. Запущена ли виртуальная машина\n"
            "2. Запущен ли PostgreSQL на виртуальной машине\n"
            "3. Правильность пароля в config.py\n"
            "4. Открыт ли порт 5433 в VirtualBox (проброс портов)\n\n"
            "Детали в лог-файле railway_app.log"
        )
        db.disconnect()
        sys.exit(1)
    
    # Создание главного окна
    try:
        window = MainWindow(db)
        window.show()
        
        # Запуск приложения
        exit_code = app.exec()
        
    except Exception as e:
        logging.error(f"Ошибка запуска приложения: {e}")
        QMessageBox.critical(None, "Ошибка", f"Ошибка запуска приложения: {e}")
        exit_code = 1
    finally:
        # Закрытие соединения с БД
        db.disconnect()
    
    sys.exit(exit_code)

if __name__ == '__main__':
    main()
