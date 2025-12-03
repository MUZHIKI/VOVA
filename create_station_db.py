#!/usr/bin/env python3
"""
Скрипт для создания базы данных station_db на виртуальной машине
Использует проброс портов через VirtualBox
"""
import psycopg2
import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Параметры подключения - такие же как в тесте коллеги
CONNECTION_PARAMS = {
    'host': '127.0.0.1',
    'port': 5433,
    'dbname': 'postgres',  # Подключаемся к системной БД
    'user': 'postgres',     # Или 'restaurant_user' если есть
    'password': ''          # Ваш пароль
}

def test_connection():
    """Тест подключения к PostgreSQL"""
    try:
        conn = psycopg2.connect(**CONNECTION_PARAMS)
        print("✅ Подключение к PostgreSQL успешно!")
        
        cur = conn.cursor()
        cur.execute("SELECT version();")
        print(f"PostgreSQL: {cur.fetchone()[0]}")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def create_database():
    """Создание базы данных station_db"""
    try:
        conn = psycopg2.connect(**CONNECTION_PARAMS)
        conn.autocommit = True
        cur = conn.cursor()
        
        # Проверяем существование базы
        cur.execute("SELECT 1 FROM pg_database WHERE datname = 'station_db'")
        exists = cur.fetchone()
        
        if exists:
            print("✅ База данных 'station_db' уже существует")
        else:
            # Создаем базу данных
            cur.execute("CREATE DATABASE station_db")
            print("✅ База данных 'station_db' создана")
        
        # Проверяем пользователя postgres
        print("Проверка пользователя postgres...")
        
        cur.close()
        conn.close()
        
        return True
    except Exception as e:
        print(f"❌ Ошибка создания базы данных: {e}")
        return False

def create_user():
    """Создание пользователя station_user (опционально)"""
    try:
        conn = psycopg2.connect(**CONNECTION_PARAMS)
        conn.autocommit = True
        cur = conn.cursor()
        
        # Создаем пользователя
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'station_user'")
        user_exists = cur.fetchone()
        
        if user_exists:
            print("✅ Пользователь 'station_user' уже существует")
        else:
            # Создаем пользователя с паролем
            cur.execute("CREATE USER station_user WITH PASSWORD 'station123'")
            cur.execute("GRANT ALL PRIVILEGES ON DATABASE station_db TO station_user")
            print("✅ Пользователь 'station_user' создан (пароль: station123)")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"⚠️  Не удалось создать пользователя: {e}")
        print("Продолжаем с пользователем postgres...")
        return False

def grant_privileges():
    """Выдача прав на базу данных"""
    try:
        # Подключаемся к созданной базе
        params = CONNECTION_PARAMS.copy()
        params['dbname'] = 'station_db'
        conn = psycopg2.connect(**params)
        conn.autocommit = True
        cur = conn.cursor()
        
        # Даем права пользователю postgres (на всякий случай)
        cur.execute("GRANT ALL PRIVILEGES ON DATABASE station_db TO postgres")
        
        # Даем права на схему public
        cur.execute("GRANT ALL ON SCHEMA public TO postgres")
        
        cur.close()
        conn.close()
        print("✅ Права выданы успешно")
        return True
    except Exception as e:
        print(f"⚠️  Ошибка выдачи прав: {e}")
        return False

def main():
    print("=" * 60)
    print("СОЗДАНИЕ БАЗЫ ДАННЫХ STATION_DB НА ВИРТУАЛЬНОЙ МАШИНЕ")
    print("=" * 60)
    print("Подключение через проброс портов VirtualBox")
    print(f"Хост: {CONNECTION_PARAMS['host']}:{CONNECTION_PARAMS['port']}")
    print(f"Пользователь: {CONNECTION_PARAMS['user']}")
    print("=" * 60)
    
    # Шаг 1: Тест подключения
    print("\n1️⃣  Тестирование подключения...")
    if not test_connection():
        print("\n🚨 НЕ УДАЛОСЬ ПОДКЛЮЧИТЬСЯ")
        print("Проверьте:")
        print("1. Виртуальная машина запущена?")
        print("2. Проброс портов настроен? (127.0.0.1:5433 → VM:5432)")
        print("3. PostgreSQL запущен на виртуалке?")
        print("4. Правильный пароль?")
        
        # Предлагаем варианты паролей
        passwords = ['password', '123456', 'postgres', 'admin']
        for pwd in passwords:
            try:
                CONNECTION_PARAMS['password'] = pwd
                conn = psycopg2.connect(**CONNECTION_PARAMS, connect_timeout=2)
                print(f"\n🎉 Найден пароль: '{pwd}'")
                break
            except:
                continue
        
        return
    
    # Шаг 2: Создание базы данных
    print("\n2️⃣  Создание базы данных 'station_db'...")
    if not create_database():
        print("Не удалось создать базу данных")
        return
    
    # Шаг 3: Создание пользователя (опционально)
    print("\n3️⃣  Создание пользователя...")
    create_user()
    
    # Шаг 4: Выдача прав
    print("\n4️⃣  Выдача прав...")
    grant_privileges()
    
    print("\n" + "=" * 60)
    print("✅ БАЗА ДАННЫХ ГОТОВА!")
    print("=" * 60)
    print("\nДЛЯ ИСПОЛЬЗОВАНИЯ В config.py:")
    print("""
# Вариант 1: С пользователем postgres
db_config = DatabaseConfig(
    host='127.0.0.1',
    port=5433,
    database='station_db',
    user='postgres',
    password='password'  # Ваш пароль
)

# Вариант 2: С пользователем station_user  
db_config = DatabaseConfig(
    host='127.0.0.1',
    port=5433,
    database='station_db',
    user='station_user',
    password='station123'
)
    """)
    
    print("\nДалее запустите:")
    print("python init_database.py  # Создание таблиц")
    print("python main.py           # Запуск приложения")

if __name__ == "__main__":
    main()