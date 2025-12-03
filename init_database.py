#!/usr/bin/env python3
"""
init_database.py - Создание таблиц в базе station_db
Предполагается, что база данных уже создана
"""
import psycopg2
import logging
from config import db_config

def execute_sql_file(conn, sql_file_path):
    """Выполняет SQL файл, правильно обрабатывая функции и триггеры"""
    logger = logging.getLogger(__name__)
    
    with open(sql_file_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    cursor = conn.cursor()
    
    # Удаляем комментарии для упрощения
    lines = sql_content.split('\n')
    cleaned_lines = []
    for line in lines:
        # Убираем однострочные комментарии
        if '--' in line:
            line = line.split('--')[0]
        cleaned_lines.append(line)
    
    sql_content = '\n'.join(cleaned_lines)
    
    # Разделяем по точке с запятой, но учитываем конструкции $$
    commands = []
    current_command = ""
    in_dollar_quote = False
    dollar_quote_tag = None
    
    i = 0
    while i < len(sql_content):
        char = sql_content[i]
        
        # Проверяем начало или конец $$ конструкции
        if sql_content[i:i+2] == '$$' and not in_dollar_quote:
            in_dollar_quote = True
            # Ищем тег после $$
            j = i + 2
            tag = ""
            while j < len(sql_content) and sql_content[j] not in (' ', '\n', '\t'):
                tag += sql_content[j]
                j += 1
            dollar_quote_tag = tag if tag else None
            current_command += '$$' + tag
            i = j
            continue
        
        elif sql_content[i:i+2] == '$$' and in_dollar_quote:
            # Проверяем, соответствует ли закрывающий тег
            if dollar_quote_tag:
                if sql_content[i+2:i+2+len(dollar_quote_tag)] == dollar_quote_tag:
                    current_command += '$$' + dollar_quote_tag
                    in_dollar_quote = False
                    dollar_quote_tag = None
                    i = i + 2 + len(dollar_quote_tag)
                    continue
            else:
                if sql_content[i+2] in (' ', '\n', '\t', ';'):
                    current_command += '$$'
                    in_dollar_quote = False
                    i += 2
                    continue
        
        current_command += char
        
        # Если не внутри $$ и встретили точку с запятой - завершаем команду
        if not in_dollar_quote and char == ';':
            commands.append(current_command.strip())
            current_command = ""
        
        i += 1
    
    # Если осталась недобавленная команда
    if current_command.strip():
        commands.append(current_command.strip())
    
    print(f"Найдено {len(commands)} команд для выполнения...")
    
    successful = 0
    for i, command in enumerate(commands, 1):
        if not command or command.isspace():
            continue
            
        try:
            # Пропускаем пустые команды и комментарии
            if command.strip().startswith('--'):
                continue
                
            cursor.execute(command)
            successful += 1
            
            if i % 5 == 0:
                print(f"  Выполнено {i}/{len(commands)} команд...")
                
        except Exception as e:
            # Пропускаем ошибки для существующих объектов
            if 'already exists' in str(e) or 'существует' in str(e):
                logger.info(f"Объект уже существует: {command[:50]}...")
                successful += 1
            else:
                logger.warning(f"Ошибка в команде {i}: {e}")
                logger.warning(f"Команда: {command[:100]}...")
                # Для некоторых ошибок продолжаем выполнение
                if 'не существует' in str(e) or 'does not exist' in str(e):
                    logger.warning("Пропускаем эту команду и продолжаем...")
                else:
                    # Более серьезные ошибки - прерываем выполнение
                    conn.rollback()
                    raise
    
    conn.commit()
    cursor.close()
    
    return successful, len(commands)

def init_database():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    print("=" * 60)
    print("СОЗДАНИЕ ТАБЛИЦ В БАЗЕ ДАННЫХ STATION_DB")
    print("=" * 60)
    print(f"Подключение: {db_config.host}:{db_config.port}")
    print(f"База данных: {db_config.database}")
    print(f"Пользователь: {db_config.user}")
    print("=" * 60)
    
    try:
        # Подключаемся к нашей базе данных
        logger.info(f"Подключение к БД '{db_config.database}'...")
        conn = psycopg2.connect(
            host=db_config.host,
            port=db_config.port,
            database=db_config.database,
            user=db_config.user,
            password=db_config.password,
            connect_timeout=10
        )
        
        # Выполняем SQL файл
        successful, total = execute_sql_file(conn, 'Station.sql')
        
        print(f"\n✅ Выполнено {successful}/{total} команд успешно")
        
        # Проверяем созданные таблицы
        cursor = conn.cursor()
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        
        print(f"\nСозданные таблицы ({len(tables)}):")
        for table in tables:
            print(f"  - {table[0]}")
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("✅ ТАБЛИЦЫ СОЗДАНЫ УСПЕШНО!")
        print("=" * 60)
        print("\nЗапустите приложение:")
        print("python main.py")
        
    except psycopg2.OperationalError as e:
        logger.error(f"❌ Ошибка подключения: {e}")
        print("\n🚨 БАЗА ДАННЫХ НЕ СОЗДАНА!")
        print("\nСначала создайте базу данных:")
        print("python create_station_db.py")
        print("\nИли выполните на виртуальной машине:")
        print("""
sudo -u postgres psql -c "CREATE DATABASE station_db;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE station_db TO postgres;"
        """)
        raise
        
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации БД: {e}")
        raise

if __name__ == '__main__':
    init_database()
