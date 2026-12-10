import urllib.request
import urllib.parse
import urllib.error
import json
import re
import asyncio
import datetime
import email.utils
import os

# === КОНФИГУРАЦИЯ ===
CONFIG_FILE = "config.json"
LOCAL_FILE = "local.txt"
BUFFER_FILE = "tmp_proxy.txt"  # Хранится в формате JSON, но с расширением .txt по вашему ТЗ
WORK_FILE = "work_proxy.txt"
GITHUB_RAW_URL = "https://raw.githubusercontent.com/SoliSpirit/mtproto/master/all_proxies.txt"
MAX_CONCURRENT_CHECKS = 50  # Ограничение одновременных проверок для стабильности
CHECK_TIMEOUT = 5.0         # Таймаут на подключение в секундах

def get_today_str():
    return datetime.date.today().strftime("%Y-%m-%d")

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {"data_last_upd": "1970-01-01"}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

def load_buffer():
    if os.path.exists(BUFFER_FILE):
        try:
            with open(BUFFER_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            print("⚠️ Файл буфера поврежден, начинаем с чистого листа.")
    return {}

def save_buffer(buffer):
    with open(BUFFER_FILE, "w", encoding="utf-8") as f:
        json.dump(buffer, f, indent=2, ensure_ascii=False)

def check_github_update():
    """Проверяет дату обновления файла на GitHub через HEAD-запрос."""
    print("🔍 Проверка обновлений на GitHub...")
    try:
        req = urllib.request.Request(GITHUB_RAW_URL, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as response:
            last_modified = response.headers.get("Last-Modified")
            if last_modified:
                # Парсим дату формата "Wed, 21 Oct 2015 07:28:00 GMT"
                dt = email.utils.parsedate_to_datetime(last_modified)
                file_date_str = dt.strftime("%Y-%m-%d")
                print(f"   Дата файла на GitHub: {file_date_str}")
                return file_date_str
    except urllib.error.URLError as e:
        print(f"❌ Ошибка сети при проверке GitHub: {e}")
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
    return None

def download_proxies():
    """Скачивает актуальный список прокси в local.txt."""
    print("⬇️ Загрузка актуального списка прокси...")
    try:
        with urllib.request.urlopen(GITHUB_RAW_URL, timeout=15) as response:
            content = response.read().decode("utf-8")
            with open(LOCAL_FILE, "w", encoding="utf-8") as f:
                f.write(content)
        print("✅ Файл local.txt успешно обновлен.")
        return True
    except Exception as e:
        print(f"❌ Ошибка при загрузке файла: {e}")
        return False

def extract_proxies_from_file(filepath):
    """Извлекает все валидные ссылки MTProto из файла с помощью Regex."""
    if not os.path.exists(filepath):
        return []
    
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Ищем все подстроки, начинающиеся с https://t.me/proxy? и до первого пробельного символа
    proxies = re.findall(r'https://t\.me/proxy\?[^\s]+', content)
    # Удаляем дубликаты, сохраняя порядок (опционально, но полезно)
    return list(dict.fromkeys(proxies))

async def check_proxy_async(proxy_url, semaphore):
    """Асинхронная проверка доступности прокси на уровне TCP-соединения."""
    async with semaphore:
        parsed = urllib.parse.urlparse(proxy_url)
        params = urllib.parse.parse_qs(parsed.query)
        server = params.get('server', [None])[0]
        port_str = params.get('port', [None])[0]
        
        if not server or not port_str:
            return False
            
        try:
            port = int(port_str)
            # asyncio.open_connection - асинхронный аналог socket.connect
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(server, port),
                timeout=CHECK_TIMEOUT
            )
            # Если соединение установлено, сразу закрываем его
            writer.close()
            await writer.wait_closed()
            return True
        except (asyncio.TimeoutError, ConnectionRefusedError, OSError, ValueError):
            return False
        except Exception:
            return False

async def main():
    print("="*50)
    print("🚀 Запуск ProxyT Checker")
    print("="*50)
    
    today_str = get_today_str()
    config = load_config()
    
    # ШАГ 1: Проверка и обновление с GitHub
    github_date = check_github_update()
    if github_date and github_date > config["data_last_upd"]:
        print(f"🔄 Найдено обновление! ({github_date} > {config['data_last_upd']})")
        if download_proxies():
            config["data_last_upd"] = github_date
            save_config(config)
    else:
        print("✅ Список прокси актуален, скачивание не требуется.")
        # Если файла local.txt нет, но GitHub говорит, что обновлений нет (странный кейс), 
        # попробуем скачать его принудительно, либо используем существующий.
        if not os.path.exists(LOCAL_FILE):
            print("⚠️ Файл local.txt отсутствует, принудительная загрузка...")
            download_proxies()

    # ШАГ 2: Сбор прокси из local.txt
    print(f"📂 Чтение прокси из {LOCAL_FILE}...")
    new_proxies = extract_proxies_from_file(LOCAL_FILE)
    print(f"   Найдено уникальных ссылок: {len(new_proxies)}")

    # ШАГ 3 и 4: Логика буферной зоны (tmp_proxy.txt)
    print("⚙️ Обработка буферной зоны...")
    buffer = load_buffer()
    today_date = datetime.date.today()
    
    # 3.1. Фильтрация: удаляем записи старше 7 дней
    valid_buffer = {}
    expired_count = 0
    for url, date_str in buffer.items():
        try:
            last_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
            if (today_date - last_date).days <= 7:
                valid_buffer[url] = date_str
            else:
                expired_count += 1
        except ValueError:
            continue # Игнорируем некорректные даты
            
    if expired_count > 0:
        print(f"   🗑️ Удалено из буфера устаревших (>7 дней) записей: {expired_count}")

    # 3.2. Добавление новых прокси, которых еще нет в буфере
    added_count = 0
    for url in new_proxies:
        if url not in valid_buffer:
            valid_buffer[url] = today_str # Временная дата, обновится при успехе
            added_count += 1
            
    if added_count > 0:
        print(f"   ➕ Добавлено новых прокси в буфер: {added_count}")

    # ШАГ 4: Асинхронный чекап всего валидного буфера
    print(f"🔍 Начало асинхронной проверки {len(valid_buffer)} прокси...")
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_CHECKS)
    
    tasks = [check_proxy_async(url, semaphore) for url in valid_buffer.keys()]
    results = await asyncio.gather(*tasks)
    
    working_proxies = []
    updated_buffer = {}
    success_count = 0
    
    for url, is_working in zip(valid_buffer.keys(), results):
        if is_working:
            working_proxies.append(url)
            updated_buffer[url] = today_str # Обновляем дату последнего успеха
            success_count += 1
        else:
            # Оставляем в буфере со старой датой, чтобы дать ему шанс в следующие 7 дней
            updated_buffer[url] = valid_buffer[url]

    print(f"✅ Проверка завершена. Рабочих прокси: {success_count} из {len(valid_buffer)}")

    # ШАГ 5: Сохранение результатов
    save_buffer(updated_buffer)
    print(f"💾 Буфер сохранен в {BUFFER_FILE}")
    
    with open(WORK_FILE, "w", encoding="utf-8") as f:
        for url in working_proxies:
            f.write(url + "\n")
    print(f"💾 Список рабочих прокси сохранен в {WORK_FILE}")
    print("="*50)
    print("🎉 Готово!")

if __name__ == "__main__":
    # Для Windows, чтобы избежать ошибки NotImplementedError при использовании asyncio
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(main())