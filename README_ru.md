# Yandex Tracker MCP Server

![Test Workflow](https://github.com/Hollway/yandex-tracker-mcp/actions/workflows/test.yml/badge.svg?branch=main)

Комплексный MCP (Model Context Protocol) сервер, который позволяет ИИ-ассистентам взаимодействовать с API Яндекс.Трекера. Этот сервер обеспечивает безопасный, аутентифицированный доступ к задачам, очередям, комментариям, трудозатратам и функциям поиска Яндекс.Трекера с опциональным Redis-кешированием для улучшения производительности.

## Возможности

- **Полное управление очередями**: Список и доступ ко всем доступным очередям Яндекс.Трекера с поддержкой пагинации, получением тегов и подробными метаданными
- **Проекты, портфели и цели**: Отдельные инструменты чтения и записи с явными схемами для каждого типа сущности API "entities" Трекера (включаются через `TRACKER_ENTITIES_ENABLED`)
- **Управление пользователями**: Получение информации об учетных записях пользователей, включая данные для входа, адреса электронной почты, статус лицензии и данные организации
- **Полный жизненный цикл задач**: Создание, чтение, обновление и управление задачами с поддержкой пользовательских полей, вложений и переходов по рабочему процессу
- **Управление рабочим процессом**: Выполнение переходов статусов, закрытие задач с резолюциями и навигация по сложным рабочим процессам
- **Настройка рабочих процессов**: Чтение рабочих процессов с их статусами, переходами и экранами переходов и их изменение (запись включается через `TRACKER_WORKFLOWS_WRITE_ENABLED`)
- **Управление полями**: Доступ к глобальным полям, локальным полям очереди, статусам, типам задач, приоритетам и резолюциям
- **Доски и спринты**: Получение списка Agile-досок и их спринтов для поиска идентификаторов спринтов при планировании задач
- **Расширенный язык запросов**: Полная поддержка языка запросов Яндекс.Трекера со сложной фильтрацией, сортировкой
- **Кеширование производительности**: Опциональный слой кеширования Redis для улучшения времени отклика
- **Контроль безопасности**: Настраиваемые ограничения доступа к очередям и безопасная обработка токенов
- **Несколько вариантов транспорта**: Поддержка stdio, SSE (устаревший) и HTTP транспортов для гибкой интеграции
- **OAuth 2.0 аутентификация**: Динамическая аутентификация на основе токенов с автоматическим обновлением в качестве альтернативы статическим API-токенам
- **Поддержка организаций**: Совместимость как со стандартными, так и с облачными идентификаторами организаций

### Конфигурация идентификатора организации

Выберите один из следующих вариантов в зависимости от типа вашей организации Яндекса:

- **Организация Yandex Cloud**: Используйте переменную окружения `TRACKER_CLOUD_ORG_ID` для организаций, управляемых Yandex Cloud
- **Организация Яндекс 360**: Используйте переменную окружения `TRACKER_ORG_ID` для организаций Яндекс 360

Вы можете найти идентификатор вашей организации в URL Яндекс.Трекера или в настройках организации.

## Конфигурация MCP клиента

### Установка расширения в Claude Desktop

Yandex Tracker MCP Server можно установить в один клик в Claude Desktop как [расширение](https://www.anthropic.com/engineering/desktop-extensions).

#### Установка

1. Скачайте файл `*.mcpb` из [GitHub Releases](https://github.com/Hollway/yandex-tracker-mcp/releases/latest) или соберите его из клона командой `npx @anthropic-ai/mcpb pack .`.
2. Откройте скачанный файл, чтобы установить его в Claude Desktop. ![img.png](images/claude-desktop-install.png)
3. Введите ваш OAuth токен Яндекс.Трекера при запросе. ![img.png](images/claude-desktop-config.png)
4. Убедитесь, что расширение включено - теперь вы можете использовать этот MCP сервер.

### Ручная установка

#### Предварительные требования

- [uv](https://docs.astral.sh/uv/getting-started/installation/) установлен глобально
- Действительный API токен Яндекс.Трекера с соответствующими разрешениями

Следующие разделы показывают, как настроить MCP сервер для различных MCP-клиентов. Вы можете использовать либо `uvx --from git+https://github.com/Hollway/yandex-tracker-mcp yandex-tracker-mcp`, либо Docker-образ, собранный из этого репозитория (`docker build -t yandex-tracker-mcp https://github.com/Hollway/yandex-tracker-mcp.git`, см. [Docker развертывание](#docker-развертывание)). Оба требуют следующие переменные окружения:

- Аутентификация (один из следующих):
  - `TRACKER_TOKEN` - Ваш OAuth токен Яндекс.Трекера
  - `TRACKER_IAM_TOKEN` - Ваш IAM токен
  - `TRACKER_SA_KEY_ID`, `TRACKER_SA_SERVICE_ACCOUNT_ID`, `TRACKER_SA_PRIVATE_KEY` - Учетные данные сервисного аккаунта
  - `TRACKER_IAM_TOKEN_COMMAND` - Команда, печатающая IAM токен, например `yc iam create-token` (для пользователей пула и федерации)
- Организация - ровно одна из следующих переменных:
  - `TRACKER_CLOUD_ORG_ID` - Идентификатор вашей организации Yandex Cloud
  - `TRACKER_ORG_ID` - Идентификатор вашей организации Яндекс 360

> Задавайте **одну** из двух. Если заданы обе, любой вызов Трекера завершится ошибкой
> `Only one of org_id or cloud_org_id should be provided.` В примерах ниже используется
> `TRACKER_CLOUD_ORG_ID`; для Яндекс 360 замените этот ключ на `TRACKER_ORG_ID`.

<details>
<summary><strong>Claude Desktop</strong></summary>

**Путь к файлу конфигурации:**
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

**Используя uvx:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

</details>

<details>
<summary><strong>Claude Code</strong></summary>

**Используя uvx:**
```bash
claude mcp add yandex-tracker uvx --from git+https://github.com/Hollway/yandex-tracker-mcp yandex-tracker-mcp \
  -e TRACKER_TOKEN=ваш_токен_трекера \
  -e TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id \
  -e TRANSPORT=stdio
```

**Используя Docker:**
```bash
claude mcp add yandex-tracker docker "run --rm -i -e TRACKER_TOKEN=ваш_токен_трекера -e TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id -e TRANSPORT=stdio yandex-tracker-mcp:latest"
```

</details>

<details>
<summary><strong>Cursor</strong></summary>

**Путь к файлу конфигурации:**
- Для проекта: `.cursor/mcp.json` в директории вашего проекта
- Глобальный: `~/.cursor/mcp.json`

**Используя uvx:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

</details>

<details>
<summary><strong>Windsurf</strong></summary>

**Путь к файлу конфигурации:**
- `~/.codeium/windsurf/mcp_config.json`

Доступ через: Настройки Windsurf → вкладка Cascade → Model Context Protocol (MCP) Servers → "View raw config"

**Используя uvx:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

</details>

<details>
<summary><strong>Zed</strong></summary>

**Путь к файлу конфигурации:**
- `~/.config/zed/settings.json`

Доступ через: `Cmd+,` (macOS) или `Ctrl+,` (Linux/Windows) или палитра команд: "zed: open settings"

**Примечание:** Требуется версия Zed Preview для поддержки MCP.

**Используя uvx:**
```json
{
  "context_servers": {
    "yandex-tracker": {
      "source": "custom",
      "command": {
        "path": "uvx",
        "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
        "env": {
          "TRACKER_TOKEN": "ваш_токен_трекера",
          "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
        }
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "context_servers": {
    "yandex-tracker": {
      "source": "custom",
      "command": {
        "path": "docker",
        "args": [
          "run", "--rm", "-i",
          "-e", "TRACKER_TOKEN",
          "-e", "TRACKER_CLOUD_ORG_ID",
          "yandex-tracker-mcp:latest"
        ],
        "env": {
          "TRACKER_TOKEN": "ваш_токен_трекера",
          "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
        }
      }
    }
  }
}
```

</details>

<details>
<summary><strong>GitHub Copilot (VS Code)</strong></summary>

**Путь к файлу конфигурации:**
- Рабочее пространство: `.vscode/mcp.json` в директории вашего проекта
- Глобальный: VS Code `settings.json`

**Вариант 1: Конфигурация рабочего пространства (рекомендуется для безопасности)**

Создайте `.vscode/mcp.json`:

**Используя uvx:**
```json
{
  "inputs": [
    {
      "type": "promptString",
      "id": "tracker-token",
      "description": "Токен Яндекс.Трекера",
      "password": true
    },
    {
      "type": "promptString",
      "id": "cloud-org-id",
      "description": "Идентификатор организации Yandex Cloud"
    }
  ],
  "servers": {
    "yandex-tracker": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "${input:tracker-token}",
        "TRACKER_CLOUD_ORG_ID": "${input:cloud-org-id}",
        "TRANSPORT": "stdio"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "inputs": [
    {
      "type": "promptString",
      "id": "tracker-token",
      "description": "Токен Яндекс.Трекера",
      "password": true
    },
    {
      "type": "promptString",
      "id": "cloud-org-id",
      "description": "Идентификатор организации Yandex Cloud"
    }
  ],
  "servers": {
    "yandex-tracker": {
      "type": "stdio",
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "${input:tracker-token}",
        "TRACKER_CLOUD_ORG_ID": "${input:cloud-org-id}",
        "TRANSPORT": "stdio"
      }
    }
  }
}
```

**Вариант 2: Глобальная конфигурация**

Добавьте в VS Code `settings.json`:

**Используя uvx:**
```json
{
  "github.copilot.chat.mcp.servers": {
    "yandex-tracker": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "github.copilot.chat.mcp.servers": {
    "yandex-tracker": {
      "type": "stdio",
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

</details>

<details>
<summary><strong>Другие MCP-совместимые клиенты</strong></summary>

Для других MCP-совместимых клиентов используйте стандартный формат конфигурации MCP сервера:

**Используя uvx:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Hollway/yandex-tracker-mcp", "yandex-tracker-mcp"],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

**Используя Docker:**
```json
{
  "mcpServers": {
    "yandex-tracker": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "TRACKER_TOKEN",
        "-e", "TRACKER_CLOUD_ORG_ID",
        "yandex-tracker-mcp:latest"
      ],
      "env": {
        "TRACKER_TOKEN": "ваш_токен_трекера",
        "TRACKER_CLOUD_ORG_ID": "ваш_cloud_org_id"
      }
    }
  }
}
```

</details>

**Важные замечания:**
- Замените значения на ваши реальные учетные данные
- Перезапустите ваш MCP-клиент после изменения конфигурации
- При использовании `uvx` убедитесь, что `uvx` установлен и доступен в вашем системном PATH
- Для production использования рассмотрите использование переменных окружения вместо жесткого кодирования токенов

## Доступные MCP инструменты

Сервер предоставляет следующие инструменты через протокол MCP:

<details>
<summary><strong>Управление очередями</strong></summary>

> `queue_get_triggers`, `queue_delete_tag` и запись локальных полей требуют `TRACKER_ADMIN_ENABLED=true`; `queue_get_workflows` появляется с ним или с `TRACKER_WORKFLOWS_WRITE_ENABLED`.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `queues_get_all` | Все очереди, доступные токену; возвращает `{values, hits, pages}` | `fields`, `page` (не указывать — обойти все страницы), `per_page` |
| `queue_get_tags` | Теги, заведённые в очереди | `queue_id` (ключ вида `"SOMEPROJECT"`) |
| `queue_get_forms` | Формы приёма задач очереди (Яндекс Формы): id, название, описание и путь; формы заполняют люди, задачу создаёт `issue_create` | `queue_id` |
| `queue_delete_tag` | Убрать тег из списка очереди; тег, который ещё стоит в задаче, Трекер не удаляет | `queue_id`, `tag` |
| `queue_get_triggers` | Триггеры автоматизации: условия и действия, без учётных данных вебхуков | `queue_id`, `active_only` |
| `queue_get_versions` | Версии очереди с датами и статусом | `queue_id` |
| `queue_get_components` | Компоненты очереди целиком: с ответственным, флагом автоназначения и `version`; `queue_get_metadata` с `expand: ["components"]` даёт только id и названия | `queue_id` |
| `queue_create_version` | Создать версию в очереди | `queue_id`, `name`, `description`, `start_date`, `due_date` (`YYYY-MM-DD`) |
| `queue_update_version` | Переименовать версию или изменить её описание и даты | `version_id`, `name`, `description`, `start_date`, `due_date` |
| `queue_delete_version` | Удалить версию - восстановить её нельзя | `version_id` |
| `queue_get_fields` | Поля, настроенные в очереди, включая локальные; `schema.required` отмечает обязательные | `queue_id`, `include_local_fields` |
| `queue_get_local_field` | Одно локальное поле очереди | `queue_id`, `field_key` |
| `queue_create_local_field` | Создать поле, которое есть только у задач этой очереди; настройки те же, что у `field_create` | `queue_id`, `field_key`, `name`, `category`, `type`, `options` |
| `queue_update_local_field` | Изменить название, описание, категорию, значения списка или признаки показа локального поля | `queue_id`, `field_key` |
| `queue_get_metadata` | Название, описание, тип и приоритет по умолчанию плюс то, что запрошено в `expand` | `queue_id`, `expand` (`all`, `projects`, `components`, `versions`, `types`, `team`, `workflows`, `fields`, `issueTypesConfig`) |
| `queue_get_workflows` | Рабочие процессы очереди, каждый с типами задач, к которым он применяется | `queue_id` |

- Читайте `queue_get_fields` перед `issue_create`, но это не полный реестр: системные поля вроде `parent` или `estimation` можно задавать, хотя в нём их нет, а `get_global_fields` перечисляет все поля организации.
- Локальное поле читается и меняется по `key`, а в задаче пишется под своим `id` вида `6adf5b36c2dc6e1bb442dffa--locTest`; по одному ключу Трекер отвечает 400 "Field [locTest] was not found". Удалить локальное поле через API нельзя.
- `queue_get_metadata` с `expand: ["issueTypesConfig"]` — источник резолюций, допустимых для каждого типа задачи; одна из них нужна `issue_close`.
- Все они учитывают `TRACKER_LIMIT_QUEUES`. `hits` / `pages` у `queues_get_all` возвращаются только для явно запрошенной страницы на сервере без allow-list: иначе итог считает и те очереди, которые allow-list затем скрывает.

</details>

<details>
<summary><strong>Автоматизация очередей</strong></summary>

> **Включаются явно:** эти инструменты регистрируются только при `TRACKER_ADMIN_ENABLED=true` (запись - на сервере с записью).

Триггеры срабатывают на события задач, автодействия по расписанию обрабатывают задачи, отобранные фильтром, а макросы применяют вручную. Действия и условия передаются собственными объектами Трекера с ключом `type`.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `queue_get_trigger` | Один триггер с условиями, действиями и текущей `version` | `queue_id`, `trigger_id` |
| `queue_create_trigger` | Создать триггер | `queue_id`, `name`, `actions`, `conditions`, `active` |
| `queue_update_trigger` | Переименовать, заменить действия или условия, переставить (`before`) или выключить через `active: false` | `queue_id`, `trigger_id`, `version` (не указывать — взять текущую) |
| `queue_delete_trigger` | Удалить триггер насовсем; `active: false` оставляет его выключенным | `queue_id`, `trigger_id` |
| `queue_get_trigger_logs` | Запуски HTTP-запросов триггера: задача, отправленный запрос, код ответа | `queue_id`, `trigger_id`, `issue_id`, `limit` (по умолчанию 10, не больше 100), `created_from`, `created_to` |
| `queue_get_autoactions` | Автодействия очереди | `queue_id` |
| `queue_get_autoaction` | Одно автодействие с фильтром или запросом, действиями, интервалом и последним запуском | `queue_id`, `autoaction_id` |
| `queue_create_autoaction` | Создать автодействие | `queue_id`, `name`, `actions`, `filter` или `query`, `interval_millis`, `calendar_id` |
| `queue_get_autoaction_logs` | Запуски автодействия; с `run_id` — задачи одного запуска | `queue_id`, `autoaction_id`, `run_id` |
| `queue_get_macros` | Макросы очереди: комментарий, который каждый оставляет, и поля, которые меняет | `queue_id` |
| `queue_get_macro` | Один макрос | `queue_id`, `macro_id` |
| `queue_create_macro` | Создать макрос | `queue_id`, `name`, `body`, `issue_update` |
| `queue_update_macro` | Изменить макрос; `issue_update` заменяет все его изменения полей, `clear_body` убирает комментарий | `queue_id`, `macro_id` |
| `queue_delete_macro` | Удалить макрос | `queue_id`, `macro_id` |

- В API нет изменения и удаления автодействия: автодействие меняют в интерфейсе Трекера. Триггер удаляется недокументированным `DELETE`, `version` ему не нужна.
- Учётные данные и заголовки вебхуков в ответ не попадают; в очереди, запрещающей доступ AI-инструментам, инструменты логов не отдают тело запроса и названия задач.
- Чтение учитывает `TRACKER_LIMIT_QUEUES`, запись — ещё и `TRACKER_READ_ONLY_QUEUES`.

</details>

<details>
<summary><strong>Администрирование очередей</strong></summary>

> **Включаются явно:** эти инструменты регистрируются только при `TRACKER_ADMIN_ENABLED=true` (запись - на сервере с записью).

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `queue_create` | Создать очередь с владельцем, типом и приоритетом по умолчанию и типами задач | `key`, `name`, `lead`, `default_type`, `default_priority`, `issue_types_config` (`[{issue_type, workflow, resolutions}]`) |
| `queue_delete` | Удалить очередь вместе с задачами | `queue_id` |
| `queue_restore` | Восстановить удалённую очередь (только администратор) | `queue_id` |
| `queue_set_issue_type_workflow` | Добавить тип задачи в очередь или сменить его рабочий процесс | `queue_id`, `issue_type`, `workflow_id`, `resolutions`, `make_default` |
| `queue_remove_issue_type` | Убрать тип задачи из очереди | `queue_id`, `issue_type`, `new_default_type` (обязателен для типа по умолчанию) |
| `queue_get_permissions` | Кто может создавать, читать и менять задачи, кто может менять настройки очереди и кому доступ запрещён: пользователи, группы и роли для каждого права | `queue_id` |
| `queue_get_user_permissions` | Права одного пользователя в очереди, у каждого - через какую группу, роль или выдачу оно есть | `queue_id`, `user` (логин или uid) |
| `queue_get_group_permissions` | То же для группы пользователей | `queue_id`, `group_id` (из `groups_get_all`) |
| `queue_update_permissions` | Выдать или отозвать права: для каждого права `add` / `remove` пользователей, групп и ролей или `set` - заменить список целиком | `queue_id`, `create`, `read`, `write`, `grant`, `deny` |

- `queue_update_permissions` может закрыть людям доступ к очереди, поэтому пользователь подтверждает изменение, если клиент поддерживает elicitation; клиент, которого нельзя спросить, применяет изменение сразу. Роли: `author`, `assignee`, `follower`, `access` (все, кому выдан доступ к задаче) и `queue-lead`; неизвестного пользователя или группу Трекер отклоняет.
- `queue_set_issue_type_workflow` переводит существующие задачи этого типа на новый рабочий процесс; задачу в статусе, которого в новом процессе нет, через API не пробовали (интерфейс просит сопоставить статусы). Трекер отклоняет список `resolutions`, в котором нет резолюции, выставляемой переходами процесса.
- `queue_create` при `TRACKER_LIMIT_QUEUES` принимает только ключ из allow-list.

</details>

<details>
<summary><strong>Компоненты</strong></summary>

> Всё здесь, кроме `component_get`, требует `TRACKER_ADMIN_ENABLED=true`.

Компонент — метка, группирующая задачи очереди по продукту, процессу или ответственному. Его числовой id — то, что `issue_create` / `issue_update` принимают в `components`.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `component_get` | Один компонент с `queue`, `lead`, `assignAuto` и `version` | `component_id` (из `queue_get_components` или поля `components` задачи) |
| `component_create` | Создать компонент в очереди | `queue_id`, `name`, `description`, `lead` (логин или uid), `assign_auto` |
| `component_update` | Изменить название, описание, ответственного или флаг автоназначения; не переданные поля сохраняют значение, `clear_lead` снимает ответственного | `component_id`, `name`, `description`, `lead`, `assign_auto`, `clear_lead`, `version` |
| `component_delete` | Удалить компонент | `component_id` |
| `component_get_user_permissions` | Права одного пользователя на компонент | `component_id`, `user` |
| `component_get_group_permissions` | Права одной группы пользователей на компонент | `component_id`, `group_id` |
| `component_update_permissions` | Выдать или отозвать права на компонент так же, как `queue_update_permissions`; возвращает все права | `component_id`, `create`, `read`, `write`, `grant`, `version` |

- `TRACKER_LIMIT_QUEUES` и `TRACKER_READ_ONLY_QUEUES` применяются через очередь компонента: `component_update`, `component_delete` и `component_update_permissions` сначала читают компонент, чтобы её узнать, а компонент из очереди вне `TRACKER_LIMIT_QUEUES` считается не найденным.
- У компонента, который никто не ограничивал, прав нет вовсе; первое изменение закрывает его, и Трекер сам выдаёт `create`, `write` и `grant` роли владельца очереди. Пользователь подтверждает изменение, если клиент умеет спрашивать.

</details>

<details>
<summary><strong>Проекты, портфели и цели</strong></summary>

Проекты, портфели и цели — это отдельные сущности Яндекс Трекера (отличные от очередей), доступные через API "entities" Трекера. Пользовательские (кастомные) атрибуты не моделируются и не возвращаются.

> **Эти инструменты включаются явно.** Они регистрируются только при `TRACKER_ENTITIES_ENABLED=true` (по умолчанию `false`), потому что заметно увеличивают манифест инструментов и не подчиняются ограничениям по очередям — см. [Управление доступом к очередям](#управление-доступом-к-очередям).

Все три типа сущностей используют один и тот же набор инструментов, поэтому он перечислен
один раз: строка говорит, что делает инструмент, а столбцы — как он называется:

| Что делает | Проекты | Портфели | Цели |
| --- | --- | --- | --- |
| Одна сущность по id или shortId | `project_get` | `portfolio_get` | `goal_get` |
| Поиск по подстроке в названии и/или фильтрам полей; возвращает `{values, hits, pages}` | `project_find` | `portfolio_find` | `goal_find` |
| Страница комментариев; возвращает `{comments, next_cursor}` | `project_get_comments` | `portfolio_get_comments` | `goal_get_comments` |
| Создать и вернуть сущность | `project_create` | `portfolio_create` | `goal_create` |
| Изменить любое поле из тех, что принимает создание | `project_update` | `portfolio_update` | `goal_update` |
| Удалить, а с `with_board` — и связанную доску (у целей доски нет) | `project_delete` | `portfolio_delete` | `goal_delete` |
| Добавить комментарий | `project_add_comment` | `portfolio_add_comment` | `goal_add_comment` |
| Изменить комментарий | `project_update_comment` | `portfolio_update_comment` | `goal_update_comment` |
| Удалить комментарий | `project_delete_comment` | `portfolio_delete_comment` | `goal_delete_comment` |
| Добавить пункт чек-листа | `project_add_checklist_item` | `portfolio_add_checklist_item` | - |
| Изменить один пункт, оставив непереданные поля как есть | `project_update_checklist_item` | `portfolio_update_checklist_item` | - |
| Переставить пункт перед другим | `project_move_checklist_item` | `portfolio_move_checklist_item` | - |
| Удалить один пункт | `project_delete_checklist_item` | `portfolio_delete_checklist_item` | - |
| Изменить несколько существующих пунктов по id | `project_update_checklist` | `portfolio_update_checklist` | - |
| Удалить весь чек-лист | `project_delete_checklist` | `portfolio_delete_checklist` | - |
| Связи с другими проектами, портфелями и целями: id связанной сущности и запрошенные `fields` | `project_get_links` | `portfolio_get_links` | `goal_get_links` |
| Удалить связь по id связанной сущности | `project_delete_link` | `portfolio_delete_link` | `goal_delete_link` |
| Прикреплённые файлы и комментарий, с которым пришёл каждый | `project_get_attachments` | `portfolio_get_attachments` | `goal_get_attachments` |
| Удалить прикреплённый файл; комментарий остаётся | `project_delete_attachment` | `portfolio_delete_attachment` | `goal_delete_attachment` |
| Добавить метрику (виджет дашборда на странице); возвращает все метрики | `project_add_metric` | `portfolio_add_metric` | `goal_add_metric` |
| Изменить название или ссылку на виджет метрики | `project_update_metric` | `portfolio_update_metric` | `goal_update_metric` |
| Удалить метрику | `project_delete_metric` | `portfolio_delete_metric` | `goal_delete_metric` |
| Кто может читать, изменять и управлять доступом, и от какого родителя права наследуются | `project_get_permissions` | `portfolio_get_permissions` | `goal_get_permissions` |
| Выдать или отозвать `read` / `write` / `grant` пользователям, группам и ролям или переключить `inherit`; пользователь подтверждает | `project_update_permissions` | `portfolio_update_permissions` | `goal_update_permissions` |
| Добавить ключевой результат: `type` `value` (с `progress`) или `binary` (с `achieved`) | - | - | `goal_add_key_result` |
| Изменить один ключевой результат, оставив непереданные поля как есть | - | - | `goal_update_key_result` |
| Переставить ключевой результат перед другим или в конец | - | - | `goal_move_key_result` |
| Удалить один ключевой результат | - | - | `goal_delete_key_result` |
| Удалить все ключевые результаты | - | - | `goal_delete_all_key_results` |

- **Аргументы.** Чтение принимает `entity_id` и `fields`; инструменты `*_find` — `input`, `filter`, `order_by`, `order_asc`, `root_only`, `page`, `per_page`. Создание и изменение принимают `summary` (обязателен при создании), `description`, `lead`, `team_users`, `clients`, `followers`, `start` (у целей его нет), `end`, `tags`, `entity_status`, `parent_entity`, `team_access` и `links`, а изменение ещё `comment` и `version` (оптимистичная блокировка). Все инструменты принимают один и тот же селектор `fields` и возвращают сущность.
- **`links` при создании и изменении только добавляются, а не заменяются**: `*_get_links` их читает, `*_delete_link` удаляет одну (связь — одно отношение, удалить её можно с любой стороны). При изменении Трекер применяет `links`, только если какое-то поле действительно меняется или вместе с ними передан `comment`, поэтому изменение, состоящее только из `links`, отклоняется — вместо того чтобы отчитаться об успехе, который Трекер молча проигнорировал.
- **Не входит в набор полей по умолчанию:** `checklistItems` (инструменты чек-листа возвращают сущность целиком, так что запрашивайте их, чтобы увидеть результат), `metricItems` и ключевые результаты цели `keyResultItems`. Инструменты ключевых результатов возвращают цель с её `keyResultItems` и `progressPercentage`; записи отдельного пункта у Трекера нет, поэтому изменение и перестановка переписывают список целиком, и **у всех ключевых результатов меняются id** — так же, как у метрик после `*_update_metric`. **Доступ**: право включает нижестоящие (у кого есть WRITE, не перечислены в READ, а без READ читать могут все); пока сущность наследует доступ от родителя, Трекер игнорирует его изменения, поэтому `*_update_permissions` отказывает, если в том же вызове не передан `inherit=false`. У целей свой набор значений `entityStatus` (`draft`, `according_to_plan`, `at_risk`, `blocked`, `achieved`, `partially_achieved`, `not_achieved`, `exceeded`, `cancelled`). Массовые изменения не поддерживаются.

</details>

<details>
<summary><strong>Управление пользователями</strong></summary>

> `users_create_absences`, `users_delete_absences` и `groups_get_all` требуют `TRACKER_ADMIN_ENABLED=true`.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `users_get_all` | Страница пользователей организации; возвращает `{values, hits, pages}` | `page`, `per_page`, `fields` |
| `user_get` | Один пользователь по логину или uid | `user_id` (`"john.doe"` или `"12345"`) |
| `user_get_current` | Пользователь, которому принадлежит текущий токен | - |
| `users_search` | Поиск пользователей по логину, email или имени | `login_or_email_or_name` |
| `users_get_absences` | Отпуска, больничные, командировки и другие отсутствия, пересекающие период; нужны права администратора организации | `users` (до 100), `date_from`, `date_to` |
| `users_create_absences` | Завести отсутствия и получить их id; нужны права администратора организации | `absences` (до 100: `user`, `workflow`, `date_from`, `date_to`, `full_day`, `work_in_absence`) |
| `users_delete_absences` | Удалить отсутствия по id; нужны права администратора организации | `absence_ids` (до 100) |
| `groups_get_all` | Группы пользователей организации с числовыми id, которые принимают права очереди; возвращает `{values, hits, pages}` | `page`, `per_page` |

- `users_search` сначала ищет точное совпадение по логину и email, затем — нечёткое по имени (порог схожести 80%, не более трёх лучших совпадений).
- Страница `users_get_all` — последняя, когда `page` равен `pages`.
- Отсутствие нельзя изменить: удалите его и заведите заново. `users_delete_absences` проходит без ошибки и для неизвестного или уже удалённого id. Оба пишущих инструмента не регистрируются в режиме только для чтения и не подпадают под ограничения по очередям.

</details>

<details>
<summary><strong>Управление полями</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `get_global_fields` | Все глобальные поля организации со схемой и типом | - |
| `field_get` | Одно поле организации: тип, категория, значения выпадающего списка и текущая `version` | `field_id` |
| `fields_get_categories` | Категории, по которым сгруппированы поля организации | - |
| `fields_find` | Найти поле по названию, которое называет пользователь, на русском или английском, или по части id: `id` для записи, имя для запроса `issues_find` (`"Story Points"`, `SAP."System ID"`) и как задаются значения | `query`, `queue` (добавляет её локальные поля) |
| `field_get_values` | Значения, которые принимает поле: варианты списка, приоритеты, типы задач, резолюции, компоненты или версии; `truncated`, если подходящих больше `limit` | `field`, `queue` или `issue_id`, `query` |
| `field_create` | Создать поле для всех очередей; выпадающий список - это поле `string`, `integer` или `user` с `options` | `field_id`, `name`, `category`, `type`, `options` |
| `field_update` | Изменить название, описание, категорию, значения списка или признаки показа поля; `options` заменяет весь список | `field_id` |
| `field_create_category` | Создать категорию полей | `name`, `order` |
| `field_update_category` | Изменить название, описание или порядок категории | `category_id` |

Локальных полей очереди здесь нет — `queue_get_fields` возвращает их вместе с глобальными, а `fields_find` с `queue` ищет и по ним.

Запрос задач называет поле по названию, а не по id: `storyPoints: 3` отклоняется, `"Story Points": 3` работает - берите его из `ql_name` в `fields_find`. Людей, статусы, спринты и задачи `field_get_values` не перечисляет: его ошибка называет инструмент, который это делает.

Четыре инструмента записи требуют `TRACKER_WORKFLOWS_WRITE_ENABLED=true` на сервере с записью, как справочник статусов и резолюций: поле принадлежит всей организации, поэтому изменение отклоняется, пока задан `TRACKER_LIMIT_QUEUES` или `TRACKER_READ_ONLY_QUEUES` (создание - нет). Ни поле, ни категорию через API удалить нельзя.

</details>

<details>
<summary><strong>Управление статусами и типами</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `get_statuses` | Все статусы задач, заведённые в организации | - |
| `get_issue_types` | Все типы задач — для аргумента `type` у `issue_create` / `issue_update` | - |
| `get_priorities` | Все приоритеты с `id`, `key`, `name` и `order` | - |
| `get_resolutions` | Все резолюции — для `resolution_id` у `issue_close` | - |

Все четыре списка общие для организации. Очередь может принимать лишь часть этих значений, и на неподходящее Трекер отвечает 422: какие резолюции допустимы для каждого типа задачи, показывает `queue_get_metadata` с `expand: ["issueTypesConfig"]`.

</details>

<details>
<summary><strong>Рабочие процессы</strong></summary>

> Чтение регистрируется при `TRACKER_ADMIN_ENABLED=true` или вместе с записью.

Рабочий процесс (workflow) — набор статусов, через которые проходит задача определённого типа, и переходов между ними; переход может открывать экран перехода (screen), запрашивающий поля.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `workflows_get_all` | Все рабочие процессы, по компактной строке на каждый: id, название, очередь, `version` и число статусов | - |
| `workflow_get` | Один рабочий процесс: статусы с исходящими переходами, их экранами, условиями и пост-функциями - ссылки сокращены до ключей, если не указан `full`; большой процесс удобнее читать по одному статусу через `status` | `workflow_id` (из `workflows_get_all` или `queue_get_workflows`), `status`, `full` |
| `screen_get` | Экран перехода с его полями и признаком обязательности каждого | `screen_id` (`screen.id` перехода из `workflow_get`) |
| `workflow_create` | Создать рабочий процесс из статусов и переходов, при желании привязав к очереди | `name`, `steps`, `initial_status`, `queue` |
| `workflow_delete` | Удалить рабочий процесс | `workflow_id` |
| `workflow_add_action` | Добавить переход из статуса, при желании с экраном и условиями, кому он доступен | `workflow_id`, `status`, `name`, `target` (ключи статусов), `screen_fields`, `post_functions`, `conditions` |
| `workflow_update_action` | Изменить переход; не переданное сохраняет значение, `remove_screen` убирает экран | `workflow_id`, `status`, `action_id`, `name`, `target`, `screen_fields`, `remove_screen`, `post_functions`, `conditions` |
| `workflow_delete_action` | Удалить переход | `workflow_id`, `status`, `action_id` |
| `workflow_add_status` | Добавить статус хотя бы с одним переходом в него из уже достижимого статуса | `workflow_id`, `status`, `incoming`, `actions` |
| `workflow_delete_status` | Удалить статус и все переходы в него; начальный статус удалить нельзя | `workflow_id`, `status` |
| `workflow_update_status` | Изменить тип статуса или функции, которые Трекер выполняет при входе задачи в статус | `workflow_id`, `status`, `status_type`, `on_enter_functions`, `remove_on_enter` |
| `workflow_update` | Переименовать процесс, сменить статус, в котором создаётся задача, или задать резолюции для типов задач | `workflow_id`, `name`, `initial_status`, `issue_type_resolutions` |
| `status_create` | Создать статус задачи для рабочих процессов; `type` - `new`, `inProgress`, `paused`, `done` или `cancelled` | `key`, `name`, `type` |
| `status_update` | Изменить название, описание, порядок или тип статуса | `status_id` (ключ или id из `get_statuses`) |
| `resolution_create` | Создать резолюцию | `key`, `name` |
| `resolution_update` | Изменить название, описание или порядок резолюции | `resolution_id` (ключ или id из `get_resolutions`) |
| `issue_type_create` | Создать тип задачи | `key`, `name` |
| `issue_type_update` | Изменить название или описание типа задачи | `issue_type_id` (ключ или id из `get_issue_types`) |
| `priority_create` | Создать приоритет; его значок через API не задать | `key`, `name`, `order` |
| `priority_update` | Изменить название, описание или порядок приоритета | `priority_id` (ключ или id из `get_priorities`) |

- **Инструменты записи включаются явно**: регистрируются только при `TRACKER_WORKFLOWS_WRITE_ENABLED=true` на сервере с записью. Рабочий процесс часто общий для многих очередей - предустановленный для всех очередей, которые на нём работают, - и изменение сразу действует во всех. Так же действует изменение статуса, резолюции, типа задачи или приоритета: они принадлежат всей организации и через API не удаляются. Названия и описания пишутся по-русски, английский текст - в аргументах `*_en` (по умолчанию русский); `version` необязателен, без него читается текущая.
- **Экраны пересоздаются при каждой записи.** Трекер не умеет сослаться в переходе на существующий экран, поэтому запись отправляет поля экрана и получает новый экран с новым id, а старый Трекер удаляет. `workflow_delete_action`, `workflow_add_status`, `workflow_delete_status` и `workflow_update_status` перезаписывают весь рабочий процесс, поэтому пересоздают все его экраны и сообщают о любом другом переходе или статусе, который вернулся не таким, как был.
- Рабочие процессы проверяются через очередь, к которой привязаны: привязанный к очереди вне `TRACKER_LIMIT_QUEUES` считается не найденным и не попадает в `workflows_get_all`, привязанный к очереди из `TRACKER_READ_ONLY_QUEUES` изменить нельзя, а общий (не привязанный ни к одной очереди) можно читать, но нельзя менять, пока задано любое из этих ограничений. Статус, резолюцию, тип задачи и приоритет тогда тоже нельзя изменить; создать можно.

</details>

<details>
<summary><strong>Шаблоны</strong></summary>

> Запись шаблонов требует `TRACKER_ADMIN_ENABLED=true`.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `issue_templates_get_all` | Шаблоны задач вместе со значениями `fieldTemplates`, которые они подставляют; возвращает `{values, hits, pages}` | `queue`, `page` (не указывать — обойти все страницы), `per_page` |
| `issue_template_get` | Один шаблон задачи по id | `template_id` |
| `comment_templates_get_all` | Шаблоны комментариев с текстом `template` и его `summonees` / `maillistSummonees` | `queue`, `page`, `per_page` |
| `comment_template_get` | Один шаблон комментария по id | `template_id` |
| `issue_template_create` | Создать шаблон задачи: значения полей и чек-лист, с которыми задача начинается | `name`, `queue`, `field_templates`, `checklist_items` |
| `issue_template_update` | Изменить шаблон задачи | `template_id`, `version`, `name`, `field_templates`, `checklist_items` |
| `issue_template_delete` | Удалить шаблон задачи | `template_id`, `version` |
| `comment_template_create` | Создать шаблон комментария | `name`, `queue`, `text`, `summonees`, `maillist_summonees` |
| `comment_template_update` | Изменить шаблон комментария | `template_id`, `version` и аргументы создания |
| `comment_template_delete` | Удалить шаблон комментария | `template_id`, `version` |

- **`issue_create` принимает `template_id`**: значения шаблона заполняют непереданные аргументы (переданный аргумент важнее), а его чек-лист добавляется в новую задачу. Шаблон комментария читается, и его текст передаётся в `issue_add_comment`. Макросы вроде `{{today}}` приходят как есть.
- **Изменение заменяет наборы целиком**: `field_templates`, `checklist_items` и списки призываемых заменяют те, что были в шаблоне. Без `version` берётся текущая.
- Текст задачи, который подставляет шаблон, лежит в `fieldTemplates.description`; собственный `description` шаблона описывает сам шаблон.
- `queue` возвращает шаблоны этой очереди плюс те, что не привязаны ни к одной и годятся везде. `TRACKER_LIMIT_QUEUES` учитывается: шаблоны закрытой очереди не попадают в списки и отклоняются при прямом обращении, а шаблоны без очереди остаются видимыми.

</details>

<details>
<summary><strong>Доски и спринты</strong></summary>

> Запись досок и колонок требует `TRACKER_ADMIN_ENABLED=true`; запись спринтов - нет.

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `boards_get_all` | Agile-доски организации; возвращает `{boards, next_cursor}` | `queue`, `fields`, `cursor` (предыдущий `next_cursor`), `per_page` |
| `board_get` | Одна доска с `autoFilterSettings` (что она собирает), `estimateBy`, `useRanking` и рабочим `calendar` | `board_id`, `fields` |
| `board_get_columns` | Колонки доски со статусами задач, которые в них попадают | `board_id` |
| `board_get_column` | Одна колонка со статусами и лимитом задач (`limit`) | `board_id`, `column_id` |
| `board_create` | Создать доску, при желании сразу с колонками и фильтром, который собирает на неё задачи | `name`, `columns`, `auto_filter`, `owner`, `private`, `sprints` |
| `board_update` | Переименовать доску, заменить все её колонки, включить или выключить спринты | `board_id`, `name`, `columns`, `sprints`, `version` |
| `board_delete` | Удалить доску вместе с её спринтами; задачи остаются | `board_id` |
| `board_create_column` | Добавить колонку справа от остальных | `board_id`, `name`, `statuses`, `limit`, `version` |
| `board_update_column` | Переименовать колонку, сменить её статусы или лимит задач | `board_id`, `column_id`, `name`, `statuses`, `limit`, `version` |
| `board_delete_column` | Удалить колонку | `board_id`, `column_id`, `version` |
| `board_get_sprints` | Спринты доски со статусом (`draft`, `in_progress`, `released`, `archived`) и плановыми/фактическими датами | `board_id`, `fields` |
| `board_get_sprint_issues` | Задачи, которые сейчас в спринте, постранично | `sprint_id`, `fields`, `include_description`, `page`, `per_page` |
| `board_create_sprint` | Создать спринт; он создаётся в статусе `draft` | `board_id`, `name`, `start_date`, `end_date` |
| `board_update_sprint` | Переименовать спринт, сдвинуть даты или сменить статус | `sprint_id`, `name`, `start_date`, `end_date`, `status`, `version` |
| `board_start_sprint` | Запустить спринт (`in_progress`) | `sprint_id`, `version` |
| `board_archive_sprint` | Отправить спринт в архив | `sprint_id`, `version` |
| `board_delete_sprint` | Удалить спринт; задачи остаются | `sprint_id` |

- У доски нет собственной очереди, поэтому `queue` сопоставляется с фильтром самой доски и не находит доски, которые фильтруют по чему-то другому — например, персональные по исполнителю. Чтобы найти и их, прочитайте несколько задач очереди через `issues_find` и посмотрите их поле `boards`.
- Доски принадлежат организации, а не очереди, поэтому `TRACKER_LIMIT_QUEUES` их не фильтрует: проверяется только аргумент `queue` у `boards_get_all`, а в ответах могут упоминаться закрытые очереди. Инструменты записи спринтов не подчиняются и `TRACKER_READ_ONLY_QUEUES` - убрать их может только `TRACKER_READ_ONLY`; `version` у них необязателен, без него читается текущая.
- У не-scrum доски спринтов нет, и `board_get_sprints` для неё отклоняется. Возвращённый `id` спринта — это то, что принимают `issue_create` / `issue_update`.
- Запись досок и колонок тоже не подчиняется `TRACKER_LIMIT_QUEUES` / `TRACKER_READ_ONLY_QUEUES`. У колонки нет своей версии: каждое изменение колонки увеличивает `version` доски, и именно её означает `version` во всех этих инструментах; без него запись идёт безусловно.
- `auto_filter` задаётся только при создании доски - поменять фильтр потом Трекер не даёт. `board_update` с `columns` удаляет все колонки и создаёт новые с новыми id. Лимит колонки (`limit`) после установки можно только поменять, но не снять; полная замена колонок его сбрасывает.
- `board_get_sprint_issues` показывает спринт таким, какой он сейчас. Что было запланировано на старте (начальный набор диаграммы сгорания), в публичном API Трекера нет. При `TRACKER_LIMIT_QUEUES` в списке только задачи разрешённых очередей.

</details>

<details>
<summary><strong>Операции с задачами</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `issue_get` | Одна задача по ключу: полная запись, включая текущий `version` | `issue_id`, `include_description` |
| `issue_get_url` | Веб-адрес задачи | `issue_id` |
| `issue_get_comments` | Страница комментариев, от старых к новым; возвращает `{comments, next_cursor}` | `issue_id`, `cursor`, `per_page`, `fields` |
| `issue_get_comment` | Один комментарий с прикреплёнными к нему файлами | `issue_id`, `comment_id` (`id` или `longId`) |
| `issue_add_comment` | Добавить комментарий; уведомляет именно `summonees`, а `@login` в тексте не уведомляет никого | `issue_id`, `text`, `summonees`, `maillist_summonees`, `markup_type`, `is_add_to_followers`, `attachment_ids` (из `attachment_create`) |
| `issue_update_comment` | Изменить комментарий | `issue_id`, `comment_id`, `text`, `summonees`, `maillist_summonees` |
| `issue_delete_comment` | Удалить комментарий | `issue_id`, `comment_id` |
| `issue_add_comment_reaction` | Поставить реакцию на комментарий; возвращает комментарий с `reactionsCount` и `ownReactions`, уже поставленную реакцию Трекер отклоняет | `issue_id`, `comment_id` (`id` или `longId`), `reaction` (`LIKE`, `DISLIKE`, `LAUGH`, `HOORAY`, `CONFUSED`, `HEART`, `ROCKET`, `EYES`, `FIRE`, `OK`, `FACEPALM`, `CHECK`) |
| `issue_delete_comment_reaction` | Снять свою реакцию с комментария | `issue_id`, `comment_id`, `reaction` |
| `issue_get_links` | Связи со связанными, блокирующими и дублирующими задачами | `issue_id` |
| `issue_add_link` | Связать две задачи | `issue_id`, `relationship`, `issue` |
| `issue_delete_link` | Удалить связь | `issue_id`, `link_id` (из `issue_get_links`) |
| `issue_get_remote_links` | Связи с объектами других приложений (pull request'ы, документы, ...) | `issue_id` |
| `issue_add_remote_link` | Связать задачу с объектом другого приложения | `issue_id`, `origin` (из `applications_get_all`), `key`, `backlink` |
| `issue_delete_remote_link` | Удалить такую связь | `issue_id`, `link_id` (из `issue_get_remote_links`) |
| `applications_get_all` | Приложения, с которыми можно связать задачу | - |
| `issue_get_worklogs` | Списанное время по одной или нескольким задачам | `issue_ids`, `fields` |
| `worklogs_find` | Время, списанное одним пользователем по всем задачам за период; Трекер фильтрует по дню внесения записи, поэтому `start_*` не найдёт время, списанное заранее | `author` (по умолчанию — вы), `start_from`, `start_to`, `created_from`, `created_to`, `fields` |
| `issue_add_worklog` | Списать время | `issue_id`, `duration` (ISO-8601, `PT1H30M`), `comment`, `start` |
| `issue_update_worklog` | Изменить запись о времени | `issue_id`, `worklog_id`, `duration`, `comment`, `start` |
| `issue_delete_worklog` | Удалить запись о времени | `issue_id`, `worklog_id` |
| `issue_get_attachments` | Метаданные вложений | `issue_id`, `fields` |
| `issue_download_attachment` | Сохранить вложение на машину, где работает сервер, и вернуть абсолютный путь, MIME-тип и размер; с `thumbnail` — вместо файла миниатюру картинки, PNG 140×140 | `issue_id`, `attachment_id` из `issue_get_attachments`, `thumbnail` |
| `issue_add_attachment` | Загрузить файл с машины, на которой работает сервер, и вернуть вложение; изображение показывается в описании, только если вставить его как `![name](/ajax/v2/attachments/<id>?inline=true)` | `issue_id`, `file_path`, `filename` |
| `issue_add_attachment_from_url` | Прикрепить файл, который сервер скачивает по https URL из `TRACKER_ATTACHMENT_URL_PREFIXES`, и вернуть вложение | `issue_id`, `file_url`, `filename` |
| `issue_delete_attachment` | Удалить файл, прикреплённый к задаче, - восстановить его нельзя | `issue_id`, `attachment_id` |
| `attachment_create` | Загрузить файл с машины, где работает сервер, как временное вложение и вернуть `id`, который принимает `attachment_ids` у `issue_add_comment` | `file_path`, `filename` |
| `attachment_create_from_url` | То же для файла, который сервер скачивает по https URL из `TRACKER_ATTACHMENT_URL_PREFIXES` | `file_url`, `filename` |
| `issue_get_checklist` | Чек-лист вместе с id пунктов, которые нужны инструментам записи | `issue_id` |
| `issue_add_checklist_items` | Добавить пункты по порядку, создав чек-лист, если его не было | `issue_id`, `items` (`text`, `checked`, `assignee`, `deadline`) |
| `issue_update_checklist_item` | Изменить один пункт; непереданные поля сохраняют значение | `issue_id`, `checklist_item_id`, `text`, `checked`, `assignee`, `deadline`, `clear_assignee`, `clear_deadline` |
| `issue_delete_checklist_item` | Удалить один пункт | `issue_id`, `checklist_item_id` |
| `issue_delete_checklist` | Удалить весь чек-лист | `issue_id` |
| `issue_get_transitions` | Переходы по статусам, доступные сейчас, с их id | `issue_id` |
| `issue_execute_transition` | Выполнить переход; возвращает переходы, доступные после него | `issue_id`, `transition_id`, `comment`, `fields` |
| `issue_close` | Найти переход в статус «готово» и выполнить его с резолюцией | `issue_id`, `resolution_id`, `comment`, `fields` |
| `issue_get_changelog` | Изменения полей, переходы по статусам, правки комментариев и сработавшие триггеры; возвращает `{entries, next_cursor}` | `issue_id`, `cursor`, `per_page`, `field`, `type` |
| `issue_create` | Создать задачу и вернуть её, при желании по шаблону задачи | `queue`, `summary`, `type`, `description`, `markup_type`, `assignee`, `priority`, `parent`, `sprint`, `followers`, `components`, `tags`, `project`, `fields`, `template_id` |
| `issue_update` | Изменить любое из этих полей; непереданные остаются как были | `issue_id`, `version` и аргументы `issue_create`, кроме `template_id` |
| `issue_move` | Перенести задачу в другую очередь, что меняет её ключ (`TASKS-1` → `NEWQUEUE-42`) | `issue_id`, `queue`, `notify`, `notify_author`, `move_all_fields`, `initial_status` |
| `issues_bulk_update` | Задать одни и те же поля до 10 000 задач; возвращает `id` операции | `issues`, `values`, `notify` |
| `issues_bulk_transition` | Выполнить один переход для многих задач | `issues`, `transition`, `values` (резолюция при закрытии), `notify` |
| `issues_bulk_move` | Перенести много задач в другую очередь | `issues`, `queue`, `move_all_fields`, `initial_status`, `values`, `notify` |
| `issues_get_bulk_change` | Состояние пакетной операции; после завершения - задачи, на которых она не прошла, и причины | `bulk_change_id` |

- **`version` протухает сам по себе.** Триггеры очереди и автоматизации срабатывают сразу после `issue_create` и увеличивают его, так что возвращённая версия обычно уже устарела. Перечитайте её через `issue_get` прямо перед `issue_update` или не передавайте вовсе, чтобы изменить последнюю версию безусловно: на устаревшей вызов падает с конфликтом редактирования.
- **Ссылочные поля принимают одни и те же значения и при создании, и при изменении:** объект с `id` и/или `key`, а для `type`, `priority` и `parent` — ещё и голый ключ или id. `components` принимают `{"id": ...}` или `{"name": ...}`, причём `components` / `followers` заменяют текущий список, а не дополняют его. Всё, для чего нет отдельного аргумента, передаётся в карте `fields` по `id` поля из `queue_get_fields`; запись там перекрывает отдельный аргумент, а явный `null` очищает поле.
- **Переходы не угадываются.** `issue_execute_transition` принимает только id из `issue_get_transitions`, а перед `issue_close` прочитайте `type` задачи через `issue_get` и допустимые для этого типа резолюции через `queue_get_metadata` с `expand: ["issueTypesConfig"]` — у каждого типа свой набор. Если клиент поддерживает elicitation, `issue_move` сначала просит подтвердить свои флаги, и отказ отменяет перенос; клиент, которого нельзя спросить (без form elicitation или клиент протокола до 2026-07-28 через streamable-http, где для вопроса нет канала), получает флаги как переданы.

Очередь, в которой настройка **«Доступ для AI инструментов»** запрещает доступ, обрабатывается так же, как это делает официальный MCP-сервер Трекера: `issues_find` возвращает её задачи как `{key, restricted: true}`, инструменты чтения одной задачи отказывают, `worklogs_find` убирает комментарии, а запись по-прежнему работает. `TRACKER_AI_ACCESS_IGNORED_QUEUES` перечисляет очереди, которые читаются несмотря на настройку.

Все инструменты этого раздела учитывают `TRACKER_LIMIT_QUEUES` и `TRACKER_READ_ONLY_QUEUES`; те, что пишут, регистрируются, только если не задан `TRACKER_READ_ONLY`.

Пакетные инструменты включаются явно: регистрируются только при `TRACKER_BULK_ENABLED=true` на сервере с записью. Пакетную операцию нельзя отменить, и она выполняется в фоне - опрашивайте `issues_get_bulk_change`, пока статус не станет `COMPLETE` или `FAILED`. Каждая задача проверяется по ограничениям очередей до отправки, а если клиент поддерживает elicitation, пользователь сначала подтверждает операцию.

Инструменты для файлов вложений включаются явно и работают только локально. `issue_add_attachment` и `attachment_create` регистрируются только при `TRACKER_FILE_UPLOAD_ENABLED=true`, потому что читают любой файл, доступный процессу сервера; `issue_download_attachment` — только при `TRACKER_ATTACHMENT_DOWNLOAD_ENABLED=true`, в том числе в режиме только для чтения. Оба флага по умолчанию `false`, и ни с одним из них сервер не запустится на сетевом транспорте или с `OAUTH_ENABLED`, где клиент — или prompt injection в тексте задачи — мог бы выгрузить секреты хоста в задачу.

`issue_add_attachment_from_url` и `attachment_create_from_url` регистрируются, только если `TRACKER_ATTACHMENT_URL_PREFIXES` перечисляет https-префиксы URL, откуда им можно скачивать, и работают на любом транспорте: сервер скачивает только из-под этих префиксов, не идёт по редиректам, не отправляет учётных данных Трекера и отклоняет файл больше `TRACKER_MAX_ATTACHMENT_BYTES`. Скачивание идёт напрямую, не через прокси.

Скачанные файлы сохраняются в `TRACKER_ATTACHMENTS_DIR` (по умолчанию `<системный temp>/yandex-tracker-mcp/attachments`), в папку задачи, под именем `<id вложения>-<имя>`. Они не удаляются, поэтому повторное скачивание того же вложения возвращает уже лежащий файл; вложения больше `TRACKER_MAX_ATTACHMENT_BYTES` (по умолчанию 50 МиБ) отклоняются до начала скачивания. У загрузки и скачивания свой бюджет времени — `TRACKER_ATTACHMENT_TIMEOUT`.

</details>

<details>
<summary><strong>Поиск и обнаружение</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `issues_find` | Поиск задач на [языке запросов Яндекс Трекера](https://yandex.ru/support/tracker/ru/user/query-filter) или по сохранённому фильтру; возвращает `{values, hits, pages}` | `query`, `filter_id`, `fields`, `include_description`, `page`, `per_page` |
| `issues_count` | Сколько задач подходит под запрос или сохранённый фильтр; возвращает `{"count": N}` | `query`, `filter_id` |
| `issues_suggest` | Быстрый поиск по фрагменту названия: до 20 задач с ключом, названием и статусом | `text`, `queue` |
| `filter_get` | Сохранённый фильтр: название, условия в `query` или `filter`, сортировка, владелец | `filter_id` |
| `filter_create` | Сохранить фильтр; по умолчанию его видят все сотрудники | `name`, `query` или `filter`, `sorts`, `fields` (колонки в интерфейсе) |
| `filter_update` | Изменить сохранённый фильтр; новые условия заменяют старые целиком | `filter_id`, `name`, `query` или `filter`, `sorts`, `fields` |
| `filter_delete` | Удалить сохранённый фильтр | `filter_id` |

- `fields` использует написание самого Трекера (`storyPoints`, а не `story_points`) и принимает любое имя поля, включая локальные поля очереди и пользовательские поля организации — передавайте `id` поля из `queue_get_fields`. Неизвестное Трекеру имя молча отбрасывается.
- `include_description` игнорируется, если `description` перечислен в `fields`: указание его там и есть явный запрос.
- `per_page` по умолчанию 100 и может быть уменьшен, если страница не влезает в контекст.
- С `query` и `filter_id` вместе возвращаются задачи, подходящие под оба. Списка сохранённых фильтров в API нет: id берётся из `filter_create` или из ссылки на фильтр в Трекере. Условия фильтра задаются либо `query`, либо `filter`, но не обоими.
- Сохранённый фильтр не принадлежит очереди, поэтому `TRACKER_LIMIT_QUEUES` и `TRACKER_READ_ONLY_QUEUES` на инструменты `filter_*` не действуют. `issues_suggest` отбрасывает задачи очередей вне `TRACKER_LIMIT_QUEUES` и сам применяет `queue`, потому что Трекер его игнорирует.

</details>

<details>
<summary><strong>Отчёты</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `report_create` | Выгрузить задачи, подходящие под запрос, в файл xlsx, csv или xml в Трекере | `summary`, `format`, `fields`, одно из `query` / `filter` / `filter_id`, `sorts` |
| `report_get` | Один отчёт: название, статус и что он выгружает | `report_id` (`id` или `shortId`) |
| `reports_find` | Отчёты организации, новые первыми; возвращает `{values, hits, pages}` | `author` (логин или uid), `page`, `per_page` |
| `report_delete` | Удалить отчёт | `report_id` |

- Файл через API не получить: отчёт скачивается в веб-интерфейсе Трекера. Чтобы прочитать задачи через сервер, используйте `issues_find`.
- `report_create` не работает при `TRACKER_LIMIT_QUEUES`: запрос может захватить задачи любой очереди; пишущие инструменты не регистрируются в режиме только для чтения.

</details>

<details>
<summary><strong>Дашборды</strong></summary>

| Инструмент | Что делает | Ключевые аргументы |
| --- | --- | --- |
| `dashboards_get_all` | Дашборды организации с владельцами; возвращает `{values, hits, pages}` | - |
| `dashboard_get` | Один дашборд с id и названиями его виджетов | `dashboard_id` |
| `dashboard_create` | Создать пустой дашборд | `name`, `layout`, `owner` |
| `dashboard_delete` | Удалить дашборд вместе с виджетами | `dashboard_id` |
| `dashboard_add_cycle_time_widget` | Добавить диаграмму «Время цикла»: сколько задачи, подходящие под запрос, проводят между статусами | `dashboard_id`, `description`, одно из `query` / `filter` / `filter_id`, `from_statuses`, `to_statuses`, `bucket`, `lines`, `start`, `end`, `mode` |

- «Время цикла» — единственный виджет, который умеет создавать API; изменить или удалить виджет отдельно нельзя, только вместе с дашбордом.
- `dashboard_add_cycle_time_widget` не работает при `TRACKER_LIMIT_QUEUES`, как и `report_create`; сами дашборды не принадлежат очереди и под ограничения по очередям не подпадают.

</details>

## Транспорт http

MCP сервер также может работать в режиме streamable-http для веб-интеграций или когда транспорт stdio не подходит.

### Переменные окружения режима streamable-http

```env
# Обязательно - Установить транспорт в режим streamable-http
TRANSPORT=streamable-http

# Конфигурация сервера
HOST=0.0.0.0  # По умолчанию: 0.0.0.0 (все интерфейсы)
PORT=8000     # По умолчанию: 8000
```

### Запуск streamable-http сервера

```bash
# Базовый запуск streamable-http сервера
TRANSPORT=streamable-http uvx --from git+https://github.com/Hollway/yandex-tracker-mcp yandex-tracker-mcp

# С пользовательским хостом и портом
TRANSPORT=streamable-http \
HOST=localhost \
PORT=9000 \
uvx --from git+https://github.com/Hollway/yandex-tracker-mcp yandex-tracker-mcp

# Со всеми переменными окружения
TRANSPORT=streamable-http \
HOST=0.0.0.0 \
PORT=8000 \
TRACKER_TOKEN=ваш_токен \
TRACKER_CLOUD_ORG_ID=ваш_org_id \
uvx --from git+https://github.com/Hollway/yandex-tracker-mcp yandex-tracker-mcp
```

Вы можете пропустить настройку `TRACKER_CLOUD_ORG_ID` или `TRACKER_ORG_ID`, если используете следующий формат при подключении к MCP серверу (пример для Claude Code):

```bash
claude mcp add --transport http yandex-tracker "http://localhost:8000/mcp/?cloudOrgId=ваш_cloud_org_id&"
```

или

```bash
claude mcp add --transport http yandex-tracker "http://localhost:8000/mcp/?orgId=org_id&"
```

Ресурс `tracker-mcp://configuration` возвращает конфигурацию, с которой запущен сервер. Это шаблон ресурса (`tracker-mcp://configuration{?cloudOrgId,orgId}`): необязательные переменные `cloudOrgId` / `orgId` переопределяют организацию для этого одного чтения так же, как параметры запроса выше — для всего подключения, а обычный URI `tracker-mcp://configuration` по-прежнему читается.

Вы также можете пропустить настройку глобальной переменной окружения `TRACKER_TOKEN`, если выберете использование OAuth 2.0 аутентификации (см. ниже).

### OAuth 2.0 аутентификация

Yandex Tracker MCP Server поддерживает OAuth 2.0 аутентификацию как безопасную альтернативу статическим API токенам. При настройке сервер выступает в качестве OAuth провайдера, облегчая аутентификацию между вашим MCP клиентом и сервисами Яндекс OAuth.

#### Как работает OAuth

MCP сервер реализует стандартный поток кода авторизации OAuth 2.0:

1. **Регистрация клиента**: Ваш MCP клиент регистрируется на сервере для получения учетных данных клиента
2. **Авторизация**: Пользователи перенаправляются в Яндекс OAuth для аутентификации
3. **Обмен токенами**: Сервер обменивает коды авторизации на токены доступа
4. **Доступ к API**: Клиенты используют bearer токены для всех запросов API
5. **Обновление токенов**: Истекшие токены можно обновить без повторной аутентификации

```
MCP Клиент → MCP Сервер → Яндекс OAuth → Аутентификация пользователя
    ↑                                           ↓
    └────────── Токен доступа ←─────────────────┘
```

#### Конфигурация OAuth

Для включения OAuth аутентификации установите следующие переменные окружения:

```env
# Включить режим OAuth
OAUTH_ENABLED=true

# Учетные данные приложения Яндекс OAuth (обязательно для OAuth)
OAUTH_CLIENT_ID=ваш_id_приложения_яндекс_oauth
OAUTH_CLIENT_SECRET=ваш_секрет_яндекс_oauth

# Публичный URL вашего MCP сервера (обязательно для OAuth обратных вызовов)
MCP_SERVER_PUBLIC_URL=https://ваш-mcp-сервер.example.com

# Опциональные настройки OAuth
OAUTH_SERVER_URL=https://oauth.yandex.ru  # OAuth сервер Яндекса по умолчанию

# Когда OAuth включен, TRACKER_TOKEN становится опциональным
```

##### OAuth scopes

При `OAUTH_USE_SCOPES=true` (по умолчанию) сервер запрашивает, публикует и требует scope'ы Яндекс
Трекера `tracker:read` и `tracker:write` - либо только `tracker:read`, если задан
`TRACKER_READ_ONLY=true`, чтобы read-only инстанс никогда не просил у пользователя доступ на запись.
`OAUTH_USE_SCOPES=false` полностью убирает scope'ы из потока - это требуется для федерации
Yandex Cloud.

#### Настройка приложения Яндекс OAuth

1. Перейдите на [Яндекс OAuth](https://oauth.yandex.ru/) и создайте новое приложение
2. Установите callback URL: `{MCP_SERVER_PUBLIC_URL}/oauth/yandex/callback`
3. Запросите следующие разрешения:
   - `tracker:read` - Разрешения на чтение для Трекера
   - `tracker:write` - Разрешения на запись для Трекера
4. Сохраните ваш Client ID и Client Secret

#### OAuth против аутентификации статическим токеном

| Функция               | OAuth                                   | Статический токен               |
|-----------------------|-----------------------------------------|---------------------------------|
| Безопасность          | Динамические токены с истечением        | Долгоживущие статические токены |
| Пользовательский опыт | Интерактивный поток входа               | Однократная настройка           |
| Управление токенами   | Автоматическое обновление               | Ручная ротация                  |
| Контроль доступа      | Аутентификация для каждого пользователя | Общий токен                     |
| Сложность настройки   | Требует настройки OAuth приложения      | Простая настройка токена        |

#### Ограничения режима OAuth

- В настоящее время режим OAuth требует, чтобы MCP сервер был публично доступен для URL обратных вызовов
- Режим OAuth лучше всего подходит для интерактивных клиентов, которые поддерживают веб-потоки аутентификации

#### Использование OAuth с MCP клиентами

Когда OAuth включен, MCP клиентам необходимо:
1. Поддерживать поток кода авторизации OAuth 2.0
2. Обрабатывать обновление токенов при истечении срока действия токенов доступа
3. Безопасно хранить токены обновления для постоянной аутентификации

**Примечание**: Не все MCP клиенты в настоящее время поддерживают OAuth аутентификацию. Проверьте документацию вашего клиента на совместимость с OAuth.

Пример конфигурации для Claude Code:

```bash
claude mcp add --transport http yandex-tracker https://ваш-mcp-сервер.example.com/mcp/ -s user
```

#### Хранилище данных OAuth

MCP сервер поддерживает два различных бэкенда хранения для данных OAuth (регистрации клиентов, токены доступа, токены обновления и состояния авторизации):

##### InMemory хранилище (по умолчанию)

Хранилище в памяти хранит все данные OAuth в памяти сервера. Это опция по умолчанию и не требует дополнительной настройки.

**Характеристики:**
- **Постоянство**: Данные теряются при перезапуске сервера
- **Производительность**: Очень быстрый доступ, так как данные хранятся в памяти
- **Масштабируемость**: Ограничено одним экземпляром сервера
- **Настройка**: Не требуются дополнительные зависимости
- **Лучше всего для**: Разработки, тестирования или развертываний с одним экземпляром, где потеря OAuth сессий при перезапуске приемлема

**Конфигурация:**
```env
OAUTH_STORE=memory  # Значение по умолчанию, можно опустить
```

##### Redis хранилище

Redis хранилище обеспечивает постоянное хранение данных OAuth с использованием базы данных Redis. Это гарантирует, что OAuth сессии переживут перезапуски сервера и позволяет развертывание с несколькими экземплярами.

**Характеристики:**
- **Постоянство**: Данные сохраняются при перезапусках сервера
- **Производительность**: Быстрый доступ с сетевыми накладными расходами
- **Масштабируемость**: Поддерживает несколько экземпляров сервера, использующих одну и ту же базу данных Redis
- **Настройка**: Требует установки и настройки сервера Redis
- **Лучше всего для**: Производственных развертываний, настроек высокой доступности или когда OAuth сессии должны сохраняться

**Конфигурация:**
```env
# Включить Redis хранилище для данных OAuth
OAUTH_STORE=redis

# Настройки подключения Redis (те же, что используются для кеширования инструментов)
REDIS_ENDPOINT=localhost                  # По умолчанию: localhost
REDIS_PORT=6379                           # По умолчанию: 6379
REDIS_DB=0                                # По умолчанию: 0
REDIS_PASSWORD=ваш_пароль_redis          # Опционально: пароль Redis
REDIS_POOL_MAX_SIZE=10                    # По умолчанию: 10
```

**Поведение хранилища:**
- **Информация о клиенте**: Хранится постоянно
- **Состояния OAuth**: Хранятся с TTL (временем жизни) для безопасности
- **Коды авторизации**: Хранятся с TTL и автоматически очищаются после использования
- **Токены доступа**: Хранятся с автоматическим истечением на основе времени жизни токена
- **Токены обновления**: Хранятся постоянно до отзыва
- **Пространство имен ключей**: Использует префиксы `oauth:*` для избежания конфликтов с другими данными Redis

**Важные замечания:**
- Оба хранилища используют те же настройки подключения Redis, что и система кеширования инструментов
- При использовании Redis хранилища убедитесь, что ваш экземпляр Redis правильно защищен и доступен
- Настройка `OAUTH_STORE` влияет только на хранение данных OAuth; кеширование инструментов использует `TOOLS_CACHE_ENABLED`
- Redis хранилище использует JSON сериализацию для лучшей совместимости между языками и отладки

##### Шифрование токенов (обязательно для Redis хранилища)

При использовании Redis хранилища необходимо настроить шифрование для защиты OAuth токенов в состоянии покоя. Значения токенов шифруются с помощью Fernet (AES-128), а ключи Redis используют хеши SHA-256 вместо сырых токенов, что предотвращает раскрытие токенов в случае компрометации Redis.

**Генерация ключа шифрования:**
```bash
python3 -c "import base64, os; print(base64.b64encode(os.urandom(32)).decode())"
```

**Конфигурация:**
```env
# Один ключ шифрования
OAUTH_ENCRYPTION_KEYS=<base64-закодированный-32-байтовый-ключ>

# Несколько ключей для ротации (первый шифрует, все расшифровывают)
OAUTH_ENCRYPTION_KEYS=<новый-ключ>,<старый-ключ>
```

Ротация ключей позволяет беспрепятственно обновлять ключи: сначала добавьте новый ключ, дождитесь истечения срока действия старых токенов, затем удалите старый ключ.

## Аутентификация

Yandex Tracker MCP Server поддерживает несколько методов аутентификации с четким порядком приоритета. Сервер будет использовать первый доступный метод аутентификации на основе этой иерархии:

### Порядок приоритета аутентификации

1. **Динамический OAuth токен** (наивысший приоритет)
   - Когда OAuth включен и пользователь аутентифицируется через OAuth поток
   - Токены динамически получаются и обновляются для каждой сессии пользователя
   - Поддерживает как стандартный Яндекс OAuth, так и федеративный OAuth Yandex Cloud
   - Необходимые переменные окружения: `OAUTH_ENABLED=true`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `MCP_SERVER_PUBLIC_URL`
   - Дополнительные переменные для федеративного OAuth: `OAUTH_SERVER_URL=https://auth.yandex.cloud/oauth`, `OAUTH_TOKEN_TYPE=Bearer`, `OAUTH_USE_SCOPES=false`

2. **Проброс OAuth токена через Bearer**
   - Когда OAuth middleware MCP не предоставил токен, сервер может прочитать OAuth токен Яндекса из входящего заголовка `Authorization: Bearer <token>`
   - Полезно за доверенным reverse proxy или gateway, который аутентифицирует пользователей, получает их сохраненный OAuth токен Яндекса и добавляет его в каждый запрос
   - Токен из MCP OAuth сохраняет приоритет, когда OAuth режим включен и активен
   - Токен, начинающийся с `t1.` (IAM токен), уходит в Трекер как `Bearer`, любой другой - как `OAuth`, если не задан `OAUTH_TOKEN_TYPE`
   - `TRACKER_AUTH_PASSTHROUGH=true` делает этот способ единственным: сервер стартует без собственных учетных данных, а запрос без токена отклоняется (см. Сценарий 7)

3. **Статический OAuth токен**
   - Традиционный OAuth токен, предоставленный через переменную окружения
   - Один токен используется для всех запросов
   - Необходимая переменная окружения: `TRACKER_TOKEN` (ваш OAuth токен)

4. **Статический IAM токен**
   - IAM (Identity and Access Management) токен для межсервисной аутентификации
   - Подходит для автоматизированных систем и CI/CD конвейеров
   - Необходимая переменная окружения: `TRACKER_IAM_TOKEN` (ваш IAM токен)

5. **Динамический IAM токен**
   - Автоматически получается с использованием учетных данных сервисного аккаунта
   - Токен извлекается и обновляется автоматически
   - Необходимые переменные: `TRACKER_SA_KEY_ID`, `TRACKER_SA_SERVICE_ACCOUNT_ID`, `TRACKER_SA_PRIVATE_KEY`

6. **IAM токен от команды** (низший приоритет)
   - Для аккаунтов, чей OAuth токен Трекер не принимает, - пользователей пула Yandex Identity Hub или федерации, - когда нет сервисного аккаунта
   - Сервер запускает команду при старте и затем раз в час и берёт последнюю напечатанную строку; команда идёт без окна, с пустым stdin и таймаутом 60 с
   - С Yandex Cloud CLI: один раз войти `yc init --username=<логин>` (перед этим `yc init --dpop` - для обновления без браузера), затем `TRACKER_IAM_TOKEN_COMMAND=yc iam create-token` (полный путь к `yc`, если его нет в `PATH`)
   - Когда вход CLI истечёт, сервер пишет ошибку в лог; выполнить `yc init` заново

### Сценарии аутентификации

#### Сценарий 1: OAuth с динамическими токенами (рекомендуется для интерактивного использования)
```env
# Включить режим OAuth
OAUTH_ENABLED=true
OAUTH_CLIENT_ID=ваш_oauth_app_id
OAUTH_CLIENT_SECRET=ваш_oauth_app_secret
MCP_SERVER_PUBLIC_URL=https://ваш-сервер.com

# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

#### Сценарий 2: Статический OAuth токен (простая настройка)
```env
# OAuth токен
TRACKER_TOKEN=ваш_oauth_токен

# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

#### Сценарий 3: Проброс Bearer токена за reverse proxy
Используйте этот режим, когда доверенный gateway выполняет аутентификацию пользователя, получает его OAuth токен Яндекса и проксирует запрос к MCP серверу с этим токеном в заголовке:

```http
Authorization: Bearer <oauth_токен_пользователя_в_яндексе>
```

```env
# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

Проброшенный токен используется только если OAuth middleware MCP не предоставил access token для запроса. В deployments с включенным OAuth и активной MCP OAuth сессией приоритет остается у токена MCP OAuth.

#### Сценарий 4: Статический IAM токен
```env
# IAM токен
TRACKER_IAM_TOKEN=ваш_iam_токен

# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

#### Сценарий 5: Динамический IAM токен с сервисным аккаунтом
```env
# Учетные данные сервисного аккаунта
TRACKER_SA_KEY_ID=ваш_key_id
TRACKER_SA_SERVICE_ACCOUNT_ID=ваш_service_account_id
TRACKER_SA_PRIVATE_KEY=ваш_private_key

# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

#### Сценарий 6: Федеративный OAuth для OIDC-приложений (расширенный)
```env
# Включить OAuth с федерацией Yandex Cloud
OAUTH_ENABLED=true
OAUTH_SERVER_URL=https://auth.yandex.cloud/oauth
OAUTH_TOKEN_TYPE=Bearer
OAUTH_USE_SCOPES=false
OAUTH_CLIENT_ID=ваш_oidc_client_id
OAUTH_CLIENT_SECRET=ваш_oidc_client_secret
MCP_SERVER_PUBLIC_URL=https://ваш-сервер.com

# ID организации (выберите один)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id  # или TRACKER_ORG_ID
```

Эта конфигурация включает аутентификацию через [OIDC-приложения Yandex Cloud](https://yandex.cloud/ru/docs/organization/operations/applications/oidc-create), что требуется для [федеративных аккаунтов](https://yandex.cloud/ru/docs/organization/operations/manage-federations) в Yandex Cloud. Федеративные пользователи аутентифицируются через поставщика удостоверений (IdP) своей организации и используют этот OAuth поток для доступа к API Яндекс.Трекера.

#### Сценарий 7: Общий HTTP-сервер с токеном каждого пользователя
```env
TRANSPORT=streamable-http
TRACKER_AUTH_PASSTHROUGH=true   # без TRACKER_TOKEN / TRACKER_IAM_TOKEN* / TRACKER_SA_* и без OAUTH_ENABLED
TRACKER_ORG_ID=ваш_org_id       # или TRACKER_CLOUD_ORG_ID
```

Каждый запрос должен нести `Authorization: Bearer <токен>`; сервер ходит с ним в Трекер и своей учетки не имеет, поэтому запрос без токена получает 401. Публиковать только по HTTPS. Подходит пользователям пула и федерации без OIDC-приложения Identity Hub (оно считается внешним приложением с оплатой за пользователя): каждый один раз входит через Yandex Cloud CLI на своей машине (`yc init --username=<логин>`), а Claude Code добавляет свежий IAM токен к каждому подключению через `headersHelper`:

```json
{
  "mcpServers": {
    "yandex-tracker": {
      "type": "http",
      "url": "https://ваш-сервер.com/mcp",
      "headersHelper": "C:/Tools/yc/tracker-mcp-headers.cmd"
    }
  }
}
```

где helper печатает `{"Authorization":"Bearer <токен>"}`, например на Windows:

```bat
@echo off
set "T="
for /f "usebackq delims=" %%t in (`"C:\Tools\yc\yc.exe" iam create-token 2^>nul`) do set "T=%%t"
if not defined T exit /b 1
echo {"Authorization":"Bearer %T%"}
```

Claude Code запускает helper при каждом подключении (лимит 10 с; `yc` укладывается примерно в 2 с, на загруженной машине дольше, поэтому надежнее helper, который переиспользует токен до часа) и повторно после HTTP 401 или 403. Сервер отвечает 401 - а не ошибкой инструмента - и на запрос без токена, и на токен, который Трекер не принимает, например IAM токен старше 12 часов: о каждом токене он спрашивает Трекер (`GET /v3/myself`) не чаще раза в 5 минут, а если Трекер недоступен, пропускает запрос. 401 при подключении Claude Code не повторяет: сервер помечается как не подключенный, пока его не переподключить (`/mcp` в Claude Code или новая сессия). Пользователи Yandex ID могут так же передавать свой OAuth токен.

### Важные замечания

- Сервер проверяет методы аутентификации в порядке, указанном выше
- За раз используется только один метод аутентификации
- Для production использования рекомендуются динамические токены (OAuth или IAM) для лучшей безопасности
- IAM токены имеют более короткое время жизни, чем OAuth токены, и могут требовать более частого обновления
- При использовании сервисных аккаунтов убедитесь, что аккаунт имеет соответствующие разрешения для Яндекс.Трекера

## Конфигурация

### Переменные окружения

```env
# Аутентификация (используйте один из следующих методов)
# Метод 1: OAuth токен
TRACKER_TOKEN=ваш_oauth_токен_яндекс_трекера

# Метод 2: IAM токен
TRACKER_IAM_TOKEN=ваш_iam_токен

# Метод 3: Сервисный аккаунт (для динамического IAM токена)
TRACKER_SA_KEY_ID=ваш_key_id                   # ID ключа сервисного аккаунта
TRACKER_SA_SERVICE_ACCOUNT_ID=ваш_sa_id        # ID сервисного аккаунта
TRACKER_SA_PRIVATE_KEY=ваш_private_key          # Приватный ключ сервисного аккаунта

# Конфигурация организации (задайте ровно одну - обе сразу задавать нельзя)
TRACKER_CLOUD_ORG_ID=ваш_cloud_org_id    # Для организаций Yandex Cloud
TRACKER_ORG_ID=ваш_org_id                # Для организаций Яндекс 360

# Конфигурация API (опционально)
TRACKER_API_BASE_URL=https://api.tracker.yandex.net  # По умолчанию: https://api.tracker.yandex.net
TRACKER_API_TIMEOUT=10                    # По умолчанию: 10 - Таймаут одного запроса к API Трекера, в секундах
TRACKER_ATTACHMENT_TIMEOUT=300            # По умолчанию: 300 - Таймаут загрузки или скачивания одного вложения, в секундах

# Безопасность - Ограничить доступ к конкретным очередям (опционально)
TRACKER_LIMIT_QUEUES=PROJ1,PROJ2,DEV      # Ключи очередей через запятую - список разрешённых очередей
TRACKER_READ_ONLY_QUEUES=PROJ2            # Ключи очередей через запятую - доступны для чтения, но запись отклоняется (режим только для чтения по очередям)
TRACKER_ENTITIES_ENABLED=true             # По умолчанию: false - регистрировать инструменты проектов/портфелей/целей (НЕ подчиняются ограничениям по очередям выше)
TRACKER_AI_ACCESS_IGNORED_QUEUES=SAP      # Очереди, для которых настройка «Доступ для AI инструментов» игнорируется (по умолчанию из запрещающей очереди отдаются только ключи задач)
TRACKER_FILE_UPLOAD_ENABLED=true          # По умолчанию: false - регистрировать issue_add_attachment и attachment_create, загружающие локальные файлы (только stdio: с сетевым транспортом или OAUTH_ENABLED сервер не запустится)
TRACKER_BULK_ENABLED=true                 # По умолчанию: false - регистрировать пакетные инструменты (до 10 000 задач за раз, необратимо)
TRACKER_ADMIN_ENABLED=true                # По умолчанию: false - регистрировать инструменты настройки Трекера: администрирование очередей, триггеры, права, компоненты, доски, отсутствия, шаблоны, чтение процессов
TRACKER_WORKFLOWS_WRITE_ENABLED=true      # По умолчанию: false - регистрировать инструменты записи рабочих процессов (изменение действует во всех очередях на этом процессе; экраны получают новые id при каждой записи)
TRACKER_ATTACHMENT_DOWNLOAD_ENABLED=true  # По умолчанию: false - регистрировать issue_download_attachment, сохраняющий вложения на эту машину (только stdio, как флаг выше)
TRACKER_ATTACHMENTS_DIR=/path/to/dir      # По умолчанию: <системный temp>/yandex-tracker-mcp/attachments - куда сохраняются скачанные вложения
TRACKER_MAX_ATTACHMENT_BYTES=52428800     # По умолчанию: 52428800 (50 МиБ) - вложения больше не скачиваются, в том числе по URL
TRACKER_ATTACHMENT_URL_PREFIXES=https://files.example.com/reports/  # По умолчанию: нет - https-префиксы URL, откуда issue_add_attachment_from_url и attachment_create_from_url могут скачивать; без них инструменты не регистрируются

# Конфигурация сервера
HOST=0.0.0.0                              # По умолчанию: 0.0.0.0
PORT=8000                                 # По умолчанию: 8000
TRANSPORT=stdio                           # Опции: stdio, streamable-http, sse

# Настройки подключения Redis (используются для кеширования и OAuth хранилища)
REDIS_ENDPOINT=localhost                  # По умолчанию: localhost
REDIS_PORT=6379                           # По умолчанию: 6379
REDIS_DB=0                                # По умолчанию: 0
REDIS_PASSWORD=ваш_пароль_redis          # Опционально: пароль Redis
REDIS_POOL_MAX_SIZE=10                    # По умолчанию: 10

# Конфигурация кеширования инструментов (опционально)
TOOLS_CACHE_ENABLED=true                  # По умолчанию: false
TOOLS_CACHE_REDIS_TTL=3600                # По умолчанию: 3600 секунд (1 час)

# OAuth 2.0 аутентификация (опционально)
OAUTH_ENABLED=true                        # По умолчанию: false
OAUTH_STORE=redis                         # Опции: memory, redis (по умолчанию: memory)
OAUTH_SERVER_URL=https://oauth.yandex.ru  # По умолчанию: https://oauth.yandex.ru (используйте https://auth.yandex.cloud/oauth для федерации)
OAUTH_TOKEN_TYPE=<Bearer|OAuth|<empty>>   # По умолчанию: <empty> (обязательно должен быть указан Bearer для федерации Yandex Cloud)
OAUTH_USE_SCOPES=true                    # По умолчанию: true (установите false для федерации Yandex Cloud)
OAUTH_CLIENT_ID=ваш_oauth_client_id      # Обязательно когда OAuth включен
OAUTH_CLIENT_SECRET=ваш_oauth_secret     # Обязательно когда OAuth включен
MCP_SERVER_PUBLIC_URL=https://ваш.сервер.com  # Обязательно когда OAuth включен
TRACKER_READ_ONLY=true                    # По умолчанию: false - Отключить все инструменты записи для всего инстанса
```

### Управление доступом к очередям

Доступ к очередям можно ограничивать на трёх уровнях — от грубого к более точному:

- **`TRACKER_LIMIT_QUEUES`** — список разрешённых ключей очередей. Очереди вне
  списка считаются *не найденными / недоступными* как для чтения, так и для записи.
  Ключи сопоставляются без учёта регистра — и здесь, и в
  `TRACKER_READ_ONLY_QUEUES`, — поэтому `dev` и `DEV` означают одну очередь.
  Единственное исключение — инструменты досок: доска принадлежит организации, а не
  очереди, поэтому они не фильтруются и могут назвать запрещённую очередь в
  настройках доски.
- **`TRACKER_READ_ONLY`** — когда `true`, все инструменты записи не регистрируются,
  и весь инстанс работает только на чтение.
- **`TRACKER_READ_ONLY_QUEUES`** — список очередей только для чтения. Инструменты
  записи остаются зарегистрированными, но любой изменяющий вызов
  (создание/обновление/перемещение/комментарий/списание времени/связь, создание
  версии очереди) к указанной очереди отклоняется, а чтение продолжает работать.
  Очереди, не указанные здесь, остаются доступными для записи.

> **Инструменты проектов, портфелей и целей в эту модель не входят.** Проект,
> портфель или цель нельзя однозначно сопоставить с одной очередью, поэтому ни
> одна из трёх настроек выше их не ограничивает — ни инструменты чтения
> (`project_get`, `project_find`, `*_get_comments`, …), ни инструменты записи
> (включая комментарии и чек-листы). Их включение даёт доступ к этим сущностям
> в рамках всей организации всем, кто может обратиться к серверу. Поэтому они
> **включаются явно**: регистрируются только при `TRACKER_ENTITIES_ENABLED=true`
> (по умолчанию `false`), что заодно уменьшает манифест инструментов для тех, кому
> они не нужны. `TRACKER_READ_ONLY` при этом продолжает действовать: он снимает
> регистрацию инструментов записи сущностей вместе со всеми остальными.

Это позволяет одному инстансу одновременно быть **доступным для записи в одни
очереди и только для чтения — в другие**: например, `TRACKER_LIMIT_QUEUES=DEV,MGMT`
вместе с `TRACKER_READ_ONLY_QUEUES=MGMT` даёт полный доступ к `DEV` и доступ
только для чтения к `MGMT`. Это особенно полезно для общего MCP-шлюза, когда
пользователи обращаются к Трекеру только через сервер и не владеют токеном напрямую.

> Эти проверки — внутренние ограничители в рамках процесса. Для клиентов, которые
> держат токен Трекера напрямую, реальные ограничения следует дополнительно
> задавать на самом токене.

## Docker развертывание

### Сборка образа

```bash
# Из GitHub
docker build -t yandex-tracker-mcp https://github.com/Hollway/yandex-tracker-mcp.git

# Из локального клона
docker build -t yandex-tracker-mcp .
```

### Запуск образа

По умолчанию образ работает с `TRANSPORT=stdio` — общение идёт через stdin/stdout контейнера,
и никакой порт не слушается. Для примеров ниже, где сервер доступен по HTTP, задайте
`TRANSPORT=streamable-http`; для stdio-клиента запускайте контейнер с `-i` и без `-p`
(см. примеры в разделе [Конфигурация MCP клиента](#конфигурация-mcp-клиента)).

```bash
# Используя файл окружения (в нём должно быть TRANSPORT=streamable-http)
docker run --env-file .env -p 8000:8000 yandex-tracker-mcp:latest

# С встроенными переменными окружения
docker run -e TRACKER_TOKEN=ваш_токен \
           -e TRACKER_CLOUD_ORG_ID=ваш_org_id \
           -e TRANSPORT=streamable-http \
           -p 8000:8000 \
           yandex-tracker-mcp:latest
```

### Docker Compose

```yaml
services:
  mcp-tracker:
    build: .
    ports:
      - "8000:8000"
    environment:
      - TRACKER_TOKEN=${TRACKER_TOKEN}
      - TRACKER_CLOUD_ORG_ID=${TRACKER_CLOUD_ORG_ID}
      - TRANSPORT=streamable-http
```

### Настройка для разработки

```bash
# Клонирование и настройка
git clone https://github.com/Hollway/yandex-tracker-mcp
cd yandex-tracker-mcp

# Установка зависимостей для разработки
uv sync --dev

# Форматирование и статическая проверка
task
```

## Лицензия

Этот проект лицензирован в соответствии с условиями, указанными в файле [LICENSE](LICENSE).

## Поддержка

По вопросам и проблемам:
- Ознакомьтесь с документацией API Яндекс.Трекера
- Отправляйте проблемы на https://github.com/Hollway/yandex-tracker-mcp/issues
