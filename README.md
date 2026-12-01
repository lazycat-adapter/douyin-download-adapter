# Douyin Download API LazyCat adapter

This repository packages stable releases of [Douyin_TikTok_Download_API](https://github.com/Evil0ctal/Douyin_TikTok_Download_API) for the official LazyCat application store.

- Stable GitHub release tags select matching API, worker and downloader images.
- After PostgreSQL accepts authenticated TCP queries, the API container applies the schema migrations before it serves requests. The worker waits for API readiness.
- PostgreSQL and Redis are included as pinned runtime services in the application stack.
- Application data, media, PostgreSQL, Redis, and backups persist under `/lzcapp/var/douyin`.
- The worker sends media jobs to the private downloader. Downloaded files persist under `/lzcapp/var/douyin/media`.
- In the console, open **身份池 → 导入 Cookie** to add an authorized Douyin identity before downloading Douyin videos. With an empty Douyin pool, the worker cannot fetch post details.
- Installation generates the master key and database passwords. Keep all three parameters unchanged across upgrades.

Version 0.0.4 stored downloads in its container. Export any files you want to keep before upgrading from that version. Its bundled config.ini is not imported.

Pushes run a check. The daily schedule checks for eligible updates and submits them. For a manual submission, leave `dry-run` unchecked.
