---
tags: [vertex-smp, плагин]
---

# VertexTpAll 1.0.0

> Файлы: `Documents\Codex\VertexTpAll` · GitHub: https://github.com/mamba2011/lunasmp-pack/tree/main/VertexTpAll
> Связано: [[Vertex SMP]]

Всех игроков **по очереди** переносит на точку сбора (по умолчанию `world 0 84 0`) за 10 секунд — по одному, равномерно, чтобы никого не выкинуло и сервер не лагал. Чанк точки загружается заранее.

## Команды (право `vertextpall.admin`, по умолчанию OP)
| Команда | Что делает |
|---|---|
| `/spawn all` | всех по очереди на точку сбора (обычный `/spawn` работает как раньше) |
| `/spawnall` (`/тпвсех`) | то же самое |
| `/spawnall set` | сделать точкой сбора место, где стоишь |
| `/spawnall stop` | остановить перенос |
| `/spawnall status` | точка, время, идёт ли перенос |
| `/spawnall reload` | перечитать конфиг |

## Конфиг `plugins/VertexTpAll/config.yml`
| Ключ | Значение |
|---|---|
| `location` | мир и координаты точки сбора (`x: 0.5`, `z: 0.5` — центр блока) |
| `duration-seconds` | за сколько секунд перенести всех (10) |
| `catch-spawn-all` | перехватывать `/spawn all` |
| `skip-sender`, `skip-spectators`, `skip-permission` | кого не трогать (право `vertextpall.skip`) |
| `message`, `countdown-message` | сообщения игрокам |

Установка: jar в `plugins/` и перезапуск сервера.
