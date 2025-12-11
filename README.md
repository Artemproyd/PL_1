Консольная утилита для сжатия и распаковки файлов и директорий с поддержкой алгоритмов **zstd** и **bz2**.

## Требования

- Python 3.14+
- Стандартная библиотека Python

## Использование

### Базовый синтаксис

**Windows (Python 3.14):**
```bash
py -3.14 archive_tool.py <команда> <источник> <назначение> [опции]
```

### Команды

- `archive` - создание архива
- `extract` - распаковка архива

### Опции

- `-b` - показать время выполнения
- `-l LEVEL` - уровень сжатия (только для archive)
  - zstd: 1-22 (по умолчанию 3)
  - bz2: 1-9 (по умолчанию 9)

## Примеры

### Архивация файла

```bash
py -3.14 archive_tool.py archive document.txt archive.bz2
```

```bash
py -3.14 archive_tool.py archive photo.jpg compressed.zst -b
```

```bash
py -3.14 archive_tool.py archive data.csv backup.bz2 -l 5 -b
```

### Архивация директории

```bash
py -3.14 archive_tool.py archive my_folder/ archive.zst
```

```bash
py -3.14 archive_tool.py archive project/ backup.bz2 -l 9 -b
```

### Распаковка архива

```bash
py -3.14 archive_tool.py extract archive.zst ./
```

```bash
py -3.14 archive_tool.py extract backup.bz2 extracted_data/
```

```bash
py -3.14 archive_tool.py extract archive.zst output/ -b
```

```bash
py -3.14 archive_tool.py extract compressed.bz2 restored_file.txt -b
```

## Особенности

1. **Автоматическое определение формата** - тип сжатия определяется по расширению файла (.zst или .bz2)
2. **Обработка директорий** - автоматическая упаковка в tar перед сжатием
3. **Прогресс-индикатор** - визуальное отображение процесса работы
4. **Режим benchmark** - точное измерение времени выполнения
5. **Статистика сжатия** - показывает размеры и степень сжатия

## Форматы архивов

### .zst (Zstandard)
- Быстрое сжатие и распаковка
- Хорошее соотношение скорости и степени сжатия
- Рекомендуется для частых операций

### .bz2 (Bzip2)
- Более высокая степень сжатия
- Медленнее чем zstd
- Рекомендуется для долгосрочного хранения

## Демонстрация

### 1. Архивация файла с benchmark

```bash
py -3.14 archive_tool.py archive test_file.txt archive.bz2 -b
```

Вывод:
```
Archive created: archive.bz2
Original size: 1.25 MB
Archive size: 456.78 KB
Compression ratio: 63.5%
Время: 0.234 сек
```

### 2. Распаковка файла с benchmark

```bash
py -3.14 archive_tool.py extract archive.bz2 restored.txt -b
```

Вывод:
```
Extracted to: restored.txt
Archive size: 456.78 KB
Время: 0.156 сек
```

### 3. Архивация директории с benchmark

```bash
py -3.14 archive_tool.py archive test_directory/ directory.zst -b
```

Вывод:
```
Creating tar archive from: test_directory/
Archive created: directory.zst
Original size: 5.67 MB
Archive size: 2.34 MB
Compression ratio: 58.7%
Время: 0.567 сек
```

### 4. Распаковка директории с benchmark

```bash
py -3.14 archive_tool.py extract directory.zst extracted/ -b
```

Вывод:
```
Unpacking tar archive to: extracted/
Extracted to: extracted/
Archive size: 2.34 MB
Время: 0.345 сек
```


