# Агент для CRM агентства нерухомості

AI-агент для роботи з CRM агентства нерухомості через запити природною мовою.

Агент підключається до REST API CRM і може виконувати багатокрокові сценарії:

1. шукати наявного клієнта;
2. створювати клієнта, якщо дубліката немає;
3. знаходити доступний об’єкт нерухомості;
4. створювати звернення;
5. знаходити рієлтора;
6. планувати перегляд нерухомості;
7. читати створені записи з CRM;
8. повертати підсумок виконаних операцій.

Для роботи з мовною моделлю агент використовує OpenAI Agents SDK та модель, доступну через OpenRouter.

---

## Можливості

- робота з CRM через природну мову;
- багатокрокове виконання завдань;
- авторизація в CRM;
- перевірка клієнтів на дублікати;
- пошук доступної нерухомості;
- пошук рієлторів;
- створення та читання звернень;
- створення та читання переглядів;
- послідовне передавання ID між tools;
- підтримка ISO 8601 для дати й часу;
- allowlist дозволених tools;
- обмеження максимальної кількості викликів;
- timeout для HTTP-запитів;
- журналювання виконання у форматі JSONL;
- обробка помилок CRM і tools.

---

## Tools агента

### `search_clients`

Шукає клієнта за номером телефону.

### `create_client`

Створює нового клієнта в CRM.

Перед створенням клієнта агент викликає `search_clients`, щоб уникнути дублювання записів.

### `search_available_properties`

Шукає доступний об’єкт нерухомості за такими параметрами:

- місто;
- вулиця;
- номер будинку;
- тип нерухомості;
- тип оголошення.

Підтримувані типи нерухомості:

- `apartment`
- `house`
- `office`
- `commercial`

Підтримувані типи оголошення:

- `sale`
- `rent`

### `search_realtors`

Шукає рієлтора за ім’ям, прізвищем або повним ім’ям.

### `create_inquiry`

Створює звернення клієнта щодо обраного об’єкта нерухомості.

Підтримувані типи звернень:

- `question`
- `sale`
- `rent`
- `viewing_request`

### `get_inquiry`

Читає звернення за його ID.

### `create_viewing`

Створює перегляд нерухомості та призначає відповідального рієлтора.

Значення `scheduled_at` повинно бути передане у форматі ISO 8601 з часовим поясом.

Приклад:

```text
2026-07-28T15:00:00+03:00
```

CRM може зберегти та повернути цей час у UTC:

```text
2026-07-28T12:00:00Z
```

### `get_viewing`

Читає перегляд за його ID.

---

## Приклад повного workflow

```text
search_clients
create_client
search_available_properties
create_inquiry
get_inquiry
search_realtors
create_viewing
get_viewing
```

Якщо клієнт уже існує, агент пропускає `create_client` і використовує ID наявного клієнта.

Для залежних операцій агент використовує ID, фактично повернені CRM:

- `client_id` — із `search_clients` або `create_client`;
- `property_id` — із `search_available_properties`;
- `inquiry_id` — із `create_inquiry`;
- `realtor_id` — із `search_realtors`;
- `viewing_id` — із `create_viewing`.

---

## Guardrails

### Allowlist tools

Агент може викликати лише tools, які явно додані до списку дозволених.

### Максимальна кількість викликів

Кількість викликів tools в одному запуску обмежена, щоб уникнути неконтрольованого виконання.

### Timeout

HTTP-запити до CRM мають фіксований timeout. Якщо CRM не відповідає вчасно, агент повертає зрозумілу помилку.

### Послідовне виконання

Залежні операції виконуються послідовно.

Наприклад, агент повинен успішно створити звернення та отримати його ID, перш ніж створювати перегляд.

### Обробка помилок

Якщо tool завершується помилкою, агент не повинен виконувати операції, які залежать від його результату.

---

## Trace виконання

Кожен виклик tool записується у файл:

```text
logs/trace.jsonl
```

Приклад запису:

```json
{
  "timestamp": "2026-07-24T21:28:18.401564+00:00",
  "step": 1,
  "tool": "search_clients",
  "arguments": {
    "phone": 380503333333
  },
  "status": "success",
  "http_status": 200,
  "duration_ms": 323.82,
  "result": {
    "items": []
  },
  "error": null
}
```

Trace дозволяє перевірити:

- порядок викликів tools;
- аргументи кожного виклику;
- відповіді CRM;
- HTTP-статуси;
- тривалість виконання;
- помилки.

