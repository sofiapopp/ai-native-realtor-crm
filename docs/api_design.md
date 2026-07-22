# REST API Design

Цей документ містить проєкт REST API для CRM агентства нерухомості.

Для кожної бізнес-операції описуються:

1. HTTP-метод і URL.
2. Права доступу.
3. Вхідні дані (`request body`, `path params`, `query params`).
4. Відповідь API.
5. HTTP-коди та структуровані помилки.

---

# Authentication

> Authentication не є сутністю ER-моделі. Це окремий модуль API, який використовує таблицю `users` для автентифікації та видачі JWT.

## Login

### 1. HTTP-метод і URL

```http
POST /auth/login
```

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ✅ | ✅ | ✅ | ✅ |

JWT не потрібний.

Додаткова умова:

- користувач повинен мати `status = active`.

### 3. Вхідні дані

#### Request body

```json
{
  "email": "manager@example.com",
  "password": "secure-password"
}
```

**Path params:** відсутні

**Query params:** відсутні

### 4. Успішна відповідь

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": {
    "id": 3,
    "email": "manager@example.com",
    "role": "manager",
    "status": "active"
  }
}
```

### 5. HTTP-коди та помилки

| Код | Випадок |
|------|----------|
| 200 OK | Успішна автентифікація |
| 401 Unauthorized | Неправильний email або пароль |
| 403 Forbidden | Обліковий запис неактивний |
| 422 Unprocessable Entity | Помилка валідації |
| 500 Internal Server Error | Внутрішня помилка сервера |

#### Приклад помилки

```json
{
  "error": "invalid_credentials",
  "message": "Invalid email or password"
}
```

---

# User

## Create User

### 1. HTTP-метод і URL

```http
POST /users
```

Метод `POST` використовується, тому що створюється новий запис у таблиці `users`.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ❌ | ❌ |

Операція доступна лише користувачу з роллю `admin`.

Запит повинен містити:

```http
Authorization: Bearer <jwt>
```

### 3. Вхідні дані

#### Request body

```json
{
  "email": "oleh.boiko@example.com",
  "password": "TemporaryPassword123",
  "role": "realtor",
  "status": "active"
}
```

#### Поля

| Поле | Тип | Обов’язкове | Правила |
|---|---|:---:|---|
| `email` | string | ✅ | Коректний формат email; значення має бути унікальним |
| `password` | string | ✅ | Не може бути порожнім; перевіряється мінімальна довжина |
| `role` | string | ✅ | Одне зі значень: `admin`, `manager`, `realtor` |
| `status` | string | ❌ | Одне зі значень: `active`, `inactive`; за замовчуванням `active` |

**Path params:** відсутні

**Query params:** відсутні

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin`;
3. перевіряє валідність даних;
4. перевіряє унікальність email;
5. хешує пароль;
6. створює запис у `users`;
7. повертає створеного користувача без `password_hash`.

### 4. Успішна відповідь

```json
{
  "id": 7,
  "email": "oleh.boiko@example.com",
  "role": "realtor",
  "status": "active",
  "created_at": "2026-07-22T16:30:00Z",
  "updated_at": "2026-07-22T16:30:00Z"
}
```

Поле `password_hash` ніколи не повертається у відповіді API.

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `201 Created` | Користувача успішно створено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `admin` |
| `409 Conflict` | Користувач із таким email уже існує |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `409 Conflict`

```json
{
  "error": "email_already_exists",
  "message": "User with this email already exists"
}
```

#### Приклад помилки `403 Forbidden`

```json
{
  "error": "forbidden",
  "message": "Only admin can create users"
}
```

#### Приклад помилки валідації

```json
{
  "error": "validation_error",
  "detail": [
    {
      "field": "role",
      "message": "Role must be one of: admin, manager, realtor"
    }
  ]
}
```

### Підсумок операції

```text
Operation: Create User
Method: POST
URL: /users
Access: admin
Body: email, password, role, status
Success: 201 Created
Errors: 401, 403, 409, 422, 500
```




## Get Current User

### 1. HTTP-метод і URL

```http
GET /users/me
```

Endpoint повертає інформацію про поточного авторизованого користувача на основі JWT.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ✅ | ✅ |

JWT є обов'язковим.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

Відсутні.

#### Headers

```http
Authorization: Bearer <jwt>
```

Сервер:

1. перевіряє JWT;
2. визначає користувача;
3. знаходить запис у таблиці `users`;
4. повертає дані користувача.

### 4. Успішна відповідь

```json
{
  "id": 7,
  "email": "oleh.boiko@example.com",
  "role": "realtor",
  "status": "active",
  "created_at": "2026-07-22T16:30:00Z",
  "updated_at": "2026-07-22T16:30:00Z"
}
```

> За потреби в майбутньому сюди можна включити й дані з `user_details`, але поки endpoint повертає лише інформацію із сутності `User`.

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Дані користувача успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Користувач неактивний |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки

```json
{
  "error": "unauthorized",
  "message": "Authentication required"
}
```

### Підсумок операції

```text
Operation: Get Current User
Method: GET
URL: /users/me
Access: admin, manager, realtor
Body: none
Path params: none
Query params: none
Success: 200 OK
Errors: 401, 403, 500
```


## List Users

### 1. HTTP-метод і URL

```http
GET /users
```

Endpoint повертає список користувачів системи.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ❌ | ❌ |

Операція доступна лише користувачу з роллю `admin`.

