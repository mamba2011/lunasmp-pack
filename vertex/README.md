# Плагины для Vertex SMP (Paper 1.21.11)

Все плагины одним архивом: [Vertex-plugins.zip](https://github.com/mamba2011/lunasmp-pack/raw/main/vertex/Vertex-plugins.zip)

| Плагин | Что делает | Скачать |
|---|---|---|
| VertexStaffWatch 1.0.1 | Слежка за администрацией: логи действий, телепорты, /tpa, godmode, отчёты в Discord через DiscordSRV | [jar](https://github.com/mamba2011/lunasmp-pack/raw/main/vertex/VertexStaffWatch-1.0.1.jar) |
| VertexStaffReport 1.1.0 | Еженедельный отчёт администрации в Discord (воскресенье 20:00 МСК): баны, муты, кики, выдача вещей, креатив, время в игре; посты в логи наказаний при бане и муте | [jar](https://github.com/mamba2011/lunasmp-pack/raw/main/vertex/VertexStaffReport-1.1.0.jar) |
| DiscordSRV | Связь сервера с Discord (нужен для VertexStaffWatch) | [официальная страница](https://modrinth.com/plugin/discordsrv/versions) |

## Установка
1. Загрузить jar-файлы в папку `plugins` и перезапустить сервер.
2. VertexStaffReport: вставить ссылку вебхука в `plugins/VertexStaffReport/config.yml`, затем `vreport reload` и `vreport test`.
3. Выдать группам администрации право: `lp group <группа> permission set vertexreport.track true`.

Ссылки вебхуков и токены в этот репозиторий не выкладывать — он открытый.