Паролі, access token і OpenRouter API key не повинні записуватися у trace.

---

## Структура файлів агента

```text
agent/
├── __init__.py
├── config.py
├── crm_client.py
├── main.py
├── tool_runtime.py
├── tools.py
├── tracing.py
└── README.md
```

### `config.py`

Завантажує конфігурацію агента та CRM зі змінних середовища.

### `crm_client.py`

Відповідає за:

- вхід у CRM;
- bearer-token авторизацію;
- GET-запити;
- POST-запити;
- timeout;
- обробку HTTP-помилок.

### `tools.py`

Містить tools, доступні мовній моделі.

### `tool_runtime.py`

Містить guardrails і обгортку для tracing.

### `tracing.py`

Записує структуровані JSONL-логи.

### `main.py`

Налаштовує модель, створює агента, приймає CLI-запит, запускає workflow і виводить фінальну відповідь.

---

## Змінні середовища

Створи файл `.env` у корені проєкту:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=your_openrouter_model

CRM_API_URL=http://127.0.0.1:8000
CRM_API_EMAIL=your_crm_user_email
CRM_API_PASSWORD=your_crm_user_password
```

Файл `.env` не можна додавати до Git.

Приклад `.env.example`:

```env
OPENROUTER_API_KEY=
OPENROUTER_MODEL=

CRM_API_URL=http://127.0.0.1:8000
CRM_API_EMAIL=
CRM_API_PASSWORD=
```

---

## Перед запуском

Перед запуском агента потрібно:

1. створити й активувати Python virtual environment;
2. встановити залежності;
3. запустити PostgreSQL;
4. запустити CRM API;
5. переконатися, що CRM містить seed-дані;
6. налаштувати змінні середовища.

Агент не працюватиме, якщо CRM API не запущено.

---

## Запуск агента

Команди потрібно виконувати з кореня проєкту:

```powershell
cd C:\teamvoy_bootcamp\week_3\ai-native-realtor-crm
```

Активація virtual environment:

```powershell
.venv\Scripts\Activate.ps1
```

Запуск:

```powershell
python -m agent.main "Your request"
```

Команду не потрібно запускати з папки `agent`. Її слід виконувати з кореня проєкту.

---

## Приклад 1: повний CRM workflow

```powershell
python -m agent.main "Create a new client named Marko Petrenko with the phone number 380503333333. First, check whether a client with this phone number already exists and do not create a duplicate. Find the available apartment for sale in Lviv at 25 Shevchenka Street. Create an inquiry from this client asking to clarify the sale terms. Read the created inquiry from the CRM. Find realtor Oleh Boiko. Schedule a viewing for the created inquiry on July 28, 2026 at 3:00 PM local Ukraine time. Add the note: Please contact the client one hour before the viewing. Read the created viewing from the CRM and provide a detailed summary of the completed operations."
```

Очікувана послідовність:

```text
search_clients
create_client
search_available_properties
create_inquiry
get_inquiry
search_realtors
create_viewing
get_viewing
```

---

## Приклад 2: читання наявних записів

```powershell
python -m agent.main "Read inquiry with ID 4 and viewing with ID 4. Show their current details."
```

Очікувана послідовність:

```text
get_inquiry
get_viewing
```

---

## Приклад результату

```text
Client ID: 4
Property ID: 1
Inquiry ID: 4
Realtor ID: 3
Viewing ID: 4
Viewing status: scheduled
```

Локальний час:

```text
2026-07-28T15:00:00+03:00
```

може бути повернений CRM у форматі UTC:

```text
2026-07-28T12:00:00Z
```

Обидва значення позначають той самий момент часу.

Після створення перегляду статус пов’язаного звернення може автоматично змінитися з:

```text
new
```

на:

```text
viewing_scheduled
```

---

## Обробка помилок

Приклад помилки CRM:

```text
CRM returned 422:
scheduled_at must include timezone information
```

### CRM не запущено

Запусти CRM API перед запуском агента.

### Помилка авторизації

Перевір:

```env
CRM_API_EMAIL
CRM_API_PASSWORD
```

### Відсутній часовий пояс

Правильно:

```text
2026-07-28T15:00:00+03:00
```

Неправильно:

```text
2026-07-28T15:00:00
```

### `ModuleNotFoundError`

Запускай команду з кореня проєкту, а не з папки `agent`.