Запит повинен містити:

```http
Authorization: Bearer <jwt>
```

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `page` | integer | ❌ | Номер сторінки; за замовчуванням `1` |
| `limit` | integer | ❌ | Кількість записів на сторінці; за замовчуванням `20` |
| `role` | string | ❌ | Фільтр за роллю: `admin`, `manager`, `realtor` |
| `status` | string | ❌ | Фільтр за статусом: `active`, `inactive` |
| `email` | string | ❌ | Пошук або фільтрація за email |

Приклад:

```http
GET /users?role=realtor&status=active&page=1&limit=20
```

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin`;
3. валідовує query-параметри;
4. застосовує фільтри;
5. застосовує пагінацію;
6. повертає список користувачів без `password_hash`.

### 4. Успішна відповідь

```json
{
  "items": [
    {
      "id": 7,
      "email": "oleh.boiko@example.com",
      "role": "realtor",
      "status": "active",
      "created_at": "2026-07-22T16:30:00Z",
      "updated_at": "2026-07-22T16:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "pages": 1
  }
}
```

Якщо користувачів за заданими фільтрами не знайдено, API повертає порожній список:

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 0,
    "pages": 0
  }
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Список користувачів успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `admin` |
| `422 Unprocessable Entity` | Query-параметри не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `422 Unprocessable Entity`

```json
{
  "error": "validation_error",
  "detail": [
    {
      "field": "role",
      "message": "Role must be one of: admin, manager, realtor"
    }
  ]
}
```

#### Приклад помилки `403 Forbidden`

```json
{
  "error": "forbidden",
  "message": "Only admin can list users"
}
```

### Підсумок операції

```text
Operation: List Users
Method: GET
URL: /users
Access: admin
Body: none
Path params: none
Query params: page, limit, role, status, email
Success: 200 OK
Errors: 401, 403, 422, 500
```


## Get User by ID

### 1. HTTP-метод і URL

```http
GET /users/{id}
```

Endpoint повертає інформацію про конкретного користувача за його ідентифікатором.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ❌ | ❌ |

Операція доступна лише користувачу з роллю `admin`.

Запит повинен містити:

```http
Authorization: Bearer <jwt>
```

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

| Параметр | Тип | Обов'язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор користувача |

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin`;
3. знаходить користувача за `id`;
4. повертає його дані без `password_hash`.

### 4. Успішна відповідь

```json
{
  "id": 7,
  "email": "oleh.boiko@example.com",
  "role": "realtor",
  "status": "active",
  "created_at": "2026-07-22T16:30:00Z",
  "updated_at": "2026-07-22T16:30:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Користувача знайдено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `admin` |
| `404 Not Found` | Користувача з таким `id` не існує |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `404`

```json
{
  "error": "user_not_found",
  "message": "User not found"
}
```

#### Приклад помилки `403`

```json
{
  "error": "forbidden",
  "message": "Only admin can access this resource"
}
```

### Підсумок операції

```text
Operation: Get User by ID
Method: GET
URL: /users/{id}
Access: admin
Body: none
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 500
```


# Realtor Directory

> `Realtor` не є окремою таблицею бази даних. Це бізнес-представлення активних користувачів із `User.role = realtor`, доповнене даними з `UserDetails`.

## List Active Realtors

### 1. HTTP-метод і URL

```http
GET /realtors
```

Endpoint повертає обмежений список активних рієлторів, яких можна призначити на перегляд.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ✅ | ❌ |

JWT є обов’язковим.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `page` | integer | ❌ | Номер сторінки; за замовчуванням `1` |
| `limit` | integer | ❌ | Кількість записів на сторінці; за замовчуванням `20` |
| `search` | string | ❌ | Пошук за ім’ям або прізвищем рієлтора |

API автоматично застосовує умови:

```text
role = realtor
status = active
```

Приклад:

```http
GET /realtors?search=Олег%20Бойко&page=1&limit=20
```

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin` або `manager`;
3. вибирає лише користувачів із роллю `realtor`;
4. залишає лише користувачів зі статусом `active`;
5. приєднує дозволені поля з `user_details`;
6. застосовує пошук і пагінацію;
7. повертає обмежений набір даних.

### 4. Успішна відповідь

```json
{
  "items": [
    {
      "id": 7,
      "first_name": "Олег",
      "last_name": "Бойко",
      "phone": 380501112233,
      "experience_years": 4
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "pages": 1
  }
}
```

Поле `id` відповідає `users.id` і використовується як `realtor_id` під час створення `Viewing`.

Якщо рієлторів не знайдено, API повертає порожній список:

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 0,
    "pages": 0
  }
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Список активних рієлторів успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточна роль не має доступу |
| `422 Unprocessable Entity` | Query-параметри не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `403 Forbidden`

```json
{
  "error": "forbidden",
  "message": "Only admin or manager can list realtors"
}
```

### Підсумок операції

```text
Operation: List Active Realtors
Method: GET
URL: /realtors
Access: admin, manager
Body: none
Path params: none
Query params: page, limit, search
Success: 200 OK
Errors: 401, 403, 422, 500
```

---

## Get Active Realtor by ID

### 1. HTTP-метод і URL

```http
GET /realtors/{id}
```

Endpoint повертає обмежену інформацію про конкретного активного рієлтора.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ✅ | ❌ |

