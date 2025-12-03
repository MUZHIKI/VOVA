"""
Скрипт для настройки проброса портов в VirtualBox
"""
import subprocess
import json
import os
import sys

def get_vm_info():
    """Получение информации о виртуальных машинах"""
    try:
        # Используем VBoxManage для получения списка VM
        result = subprocess.run(
            ['VBoxManage', 'list', 'vms', '--long'],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        if result.returncode != 0:
            print("❌ VBoxManage не найден. Убедитесь, что VirtualBox установлен и добавлен в PATH")
            return None
        
        vms = []
        lines = result.stdout.split('\n')
        current_vm = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('Name:'):
                if current_vm:
                    vms.append(current_vm)
                current_vm = {'name': line.replace('Name:', '').strip()}
            elif line.startswith('UUID:'):
                current_vm['uuid'] = line.replace('UUID:', '').strip()
            elif line.startswith('Guest OS:'):
                current_vm['os'] = line.replace('Guest OS:', '').strip()
        
        if current_vm:
            vms.append(current_vm)
        
        return vms
        
    except FileNotFoundError:
        print("❌ VirtualBox не установлен или VBoxManage не в PATH")
        return None

def check_port_forwarding(vm_name):
    """Проверка текущих пробросов портов для VM"""
    try:
        result = subprocess.run(
            ['VBoxManage', 'showvminfo', vm_name, '--machinereadable'],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        # Ищем настройки сетевого адаптера
        for line in result.stdout.split('\n'):
            if 'Forwarding' in line:
                print(f"  {line}")
        
        return True
    except Exception as e:
        print(f"❌ Ошибка проверки проброса портов: {e}")
        return False

def setup_port_forwarding(vm_name, vm_uuid=None):
    """
    Настройка проброса портов для PostgreSQL
    
    Правило:
    Хост: 127.0.0.1:5433 → Гость: 127.0.0.1:5432
    """
    
    print(f"\n🔧 Настройка проброса портов для VM: {vm_name}")
    
    # Проверяем, существует ли уже проброс портов
    try:
        result = subprocess.run(
            ['VBoxManage', 'showvminfo', vm_name],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        if '5433' in result.stdout:
            print("✅ Проброс портов для PostgreSQL уже настроен")
            return True
    except:
        pass
    
    # Настраиваем проброс портов
    try:
        # Останавливаем VM если она запущена
        print("Остановка VM...")
        subprocess.run(['VBoxManage', 'controlvm', vm_name, 'poweroff'], 
                      capture_output=True)
        
        # Добавляем правило проброса портов
        command = [
            'VBoxManage', 'modifyvm', vm_name,
            '--natpf1', 'postgres,tcp,127.0.0.1,5433,,5432'
        ]
        
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Проброс портов успешно настроен!")
            print("   Хост: 127.0.0.1:5433 → Гость: 127.0.0.1:5432")
            return True
        else:
            print(f"❌ Ошибка настройки проброса портов: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def main():
    print("=" * 60)
    print("VirtualBox Port Forwarding Setup for PostgreSQL")
    print("=" * 60)
    
    # Получаем список VM
    vms = get_vm_info()
    
    if not vms:
        print("\nНе найдено виртуальных машин.")
        print("Создайте виртуальную машину с Xubuntu и установите PostgreSQL.")
        return
    
    print(f"\nНайдено виртуальных машин: {len(vms)}")
    for i, vm in enumerate(vms, 1):
        print(f"{i}. {vm.get('name')} ({vm.get('os', 'Unknown OS')})")
    
    # Выбираем VM
    try:
        choice = int(input("\nВыберите VM для настройки (номер): "))
        if 1 <= choice <= len(vms):
            selected_vm = vms[choice-1]
            
            print(f"\nВыбрана VM: {selected_vm['name']}")
            
            # Настраиваем проброс портов
            setup_port_forwarding(selected_vm['name'], selected_vm.get('uuid'))
            
            print("\n📋 Инструкция по дальнейшей настройке:")
            print("1. Запустите виртуальную машину")
            print("2. На виртуальной машине установите PostgreSQL:")
            print("   sudo apt update && sudo apt install postgresql postgresql-contrib")
            print("3. Настройте пользователя БД:")
            print("   sudo -u postgres psql")
            print("   CREATE DATABASE railway;")
            print("   CREATE USER postgres WITH PASSWORD 'password';")
            print("4. Запустите приложение:")
            print("   python init_database.py")
            print("   python main.py")
            
        else:
            print("❌ Неверный выбор")
    except ValueError:
        print("❌ Введите номер VM")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()