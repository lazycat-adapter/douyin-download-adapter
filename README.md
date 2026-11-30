# Douyin Download API LazyCat adapter

This repository packages stable releases of [Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) for the official LazyCat application store.

- Stable GitHub release tags select the matching published application image.
- After PostgreSQL accepts authenticated TCP queries, the API container applies the schema migrations before it serves requests. The worker waits for API readiness.
- PostgreSQL and Redis are included as pinned runtime services in the application stack.
- Application data, media, PostgreSQL, Redis, and backups persist under `/lzcapp/var/douyin`.
- Installation generates the master key and database passwords. Keep all three parameters unchanged across upgrades.

Version 0.0.4 stored downloads in its container. Export any files you want to keep before upgrading from that version. Its bundled config.ini is not imported.

Pushes and scheduled runs check only. Start a manual run with `dry-run` unchecked for image copy, LPK packaging, and review submission.
