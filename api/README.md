# Real Estate CRM API

Документація REST API для вебсервісу управління рієлторською компанією (Real Estate CRM).

---

## 📋 Зміст

1. [Опис проєкту](#-опис-проєкту)
2. [Технологічний стек](#-технологічний-стек)
3. [Архітектура та структура папки `api`](#-архітектура-та-структура-папки-api)
4. [Ролі користувачів та матриця доступів](#-ролі-користувачів-та-матриця-доступів)
5. [Сутності та перелічувані типи (Enums)](#-сутності-та-перелічувані-типи-enums)
6. [Документація REST API ендпоїнтів](#-документація-rest-api-ендпоїнтів)
   - [Перевірка стану (Health Checks)](#1-перевірка-стану-health-checks)
   - [Автентифікація (Auth)](#2-автентифікація-auth)
   - [Управління користувачами (Users)](#3-управління-користувачами-users)
   - [Профілі користувачів (User Details)](#4-профілі-користувачів-user-details)
   - [Довідник персоналу (Staff)](#5-довідник-персоналу-staff)
   - [Клієнти (Clients)](#6-клієнти-clients)
   - [Нерухомість (Properties)](#7-нерухомість-properties)
   - [Звернення клієнтів (Inquiries)](#8-звернення-клієнтів-inquiries)
   - [Перегляди об'єктів (Viewings)](#9-перегляди-обєктів-viewings)
7. [Як запустити проєкт](#-як-запустити-проєкт)
8. [Тестування](#-тестування)

---

## 🏢 Опис проєкту

**Real Estate CRM API** — це серверний RESTful API сервіс для автоматизації бізнес-процесів рієлторського агентства. Сервіс дозволяє:
- Вести облік працівників компанії із розмежуванням ролей (`admin`, `manager`, `realtor`).
- Керувати каталогом об'єктів нерухомості (квартири, будинки, офіси, комерційні приміщення) для продажу та оренди.
- Вести базу даних клієнтів.
- Обробляти звернення клієнтів щодо об'єктів нерухомості.
- Планувати та проводити перегляди об'єктів нерухомості рієлторами з запобіганням розкладовим конфліктам.

---

## 🛠 Технологічний стек

- **Мова програмування**: Python 3.12+
- **Фреймворк**: FastAPI
- **База даних**: PostgreSQL 17
- **ORM**: SQLAlchemy 2.0 (з синхронними сесіями)
- **Міграції бази даних**: Alembic
- **Валідація та схеми**: Pydantic v2 / Pydantic Settings
- **Автентифікація**: JWT (JSON Web Tokens) Bearer Auth & `pwdlib` (`argon2`) для хешування паролів
- **Контейнеризація**: Docker / Docker Compose
- **Тестування**: Pytest

---

## 📁 Архітектура та структура папки `api`

Папка `api` містить основний вихідний код бекенд-додатка, міграції та тести:

```text
api/
├── alembic/              # Скрипти міграцій Alembic
│   ├── versions/         # Файли конкретних міграцій БД
│   ├── env.py            # Налаштування середовища Alembic
│   └── script.py.mako    # Шаблон для нових міграцій
├── alembic.ini           # Конфігурація Alembic
├── app/                  # Основний пакет додатка FastAPI
│   ├── core/             # Конфігурація, безпека та FastAPI dependencies
│   │   ├── config.py     # Зчитування змінних середовища (.env)
│   │   ├── security.py   # Хешування паролів та робота з JWT токенами
│   │   └── dependencies.py # Залежності автентифікації та перевірки ролей
│   ├── db/               # Підключення до БД та SQLAlchemy session manager
│   │   ├── database.py   # Створення engine та sessionmaker
│   │   └── dependencies.py # get_db dependency для FastAPI
│   ├── models/           # SQLAlchemy моделі баз даних
│   │   ├── enums.py      # Перелічувані типи (UserRole, PropertyStatus тощо)
│   │   ├── user.py       # Модель користувача CRM
│   │   ├── user_details.py # Персональні дані працівника
│   │   ├── client.py     # Модель клієнта
│   │   ├── property.py   # Модель об'єкта нерухомості
│   │   ├── inquiry.py    # Модель звернення клієнта
│   │   └── viewing.py    # Модель перегляду об'єкта
│   ├── repositories/     # Шаблон Repository для роботи з БД (за наявності)
│   ├── routers/          # Маршрути (FastAPI Endpoints)
│   │   ├── auth.py       # POST /auth/login
│   │   ├── users.py      # CRUD /users
│   │   ├── user_details.py # CRUD /users/{id}/details
│   │   ├── staff.py      # GET /staff/realtors, /staff/managers
│   │   ├── clients.py    # CRUD /clients
│   │   ├── properties.py # CRUD /properties
│   │   ├── inquiries.py  # CRUD /inquiries
│   │   └── viewings.py   # CRUD /viewings
│   ├── schemas/          # Pydantic моделі запитів та відповідей
│   ├── services/         # Бізнес-логіка додатка
│   └── main.py           # Точка входу FastAPI додатка (ініціалізація та маршрутизація)
└── tests/                # Модульні та інтеграційні тести (Pytest)
```

---

## 🔑 Ролі користувачів та матриця доступів

У системі визначено три основні ролі працівників:

1. 👑 **`admin` (Адміністратор)**:
   - Повний контроль над системними обліковими записами користувачів (`users`) та їхніми деталями (`user_details`).
   - Повний контроль над каталогом нерухомості (`properties`: створення, оновлення).
   - Перегляд довідників працівників (`staff`).

2. 💼 **`manager` (Менеджер)**:
   - Створення та редагування клієнтів (`clients`).
   - Створення та оновлення звернень клієнтів (`inquiries`).
   - Призначення та планування переглядів об'єктів (`viewings`).
   - Перегляд об'єктів нерухомості та довідника працівників (`realtors` / `managers`).

3. 🔑 **`realtor` (Рієлтор)**:
   - Перегляд **тільки доступних** (`available`) об'єктів нерухомості.
   - Перегляд та оновлення **власних призначених** переглядів (`viewings`).
   - Перегляд звернень та даних клієнтів, які пов'язані з його переглядами.
   - Перегляд довідника менеджерів (`staff/managers`).

### Матриця прав доступу за ролями

| Модуль / Дія | Endpoint | Admin | Manager | Realtor |
|---|---|:---:|:---:|:---:|
| **Auth** | `POST /auth/login` | 🌐 Публічний | 🌐 Публічний | 🌐 Публічний |
| **Profile** | `GET /users/me` | ✅ | ✅ | ✅ |
| **Users** | `GET, POST, PATCH /users` | ✅ | ❌ | ❌ |
| **User Details** | `POST, PATCH /users/{id}/details` | ✅ | ❌ | ❌ |
| | `GET /users/{id}/details` | ✅ | ❌ | ✅ (Тільки свій) |
| **Staff** | `GET /staff/realtors` | ✅ | ✅ | ❌ |
| | `GET /staff/managers` | ✅ | ✅ | ✅ |
| **Clients** | `POST, GET, PATCH /clients` | ❌ | ✅ | ❌ |
| | `GET /clients/{id}` | ❌ | ✅ | ⚠️ Тільки пов'язані клієнти |
| **Properties** | `POST, PATCH /properties` | ✅ | ❌ | ❌ |
| | `GET /properties` & `/{id}` | ✅ (Всі) | ✅ (Всі) | ⚠️ Тільки `available` |
| **Inquiries** | `POST, PATCH /inquiries` | ❌ | ✅ | ❌ |
| | `GET /inquiries` & `/{id}` | ❌ | ✅ (Всі) | ⚠️ Тільки пов'язані з переглядами |
| **Viewings** | `POST /viewings` | ❌ | ✅ | ❌ |
| | `GET /viewings` & `/{id}` | ❌ | ✅ (Всі) | ⚠️ Тільки власні перегляди |
| | `PATCH /viewings/{id}` | ❌ | ✅ | ⚠️ Обмежене оновлення своїх |

---

## 📊 Сутності та перелічувані типи (Enums)

### Значення Enums (`app/models/enums.py`):
- **`UserRole`**: `admin`, `manager`, `realtor`
- **`UserStatus`**: `active`, `inactive`
- **`ClientStatus`**: `active`, `inactive`
- **`PropertyType`**: `apartment`, `house`, `office`, `commercial`
- **`ListingType`**: `sale`, `rent`
- **`PropertyStatus`**: `available`, `reserved`, `sold`, `rented`, `inactive`
- **`InquiryType`**: `question`, `sale`, `rent`, `viewing_request`
- **`InquiryStatus`**: `new`, `in_progress`, `viewing_scheduled`, `closed`, `cancelled`
- **`ViewingStatus`**: `scheduled`, `completed`, `cancelled`, `no_show`

---

## 🌐 Документація REST API ендпоїнтів

Усі запити (окрім `/health` та `/auth/login`) вимагають заголовок автентифікації:
`Authorization: Bearer <your_jwt_access_token>`

---

### 1. Перевірка стану (Health Checks)

#### `GET /health`
* **Опис**: Перевірка працездатності HTTP сервера.
* **Авторизація**: Не потрібна (Публічний).
* **Успішна відповідь (200 OK)**:
  ```json
  {
    "status": "ok"
  }
  ```

#### `GET /health/db`
* **Опис**: Перевірка підключення до бази даних PostgreSQL.
* **Авторизація**: Не потрібна (Публічний).
* **Успішна відповідь (200 OK)**:
  ```json
  {
    "status": "ok",
    "database": "connected"
  }
  ```

---

### 2. Автентифікація (Auth)

#### `POST /auth/login`
* **Опис**: Аутентифікація користувача за email та паролем. Повертає JWT токен доступу.
* **Авторизація**: Публічна.
* **Тіло запиту**:
  ```json
  {
    "email": "user@example.com",
    "password": "securepassword"
  }
  ```
* **Успішна відповідь (200 OK)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer"
  }
  ```
* **Помилки**: `401 Unauthorized` (неверный email/пароль), `403 Forbidden` (неактивний акаунт).

---

### 3. Управління користувачами (Users)

#### `POST /users`
* **Опис**: Створення нового користувача CRM.
* **Доступ**: 👑 `admin`
* **Тіло запиту**:
  ```json
  {
    "email": "realtor1@crm.com",
    "password": "Password123!",
    "role": "realtor",
    "status": "active"
  }
  ```
* **Успішна відповідь (201 Created)**: Об'єкт `UserResponse`.

#### `GET /users/me`
* **Опис**: Отримання профілю поточного автентифікованого користувача.
* **Доступ**: Будь-який активний користувач.
* **Успішна відповідь (200 OK)**: Об'єкт `UserResponse`.

#### `GET /users`
* **Опис**: Отримання списку всіх користувачів із пагінацією та фільтрами.
* **Доступ**: 👑 `admin`
* **Query параметри**:
  - `page` (int, default: 1)
  - `limit` (int, default: 20, max: 100)
  - `role` (`admin` | `manager` | `realtor`)
  - `status` (`active` | `inactive`)
  - `email` (string)
* **Успішна відповідь (200 OK)**: Список користувачів з об'єктом пагінації.

#### `GET /users/{user_id}`
* **Опис**: Отримання даних користувача за ID.
* **Доступ**: 👑 `admin`

#### `PATCH /users/{user_id}`
* **Опис**: Часткове оновлення даних користувача (email, password, role, status).
* **Доступ**: 👑 `admin`

---

### 4. Профілі користувачів (User Details)

#### `POST /users/{user_id}/details`
* **Опис**: Створення персональних даних для працівника (ім'я, прізвище, телефон).
* **Доступ**: 👑 `admin`
* **Тіло запиту**:
  ```json
  {
    "first_name": "Іван",
    "last_name": "Франко",
    "phone": 380671234567
  }
  ```

#### `GET /users/{user_id}/details`
* **Опис**: Перегляд персональних даних користувача.
* **Доступ**: 👑 `admin` або власник профілю (`current_user.id == user_id`).

#### `PATCH /users/{user_id}/details`
* **Опис**: Оновлення персональних даних користувача.
* **Доступ**: 👑 `admin`

---

### 5. Довідник персоналу (Staff)

#### `GET /staff/realtors`
* **Опис**: Отримання списку активних рієлторів (для вибору під час призначення перегляду).
* **Доступ**: 👑 `admin`, 💼 `manager`
* **Query параметри**: `page`, `limit`, `search` (пошук за ім'ям/прізвищем).

#### `GET /staff/realtors/{realtor_id}`
* **Опис**: Отримання деталей конкретного активного рієлтора.
* **Доступ**: 👑 `admin`, 💼 `manager`

#### `GET /staff/managers`
* **Опис**: Отримання списку активних менеджерів.
* **Доступ**: 👑 `admin`, 💼 `manager`, 🔑 `realtor`
* **Query параметри**: `page`, `limit`, `search`

#### `GET /staff/managers/{manager_id}`
* **Опис**: Отримання деталей конкретного активного менеджера.
* **Доступ**: 👑 `admin`, 💼 `manager`, 🔑 `realtor`

---

### 6. Клієнти (Clients)

#### `POST /clients`
* **Опис**: Реєстрація нового клієнта.
* **Доступ**: 💼 `manager`
* **Тіло запиту**:
  ```json
  {
    "first_name": "Олена",
    "last_name": "Коваленко",
    "phone": 380509876543,
    "email": "olena@example.com",
    "notes": "Шукає двокімнатну квартиру в центрі",
    "status": "active"
  }
  ```

#### `GET /clients`
* **Опис**: Списки клієнтів з фільтрацією та пошуком.
* **Доступ**: 💼 `manager`
* **Query параметри**: `page`, `limit`, `search` (пошук по ім'ю, прізвищу, email, телефону), `status`.

#### `GET /clients/{client_id}`
* **Опис**: Перегляд деталей клієнта.
* **Доступ**: 💼 `manager` (всі клієнти), 🔑 `realtor` (лише якщо є пов'язані перегляди із цим клієнтом).

#### `PATCH /clients/{client_id}`
* **Опис**: Оновлення даних клієнта.
* **Доступ**: 💼 `manager`

---

### 7. Нерухомість (Properties)

#### `POST /properties`
* **Опис**: Додавання нового об'єкта нерухомості в каталог.
* **Доступ**: 👑 `admin`
* **Тіло запиту**:
  ```json
  {
    "title": "Затишна 2-кімнатна квартира в центрі",
    "property_type": "apartment",
    "listing_type": "sale",
    "city": "Київ",
    "street": "вул. Хрещатик",
    "building_number": "25",
    "apartment_number": "12",
    "price": 120000.00,
    "area": 68.5,
    "rooms": 2,
    "status": "available",
    "description": "Чудовий стан, євроремонт, мебльована."
  }
  ```

#### `GET /properties`
* **Опис**: Отримання списку нерухомості з розширеними фільтрами.
* **Доступ**: 👑 `admin` (всі), 💼 `manager` (всі), 🔑 `realtor` (автоматично бачить тільки об'єкти зі статусом `available`).
* **Query параметри**:
  - `page`, `limit`, `search`
  - `property_type` (`apartment`, `house`, `office`, `commercial`)
  - `listing_type` (`sale`, `rent`)
  - `city`
  - `status` (`available`, `reserved`, `sold`, `rented`, `inactive`)
  - `min_price`, `max_price`
  - `min_area`, `max_area`
  - `rooms`

#### `GET /properties/{property_id}`
* **Опис**: Детальна інформація про об'єкт нерухомості.
* **Доступ**: 👑 `admin`, 💼 `manager`, 🔑 `realtor` (тільки якщо `status == available`).

#### `PATCH /properties/{property_id}`
* **Опис**: Оновлення інформації про об'єкт нерухомості.
* **Доступ**: 👑 `admin`

---

### 8. Звернення клієнтів (Inquiries)

#### `POST /inquiries`
* **Опис**: Реєстрація нового звернення від клієнта по об'єкту.
* **Доступ**: 💼 `manager`
* **Тіло запиту**:
  ```json
  {
    "client_id": 1,
    "property_id": 5,
    "type": "viewing_request",
    "message": "Клієнт бажає оглянути квартиру ввечері"
  }
  ```
* **Правила**: Клієнт має бути `active`, об'єкт нерухомості має бути `available`.

#### `GET /inquiries`
* **Опис**: Отримання списку звернень.
* **Доступ**: 💼 `manager` (всі звернення), 🔑 `realtor` (лише звернення, за якими йому призначено перегляд).
* **Query параметри**: `page`, `limit`, `search`, `status`, `type`, `client_id`, `property_id`, `manager_id`.

#### `GET /inquiries/{inquiry_id}`
* **Опис**: Отримання деталей звернення.
* **Доступ**: 💼 `manager`, 🔑 `realtor` (якщо є доступ до перегляду цього звернення).

#### `PATCH /inquiries/{inquiry_id}`
* **Опис**: Зміна стану або тексту звернення (`status`, `type`, `message`).
* **Доступ**: 💼 `manager`

---

### 9. Перегляди об'єктів (Viewings)

#### `POST /viewings`
* **Опис**: Запланувати перегляд об'єкта нерухомості для клієнта та призначити рієлтора.
* **Доступ**: 💼 `manager`
* **Тіло запиту**:
  ```json
  {
    "inquiry_id": 2,
    "realtor_id": 3,
    "scheduled_at": "2026-08-01T15:00:00Z",
    "notes": "Зустріч біля під'їзду"
  }
  ```
* **Правила**:
  - Менеджер має бути власником звернення.
  - Звернення не повинно бути закрито або скасовано (`closed`/`cancelled`).
  - Перевіряється розкладовий конфлікт рієлтора (рієлтор не може мати двох активних переглядів на той самий час).
  - Автоматично переводить `inquiry.status` в `viewing_scheduled`.

#### `GET /viewings`
* **Опис**: Список запланованих та проведених переглядів.
* **Доступ**: 💼 `manager` (всі/фільтр по рієлторам), 🔑 `realtor` (лише власні перегляди).
* **Query параметри**: `page`, `limit`, `status`, `date_from`, `date_to`, `inquiry_id`, `realtor_id`.

#### `GET /viewings/{viewing_id}`
* **Опис**: Детальна інформація про перегляд.
* **Доступ**: 💼 `manager`, 🔑 `realtor` (тільки якщо це його перегляд).

#### `PATCH /viewings/{viewing_id}`
* **Опис**: Оновлення статусу перегляду (`scheduled`, `completed`, `cancelled`, `no_show`), нотаток або перенесення часу.
* **Доступ**: 💼 `manager`, 🔑 `realtor` (рієлтор не може змінювати призначеного рієлтора чи редагувати вже завершені/скасовані перегляди).

---

## 🚀 Як запустити проєкт

Для локального запуску проекту виконайте наступні кроки:

### 1. Передумови (Prerequisites)
Переконайтеся, що на вашому комп'ютері встановлено:
- Python 3.12 або новіше
- Docker та Docker Compose
- Git

---

### 2. Клонування репозиторію та налаштування змінних середовища
Якщо ви цього ще не зробили, скопіюйте файл змінних середовища `.env.example` у файл `.env`:

```bash
# Перебуваючи в кореневій директорії проєкту:
cp .env.example .env
```

Перевірте та при потребі відредагуйте зміст `.env`:
```env
POSTGRES_DB=real_estate_crm
POSTGRES_USER=crm_user
POSTGRES_PASSWORD=change-me
POSTGRES_PORT=5432

DATABASE_URL=postgresql+psycopg://crm_user:change-me@localhost:5432/real_estate_crm
TEST_DATABASE_URL=postgresql+psycopg://crm_user:change-me@localhost:5432/real_estate_crm_test

JWT_SECRET_KEY=super-secret-key-change-this-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

### 3. Запуск бази даних PostgreSQL у Docker

Запустіть контейнер бази даних PostgreSQL за допомогою Docker Compose:

```bash
docker compose up -d
```

Перевірити стан контейнера можна командою:
```bash
docker compose ps
```

---

### 4. Налаштування віртуального середовища Python

Створіть та активуйте віртуальне середовище Python:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

### 5. Встановлення залежностей проєкту

Встановіть усі необхідні бібліотеки з `requirements.txt`:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

### 6. Застосування міграцій бази даних (Alembic)

Перейдіть у папку `api` та виконайте міграції для створення всіх таблиць у базі даних PostgreSQL:

```bash
cd api
alembic upgrade head
```

---

### 7. Запуск вебсервера FastAPI

Із директорії `api` запустіть розробницький сервер Uvicorn:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Сервер буде доступний за адресою: `http://127.0.0.1:8000`

---

### 8. Інтерактивна API документація

Після запуску сервера ви можете переглядати та тестувати всі ендпоїнти через інтерактивний веб-інтерфейс:

- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 🧪 Тестування

Для запуску автоматизованого набору тестів (Pytest) переконайтеся, що тестова база даних створена або готова до використання, і виконайте з кореневої директорії проєкту або директорії `api`:

```bash
pytest
```

Щоб отримати детальний звіт про виконання тестів:
```bash
pytest -v
```
