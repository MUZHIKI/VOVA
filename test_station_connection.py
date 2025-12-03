#!/usr/bin/env python3
"""
Тест подключения к базе station_db
"""
import psycopg2
import sys
from config import db_config

def test_connection():
    print("=" * 60)
    print("ТЕСТ ПОДКЛЮЧЕНИЯ К STATION_DB")
    print("=" * 60)
    print(f"Хост: {db_config.host}:{db_config.port}")
    print(f"База: {db_config.database}")
    print(f"Пользователь: {db_config.user}")
    print(f"Пароль: {db_config.password}")
    print("=" * 60)
    
    try:
        # Пробуем подключиться
        conn = psycopg2.connect(
            host=db_config.host,
            port=db_config.port,
            database=db_config.database,
            user=db_config.user,
            password=db_config.password,
            connect_timeout=5
        )
        
        print("✅ Подключение к station_db успешно!")
        
        cursor = conn.cursor()
        
        # Проверяем версию PostgreSQL
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"\n📋 {version}")
        
        # Проверяем таблицы
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        table_count = cursor.fetchone()[0]
        
        if table_count > 0:
            print(f"\n📊 Таблиц в базе: {table_count}")
            
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
                LIMIT 10
            """)
            tables = cursor.fetchall()
            
            print("\n📋 Первые таблицы:")
            for table in tables:
                print(f"  - {table[0]}")
            
            # Проверяем stations (первая таблица)
            try:
                cursor.execute("SELECT * FROM stations LIMIT 3;")
                rows = cursor.fetchall()
                if rows:
                    print("\n🏢 Данные из таблицы stations:")
                    for row in rows:
                        print(f"  ID: {row[0]}, Название: {row[1]}")
            except:
                print("\n⚠️  Таблица stations пуста или не существует")
        else:
            print("\n⚠️  Таблицы не найдены. База данных пуста.")
            print("   Запустите: python init_database.py")
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
        print("=" * 60)
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ Ошибка подключения: {e}")
        print("\n🚨 ВОЗМОЖНЫЕ ПРИЧИНЫ:")
        print("1. База данных 'station_db' не существует")
        print("2. Неправильный пароль пользователя")
        print("3. Пользователь не имеет прав на базу")
        
        print("\n🔧 РЕШЕНИЯ:")
        print("A. Создать базу данных:")
        print("   python create_station_db.py")
        print("\nB. Проверить/сбросить пароль PostgreSQL:")
        print("   python reset_vm_password.py")
        print("\nC. Проверить проброс портов:")
        print("   - Виртуалка запущена?")
        print("   - В VirtualBox: Настройки → Сеть → Проброс портов")
        print("   - Правило: 127.0.0.1:5433 → 5432")
        
        return False
        
    except Exception as e:
        print(f"❌ Неизвестная ошибка: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)