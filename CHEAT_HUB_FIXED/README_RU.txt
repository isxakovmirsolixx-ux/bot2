CHEAT HUB — Обновлённый Telegram-бот
=======================================

Что исправлено и добавлено:
1. При первом входе (/start) бот сперва предлагает выбрать язык (Русский / English / Қазақша), и только после выбора открывает меню.
2. В каталог добавлены все категории и ссылки:
   - Roblox ПК: https://www.xeno.onl/executor
   - Roblox Android: https://deltaexploits.gg/delta-executor-android
   - Minecraft ПК: https://t.me/newlaunchers
   - CS 1.6: https://exloader.net/tree/games/cs16/
   - CS2: https://cs16-go.ru/build/counter-strike-2/cs2-s-chitami-aim-wh
3. Исправлена работа HTML-разметки (parse_mode=ParseMode.HTML) и проверка ссылок в админке.
4. Добавлен список всех ресурсов с ID в админ-панели (/admin или кнопка «⚙️ Admin panel» для администратора).

Запуск:
1. Установите зависимости: pip install -r requirements.txt
2. Скопируйте .env.example в .env (или оставьте/поменяйте токен и ADMIN_ID).
3. Запустите: python main.py