JWT є обов’язковим.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор користувача з роллю `realtor` |

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin` або `manager`;
3. знаходить користувача за `id`;
4. перевіряє, що його роль — `realtor`;
5. перевіряє, що його статус — `active`;
6. приєднує дозволені дані з `user_details`;
7. повертає обмежений профіль.

### 4. Успішна відповідь

```json
{
  "id": 7,
  "first_name": "Олег",
  "last_name": "Бойко",
  "phone": 380501112233,
  "experience_years": 4
}
```

У відповідь не входять:

```text
password_hash
email
role
службові поля, які не потрібні для призначення перегляду
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Рієлтора успішно знайдено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточна роль не має доступу |
| `404 Not Found` | Активного рієлтора з таким `id` не знайдено |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `404 Not Found`

```json
{
  "error": "realtor_not_found",
  "message": "Active realtor not found"
}
```

#### Приклад помилки `403 Forbidden`

```json
{
  "error": "forbidden",
  "message": "Only admin or manager can access realtor details"
}
```

### Підсумок операції

```text
Operation: Get Active Realtor by ID
Method: GET
URL: /realtors/{id}
Access: admin, manager
Body: none
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 500
```

---

# Client

> `Client` представляє клієнта агентства нерухомості. Клієнт не є користувачем CRM, не має облікового запису та не проходить автентифікацію.

## Create Client

### 1. HTTP-метод і URL

```http
POST /clients
```

Метод `POST` використовується, оскільки створюється новий запис у таблиці `clients`.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ❌ |

Операція доступна лише користувачу з роллю `manager`.

Запит повинен містити:

```http
Authorization: Bearer <jwt>
```

### 3. Вхідні дані

#### Request body

```json
{
  "first_name": "Ірина",
  "last_name": "Коваль",
  "phone": 380501112233,
  "email": "iryna.koval@example.com",
  "status": "active"
}
```

#### Поля

| Поле | Тип | Обов’язкове | Правила |
|---|---|:---:|---|
| `first_name` | string | ✅ | Не може бути порожнім |
| `last_name` | string | ✅ | Не може бути порожнім |
| `phone` | number | ✅ | Має відповідати формату номера телефону та бути унікальним |
| `email` | string | ❌ | Має відповідати формату email; за наявності перевіряється на дублювання |
| `status` | string | ❌ | Одне зі значень: `active`, `inactive`; за замовчуванням `active` |

**Path params:** відсутні

**Query params:** відсутні

Сервер:

1. перевіряє JWT;
2. перевіряє роль `manager`;
3. валідовує вхідні дані;
4. перевіряє, чи немає клієнта з таким номером телефону;
5. за наявності email перевіряє, чи немає клієнта з таким email;
6. створює запис у `clients`;
7. повертає створеного клієнта.

### 4. Успішна відповідь

