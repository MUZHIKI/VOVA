# test_simple.py - тестовый скрипт в папке проекта
print("Тест из папки проекта...")
print()

try:
    import psycopg2
    print(f"✅ psycopg2 версия: {psycopg2.__version__}")
except Exception as e:
    print(f"❌ psycopg2 ошибка: {e}")

try:
    import PyQt6
    print(f"✅ PyQt6 версия: {PyQt6.QtCore.PYQT_VERSION_STR}")
except Exception as e:
    print(f"❌ PyQt6 ошибка: {e}")