```json
{
  "id": 15,
  "first_name": "Ірина",
  "last_name": "Коваль",
  "phone": 380501112233,
  "email": "iryna.koval@example.com",
  "status": "active",
  "created_at": "2026-07-22T18:00:00Z",
  "updated_at": "2026-07-22T18:00:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `201 Created` | Клієнта успішно створено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `manager` |
| `409 Conflict` | Клієнт із таким телефоном або email уже існує |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `409 Conflict`

```json
{
  "error": "client_already_exists",
  "message": "Client with this phone number already exists"
}
```

### Підсумок операції

```text
Operation: Create Client
Method: POST
URL: /clients
Access: manager
Body: first_name, last_name, phone, email, status
Success: 201 Created
Errors: 401, 403, 409, 422, 500
```

---

## List and Search Clients

### 1. HTTP-метод і URL

```http
GET /clients
```

Endpoint повертає список клієнтів і підтримує пошук та фільтрацію.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ❌ |

Операція доступна лише користувачу з роллю `manager`.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `page` | integer | ❌ | Номер сторінки; за замовчуванням `1` |
| `limit` | integer | ❌ | Кількість записів на сторінці; за замовчуванням `20` |
| `search` | string | ❌ | Пошук за ім’ям, прізвищем, телефоном або email |
| `status` | string | ❌ | Фільтр за статусом: `active`, `inactive` |

Приклад:

```http
GET /clients?search=Ірина%20Коваль&status=active&page=1&limit=20
```

Сервер:

1. перевіряє JWT;
2. перевіряє роль `manager`;
3. валідовує query-параметри;
4. застосовує пошук і фільтри;
5. застосовує пагінацію;
6. повертає список клієнтів.

### 4. Успішна відповідь

```json
{
  "items": [
    {
      "id": 15,
      "first_name": "Ірина",
      "last_name": "Коваль",
      "phone": 380501112233,
      "email": "iryna.koval@example.com",
      "status": "active",
      "created_at": "2026-07-22T18:00:00Z",
      "updated_at": "2026-07-22T18:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "pages": 1
  }
}
```

Якщо клієнтів не знайдено, API повертає порожній список, а не помилку `404`.

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Список клієнтів успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `manager` |
| `422 Unprocessable Entity` | Query-параметри не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: List and Search Clients
Method: GET
URL: /clients
Access: manager
Body: none
Path params: none
Query params: page, limit, search, status
Success: 200 OK
Errors: 401, 403, 422, 500
```

---

## Get Client by ID

### 1. HTTP-метод і URL

```http
GET /clients/{id}
```

Endpoint повертає інформацію про конкретного клієнта.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | обмежено |

Менеджер може отримувати будь-якого клієнта.

Рієлтор може отримати клієнта лише тоді, коли клієнт пов’язаний із переглядом, призначеним цьому рієлтору.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор клієнта |

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT;
2. знаходить клієнта за `id`;
3. для ролі `manager` повертає дані клієнта;
4. для ролі `realtor` перевіряє, чи існує призначений йому `Viewing`, пов’язаний із цим клієнтом;
5. у разі відсутності такого зв’язку повертає `403 Forbidden`.

### 4. Успішна відповідь

```json
{
  "id": 15,
  "first_name": "Ірина",
  "last_name": "Коваль",
  "phone": 380501112233,
  "email": "iryna.koval@example.com",
  "status": "active",
  "created_at": "2026-07-22T18:00:00Z",
  "updated_at": "2026-07-22T18:00:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Клієнта успішно знайдено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Рієлтор не має доступу до цього клієнта |
| `404 Not Found` | Клієнта з таким `id` не знайдено |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `403 Forbidden`

```json
{
  "error": "client_access_forbidden",
  "message": "You do not have access to this client"
}
```

#### Приклад помилки `404 Not Found`

```json
{
  "error": "client_not_found",
  "message": "Client not found"
}
```

### Підсумок операції

```text
Operation: Get Client by ID
Method: GET
URL: /clients/{id}
Access: manager; realtor only through assigned viewing
Body: none
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 500
```

---

## Update Client

### 1. HTTP-метод і URL

```http
PATCH /clients/{id}
```

Метод `PATCH` використовується для часткового оновлення наявного запису.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ❌ |

Операція доступна лише користувачу з роллю `manager`.

### 3. Вхідні дані

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор клієнта |

#### Request body

Тіло запиту містить лише поля, які потрібно змінити.

```json
{
  "phone": 380991112233,
  "email": "new.email@example.com",
  "status": "inactive"
}
```

Дозволені поля:

```text
first_name
last_name
phone
email
status
```

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT і роль `manager`;
2. знаходить клієнта за `id`;
3. валідовує передані поля;
4. перевіряє унікальність нового телефону та email;
5. змінює лише передані поля;
6. оновлює `updated_at`;
7. повертає оновлений запис.

Під час оновлення новий запис не створюється, а `id` клієнта не змінюється.

### 4. Успішна відповідь

```json
{
  "id": 15,
  "first_name": "Ірина",
  "last_name": "Коваль",
  "phone": 380991112233,
  "email": "new.email@example.com",
  "status": "inactive",
  "created_at": "2026-07-22T18:00:00Z",
  "updated_at": "2026-07-22T19:10:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Клієнта успішно оновлено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `manager` |
| `404 Not Found` | Клієнта з таким `id` не знайдено |
| `409 Conflict` | Новий телефон або email уже використовується |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: Update Client
Method: PATCH
URL: /clients/{id}
Access: manager
Body: any allowed subset of first_name, last_name, phone, email, status
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 409, 422, 500
```

---

## Delete Client

Фізичне видалення клієнта не підтримується.

Для завершення роботи з клієнтом менеджер змінює його статус:

```http
PATCH /clients/{id}
```

```json
{
  "status": "inactive"
}
```

Неактивний клієнт залишається в історії CRM. Для нього не можна створювати нові звернення, доки його статус знову не буде змінено на `active`.

---

# Property

> `Property` представляє об’єкт нерухомості, з яким працює агентство. Об’єкти створює та оновлює адміністратор, а менеджер і рієлтор можуть їх переглядати та шукати.

## Create Property

### 1. HTTP-метод і URL

```http
POST /properties
```

Метод `POST` використовується, оскільки створюється новий запис у таблиці `properties`.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ❌ | ❌ |

Операція доступна лише користувачу з роллю `admin`.

Запит повинен містити:

```http
Authorization: Bearer <jwt>
```

### 3. Вхідні дані

#### Request body

```json
{
  "title": "Двокімнатна квартира в центрі",
  "property_type": "apartment",
  "listing_type": "sale",
  "city": "Львів",
  "street": "Вулиця Шевченка",
  "building_number": "25",
  "apartment_number": "14",
  "price": 95000.00,
  "area": 64.50,
  "rooms": 2,
  "status": "available",
  "description": "Квартира після ремонту"
}
```

#### Поля

| Поле | Тип | Обов’язкове | Правила |
|---|---|:---:|---|
| `title` | string | ✅ | Не може бути порожнім |
| `property_type` | string | ✅ | Дозволене значення типу нерухомості |
| `listing_type` | string | ✅ | Наприклад, `sale` або `rent` |
| `city` | string | ✅ | Не може бути порожнім |
| `street` | string | ✅ | Не може бути порожнім |
| `building_number` | string | ✅ | Не може бути порожнім |
| `apartment_number` | string | ❌ | Може бути відсутнім для будинку або окремої будівлі |
| `price` | number | ✅ | Значення більше `0` |
| `area` | number | ✅ | Значення більше `0` |
| `rooms` | integer | ❌ | Якщо передано, значення більше `0` |
| `status` | string | ❌ | За замовчуванням `available` |
| `description` | string | ❌ | Додатковий опис |

**Path params:** відсутні

**Query params:** відсутні

Сервер:

1. перевіряє JWT;
2. перевіряє роль `admin`;
3. валідовує вхідні дані;
4. перевіряє, чи немає очевидного дубліката за повною адресою;
5. створює запис у `properties`;
6. повертає створений об’єкт.

### 4. Успішна відповідь

```json
{
  "id": 31,
  "title": "Двокімнатна квартира в центрі",
  "property_type": "apartment",
  "listing_type": "sale",
  "city": "Львів",
  "street": "Вулиця Шевченка",
  "building_number": "25",
  "apartment_number": "14",
  "price": 95000.00,
  "area": 64.50,
  "rooms": 2,
  "status": "available",
  "description": "Квартира після ремонту",
  "created_at": "2026-07-22T19:30:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `201 Created` | Об’єкт успішно створено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `admin` |
| `409 Conflict` | Об’єкт із такою адресою вже існує |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `409 Conflict`

```json
{
  "error": "property_already_exists",
  "message": "Property with this address already exists"
}
```

### Підсумок операції

```text
Operation: Create Property
Method: POST
URL: /properties
Access: admin
Body: title, property_type, listing_type, city, street, building_number,
      apartment_number, price, area, rooms, status, description
Success: 201 Created
Errors: 401, 403, 409, 422, 500
```

---

## List and Search Properties

### 1. HTTP-метод і URL

```http
GET /properties
```

Endpoint повертає список об’єктів нерухомості та підтримує пошук, фільтрацію і пагінацію.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ✅ | ✅ |

Операція доступна всім авторизованим працівникам.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `page` | integer | ❌ | Номер сторінки; за замовчуванням `1` |
| `limit` | integer | ❌ | Кількість записів; за замовчуванням `20` |
| `search` | string | ❌ | Пошук за назвою або адресою |
| `property_type` | string | ❌ | Фільтр за типом нерухомості |
| `listing_type` | string | ❌ | Фільтр: продаж або оренда |
| `city` | string | ❌ | Фільтр за містом |
| `status` | string | ❌ | Фільтр за статусом |
| `min_price` | number | ❌ | Мінімальна ціна |
| `max_price` | number | ❌ | Максимальна ціна |
| `min_area` | number | ❌ | Мінімальна площа |
| `max_area` | number | ❌ | Максимальна площа |
| `rooms` | integer | ❌ | Кількість кімнат |

Приклад:

```http
GET /properties?city=Львів&property_type=apartment&listing_type=sale&status=available&rooms=2
```

Сервер:

1. перевіряє JWT;
2. валідовує query-параметри;
3. застосовує пошук і фільтри;
4. застосовує пагінацію;
5. повертає список об’єктів.

### 4. Успішна відповідь

```json
{
  "items": [
    {
      "id": 31,
      "title": "Двокімнатна квартира в центрі",
      "property_type": "apartment",
      "listing_type": "sale",
      "city": "Львів",
      "street": "Вулиця Шевченка",
      "building_number": "25",
      "apartment_number": "14",
      "price": 95000.00,
      "area": 64.50,
      "rooms": 2,
      "status": "available"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "pages": 1
  }
}
```

Якщо об’єктів не знайдено, API повертає порожній список.

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Список об’єктів успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Обліковий запис не має доступу |
| `422 Unprocessable Entity` | Query-параметри не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: List and Search Properties
Method: GET
URL: /properties
Access: admin, manager, realtor
Body: none
Path params: none
Query params: page, limit, search, property_type, listing_type, city, status,
              min_price, max_price, min_area, max_area, rooms
Success: 200 OK
Errors: 401, 403, 422, 500
```

---

## Get Property by ID

### 1. HTTP-метод і URL

```http
GET /properties/{id}
```

Endpoint повертає повну інформацію про конкретний об’єкт нерухомості.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ✅ | ✅ |

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор об’єкта |

#### Query params

Відсутні.

### 4. Успішна відповідь

```json
{
  "id": 31,
  "title": "Двокімнатна квартира в центрі",
  "property_type": "apartment",
  "listing_type": "sale",
  "city": "Львів",
  "street": "Вулиця Шевченка",
  "building_number": "25",
  "apartment_number": "14",
  "price": 95000.00,
  "area": 64.50,
  "rooms": 2,
  "status": "available",
  "description": "Квартира після ремонту",
  "created_at": "2026-07-22T19:30:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Об’єкт успішно знайдено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Обліковий запис не має доступу |
| `404 Not Found` | Об’єкт із таким `id` не знайдено |
| `500 Internal Server Error` | Неочікувана помилка сервера |

#### Приклад помилки `404 Not Found`

```json
{
  "error": "property_not_found",
  "message": "Property not found"
}
```

### Підсумок операції

```text
Operation: Get Property by ID
Method: GET
URL: /properties/{id}
Access: admin, manager, realtor
Body: none
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 500
```

---



### Уточнення доступу рієлтора до `Property`

Рієлтор може переглядати повні дані об’єктів зі статусом:

```text
available
```

Для ролі `realtor` endpoint `GET /properties` автоматично застосовує фільтр `status = available`.

`GET /properties/{id}` повертає рієлтору повний запис лише для доступного об’єкта. Для недоступного об’єкта API повертає `403 Forbidden` або `404 Not Found` відповідно до обраної політики приховування.


## Update Property

### 1. HTTP-метод і URL

```http
PATCH /properties/{id}
```

Метод `PATCH` використовується для часткового оновлення наявного об’єкта.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ✅ | ❌ | ❌ |

Операція доступна лише користувачу з роллю `admin`.

### 3. Вхідні дані

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор об’єкта |

#### Request body

Тіло містить лише поля, які потрібно змінити.

```json
{
  "price": 92000.00,
  "status": "reserved",
  "description": "Ціну оновлено після переговорів"
}
```

Дозволені поля:

```text
title
property_type
listing_type
city
street
building_number
apartment_number
price
area
rooms
status
description
```

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT і роль `admin`;
2. знаходить об’єкт за `id`;
3. валідовує передані поля;
4. перевіряє адресу на конфлікт, якщо адресні поля змінюються;
5. змінює лише передані поля;
6. повертає оновлений об’єкт.

> У поточній моделі таблиці `properties` немає `updated_at`. Якщо потрібно відстежувати дату останньої зміни, це поле слід додати до ER-моделі.

### 4. Успішна відповідь

```json
{
  "id": 31,
  "title": "Двокімнатна квартира в центрі",
  "property_type": "apartment",
  "listing_type": "sale",
  "city": "Львів",
  "street": "Вулиця Шевченка",
  "building_number": "25",
  "apartment_number": "14",
  "price": 92000.00,
  "area": 64.50,
  "rooms": 2,
  "status": "reserved",
  "description": "Ціну оновлено після переговорів",
  "created_at": "2026-07-22T19:30:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Об’єкт успішно оновлено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `admin` |
| `404 Not Found` | Об’єкт із таким `id` не знайдено |
| `409 Conflict` | Нова адреса конфліктує з іншим записом |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: Update Property
Method: PATCH
URL: /properties/{id}
Access: admin
Body: any allowed subset of property fields
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 409, 422, 500
```

---

## Delete Property

Фізичне видалення об’єкта нерухомості не підтримується.

Для припинення роботи з об’єктом адміністратор змінює його статус:

```http
PATCH /properties/{id}
```

```json
{
  "status": "inactive"
}
```

Недоступний об’єкт залишається в історії CRM. Для нього не можна створювати нові звернення або перегляди.



---

# Inquiry

> `Inquiry` представляє звернення клієнта щодо конкретного об'єкта нерухомості. Воно пов'язує клієнта, об'єкт та менеджера, який супроводжує звернення.

## Endpoints

### Create Inquiry

```http
POST /inquiries
```

**Access:** Manager

Призначення: створити нове звернення клієнта.

---

### List and Search Inquiries

```http
GET /inquiries
```

**Access:**

- Manager — усі звернення
- Realtor — лише звернення, пов’язані з його переглядами

Підтримує пагінацію, пошук і фільтрацію.

---

### Get Inquiry by ID

```http
GET /inquiries/{id}
```

**Access:**

- Manager — будь-яке звернення
- Realtor — лише звернення, пов’язане з його переглядом

Повертає повну інформацію про конкретне звернення.

---

### Update Inquiry

```http
PATCH /inquiries/{id}
```

**Access:** Manager

Дозволяє змінювати:

- `status`
- `type`
- `message`

Не дозволяє змінювати:

- `client_id`
- `property_id`
- `manager_id`

---

#

### Уточнення правил читання `Inquiry`

Для `GET /inquiries`:

```text
manager → усі звернення
realtor → лише звернення, для яких існує Viewing
          з realtor_id = current_user.id
```

Для `GET /inquiries/{id}`:

- менеджер може отримати будь-яке звернення;
- рієлтор може отримати повний запис звернення лише тоді, коли воно пов’язане з його `Viewing`;
- якщо зв’язку немає, API повертає `403 Forbidden`.

Обмеження для рієлтора стосується набору записів, а не набору полів: для дозволеного `Inquiry` він отримує всі поля запису.


## Delete Inquiry

Фізичне видалення не підтримується.

Звернення завершується шляхом зміни статусу:

```http
PATCH /inquiries/{id}
```

Наприклад:

```json
{
  "status": "closed"
}
```

або

```json
{
  "status": "cancelled"
}
```

---

# Viewing

> `Viewing` представляє запланований перегляд об’єкта нерухомості в межах конкретного `Inquiry`. Перегляд пов’язує звернення з рієлтором, який його проводить.

## Create Viewing

### 1. HTTP-метод і URL

```http
POST /viewings
```

Метод `POST` використовується, оскільки створюється новий запис у таблиці `viewings`.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ❌ |

Операція доступна лише користувачу з роллю `manager`.

### 3. Вхідні дані

#### Request body

```json
{
  "inquiry_id": 12,
  "realtor_id": 7,
  "scheduled_at": "2026-07-25T15:00:00+03:00",
  "notes": "Клієнт просить зателефонувати за годину до перегляду"
}
```

#### Поля

| Поле | Тип | Обов’язкове | Правила |
|---|---|:---:|---|
| `inquiry_id` | integer | ✅ | Звернення має існувати та бути активним |
| `realtor_id` | integer | ✅ | Користувач має мати роль `realtor` і статус `active` |
| `scheduled_at` | datetime | ✅ | Дата й час не можуть бути в минулому |
| `notes` | string | ❌ | Додаткові примітки |

**Path params:** відсутні

**Query params:** відсутні

Сервер:

1. перевіряє JWT;
2. перевіряє роль `manager`;
3. перевіряє, що `Inquiry` існує;
4. перевіряє, що поточний менеджер має доступ до цього звернення;
5. перевіряє, що звернення не закрите і не скасоване;
6. перевіряє, що `realtor_id` належить активному рієлтору;
7. перевіряє відсутність конфлікту часу в розкладі рієлтора;
8. перевіряє відсутність очевидного дубліката;
9. створює перегляд зі статусом `scheduled`;
10. повертає створений запис.

### 4. Успішна відповідь

```json
{
  "id": 35,
  "inquiry_id": 12,
  "realtor_id": 7,
  "scheduled_at": "2026-07-25T15:00:00+03:00",
  "status": "scheduled",
  "notes": "Клієнт просить зателефонувати за годину до перегляду",
  "created_at": "2026-07-22T20:00:00Z",
  "updated_at": "2026-07-22T20:00:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `201 Created` | Перегляд успішно створено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Поточний користувач не має ролі `manager` або не має доступу до звернення |
| `404 Not Found` | Звернення або рієлтора не знайдено |
| `409 Conflict` | Рієлтор уже має перегляд у цей час або створюється дублікат |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: Create Viewing
Method: POST
URL: /viewings
Access: manager
Body: inquiry_id, realtor_id, scheduled_at, notes
Success: 201 Created
Errors: 401, 403, 404, 409, 422, 500
```

---

## List and Search Viewings

### 1. HTTP-метод і URL

```http
GET /viewings
```

Endpoint повертає список переглядів із підтримкою пошуку, фільтрації та пагінації.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ✅ |

Правила доступу:

- `manager` бачить усі перегляди;
- `realtor` бачить лише перегляди, призначені йому.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

Відсутні.

#### Query params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `page` | integer | ❌ | Номер сторінки |
| `limit` | integer | ❌ | Кількість записів |
| `status` | string | ❌ | Фільтр за статусом |
| `date_from` | date/datetime | ❌ | Початок періоду |
| `date_to` | date/datetime | ❌ | Кінець періоду |
| `inquiry_id` | integer | ❌ | Фільтр за зверненням |
| `realtor_id` | integer | ❌ | Доступний менеджеру; фільтр за рієлтором |

Приклад для менеджера:

```http
GET /viewings?realtor_id=7&status=scheduled&date_from=2026-07-25&date_to=2026-07-31
```

Приклад для рієлтора:

```http
GET /viewings?status=scheduled&date_from=2026-07-25
```

Для рієлтора API автоматично застосовує:

```text
realtor_id = current_user.id
```

### 4. Успішна відповідь

```json
{
  "items": [
    {
      "id": 35,
      "scheduled_at": "2026-07-25T15:00:00+03:00",
      "status": "scheduled",
      "client": {
        "id": 15,
        "first_name": "Ірина",
        "last_name": "Коваль",
        "phone": 380501112233
      },
      "property": {
        "id": 31,
        "title": "Двокімнатна квартира в центрі",
        "city": "Львів",
        "street": "Вулиця Шевченка",
        "building_number": "25",
        "apartment_number": "14"
      },
      "manager": {
        "id": 3,
        "first_name": "Марія",
        "last_name": "Коваль",
        "phone": 380671234567
      }
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "pages": 1
  }
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Список переглядів успішно отримано |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Користувач не має доступу до переглядів |
| `422 Unprocessable Entity` | Query-параметри не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: List and Search Viewings
Method: GET
URL: /viewings
Access: manager, realtor
Body: none
Path params: none
Query params: page, limit, status, date_from, date_to, inquiry_id, realtor_id
Success: 200 OK
Errors: 401, 403, 422, 500
```

---

## Get Viewing by ID

### 1. HTTP-метод і URL

```http
GET /viewings/{id}
```

Endpoint повертає повний підсумок конкретного перегляду.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ✅ |

Правила:

- менеджер може отримати будь-який перегляд;
- рієлтор може отримати лише перегляд, призначений йому.

### 3. Вхідні дані

#### Request body

Відсутній.

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор перегляду |

#### Query params

Відсутні.

### 4. Успішна відповідь

```json
{
  "id": 35,
  "scheduled_at": "2026-07-25T15:00:00+03:00",
  "status": "scheduled",
  "notes": "Клієнт просить зателефонувати за годину до перегляду",
  "inquiry": {
    "id": 12,
    "type": "sale_conditions",
    "message": "Уточнити умови продажу",
    "status": "in_progress"
  },
  "client": {
    "id": 15,
    "first_name": "Ірина",
    "last_name": "Коваль",
    "phone": 380501112233,
    "email": "iryna.koval@example.com"
  },
  "property": {
    "id": 31,
    "title": "Двокімнатна квартира в центрі",
    "property_type": "apartment",
    "listing_type": "sale",
    "city": "Львів",
    "street": "Вулиця Шевченка",
    "building_number": "25",
    "apartment_number": "14",
    "price": 95000.00,
    "area": 64.50,
    "rooms": 2
  },
  "realtor": {
    "id": 7,
    "first_name": "Олег",
    "last_name": "Бойко",
    "phone": 380501112233
  },
  "manager": {
    "id": 3,
    "first_name": "Марія",
    "last_name": "Коваль",
    "phone": 380671234567
  },
  "created_at": "2026-07-22T20:00:00Z",
  "updated_at": "2026-07-22T20:00:00Z"
}
```

Інформація про менеджера отримується через:

```text
Viewing.inquiry_id
→ Inquiry.manager_id
→ User
→ UserDetails
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Перегляд успішно знайдено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Користувач не має доступу до цього перегляду |
| `404 Not Found` | Перегляд не знайдено |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: Get Viewing by ID
Method: GET
URL: /viewings/{id}
Access: manager for any viewing; realtor for own viewing
Body: none
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 500
```

---



### Уточнення правил читання `Viewing`

Для `GET /viewings` API застосовує різну логіку залежно від ролі:

```text
manager → усі перегляди
realtor → WHERE realtor_id = current_user.id
```

Для `GET /viewings/{id}`:

- менеджер може отримати будь-який перегляд;
- рієлтор може отримати лише власний перегляд;
- якщо `viewing.realtor_id != current_user.id`, API повертає `403 Forbidden`.

Для дозволеного перегляду рієлтор отримує повний підсумок: дані `Viewing`, `Inquiry`, `Client`, `Property`, рієлтора та менеджера.


## Update Viewing

### 1. HTTP-метод і URL

```http
PATCH /viewings/{id}
```

Метод `PATCH` використовується для часткового оновлення перегляду.

### 2. Права доступу

| Public | Admin | Manager | Realtor |
|:---:|:---:|:---:|:---:|
| ❌ | ❌ | ✅ | ✅, лише власного |

Менеджер може:

- змінити дату й час;
- змінити призначеного рієлтора;
- змінити статус;
- змінити примітки;
- скасувати перегляд.

Рієлтор може лише для власного перегляду:

- змінити дату й час;
- змінити статус;
- змінити або додати примітки;
- скасувати перегляд.

Рієлтор не може змінювати:

```text
inquiry_id
realtor_id
```

### 3. Вхідні дані

#### Path params

| Параметр | Тип | Обов’язковий | Призначення |
|---|---|:---:|---|
| `id` | integer | ✅ | Ідентифікатор перегляду |

#### Request body

Приклад перенесення:

```json
{
  "scheduled_at": "2026-07-26T16:30:00+03:00"
}
```

Приклад зміни рієлтора менеджером:

```json
{
  "realtor_id": 9
}
```

Приклад завершення перегляду рієлтором:

```json
{
  "status": "completed",
  "notes": "Клієнт зацікавлений і просить підготувати документи"
}
```

Приклад скасування:

```json
{
  "status": "cancelled",
  "notes": "Клієнт відмовився від перегляду"
}
```

#### Query params

Відсутні.

Сервер:

1. перевіряє JWT;
2. знаходить перегляд;
3. перевіряє доступ користувача;
4. валідовує дозволені для ролі поля;
5. під час зміни часу перевіряє відсутність конфлікту;
6. під час зміни `realtor_id` перевіряє нового рієлтора;
7. не дозволяє редагувати завершений або скасований перегляд, крім окремо дозволених службових випадків;
8. оновлює `updated_at`;
9. повертає оновлений запис.

### 4. Успішна відповідь

```json
{
  "id": 35,
  "inquiry_id": 12,
  "realtor_id": 7,
  "scheduled_at": "2026-07-26T16:30:00+03:00",
  "status": "scheduled",
  "notes": "Час узгоджено повторно",
  "created_at": "2026-07-22T20:00:00Z",
  "updated_at": "2026-07-23T09:15:00Z"
}
```

### 5. HTTP-коди та структуровані помилки

| Код | Випадок |
|---|---|
| `200 OK` | Перегляд успішно оновлено |
| `401 Unauthorized` | JWT відсутній, недійсний або прострочений |
| `403 Forbidden` | Користувач не має доступу або намагається змінити заборонене поле |
| `404 Not Found` | Перегляд або новий рієлтор не знайдений |
| `409 Conflict` | Новий час конфліктує з розкладом |
| `422 Unprocessable Entity` | Вхідні дані не пройшли валідацію |
| `500 Internal Server Error` | Неочікувана помилка сервера |

### Підсумок операції

```text
Operation: Update Viewing
Method: PATCH
URL: /viewings/{id}
Access: manager; realtor only own viewing
Manager fields: scheduled_at, realtor_id, status, notes
Realtor fields: scheduled_at, status, notes
Path params: id
Query params: none
Success: 200 OK
Errors: 401, 403, 404, 409, 422, 500
```

---

## Delete Viewing

Фізичне видалення перегляду не підтримується.

Менеджер або призначений рієлтор скасовує перегляд через:

```http
PATCH /viewings/{id}
```

```json
{
  "status": "cancelled",
  "notes": "Причина скасування"
}
```

Скасований перегляд залишається в історії CRM.

---

# Підсумкова матриця читання бізнес-даних

| Операція | Admin | Manager | Realtor |
|---|:---:|:---:|:---:|
| Отримати всі `Inquiry` | ❌ | ✅ | ❌ |
| Шукати `Inquiry` | ❌ | ✅, серед усіх | ✅, лише пов’язані з власними `Viewing` |
| Отримати `Inquiry` за ID | ❌ | ✅ | ✅, лише пов’язане з власним `Viewing` |
| Отримати всі `Viewing` | ❌ | ✅ | ❌ |
| Отримати список `Viewing` | ❌ | ✅, усі | ✅, лише власні |
| Отримати `Viewing` за ID | ❌ | ✅ | ✅, лише власний |
| Отримати доступні `Property` | ✅ | ✅ | ✅ |
| Отримати `Property` за ID | ✅ | ✅ | ✅, якщо `status = available` |
| Отримати дані `Client` | ❌ | ✅ | Через власний `Viewing` |

> Для рієлтора обмеження означає обмежений набір записів, а не скорочений набір полів. Якщо запис пов’язаний із його роботою, рієлтор отримує повні дозволені дані цього запису.

