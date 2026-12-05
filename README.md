# DMC2 Ledge Guard

Beta 0.1.0 · Devil May Cry HD Collection · Windows / Steam

Walk up to a ledge, stop at the edge, then jump off when you choose. This mod adds low collision barriers along exposed platform edges in 97 room files. Low steps and nearby walkable ground are left open where detected. It also widens the landing surface along the winding factory pipe that leads to the Blue Orb Fragment.

The Blue Orb pipe and ordinary platforms have been playtested. This beta extends the same treatment to a longer version of the factory pipe and widens two elevated strips in another room. These additions were checked against the collision mesh and still need gameplay feedback. Barriers are part of the level, so other actors can also encounter them.

## Install Python on Windows 10 or 11

1. Open **Start**, type **Microsoft Store** and open the app.
2. In the Store search box, type **Python 3.13**. Open the **Python 3.13** listing published by **Python Software Foundation**. Click **Get** or **Install** and wait for it to finish.
3. Press **Win + R**, type `cmd` and press **Enter**. In the window that opens, type `python --version` and press **Enter**. If it prints **Python 3.13.x**, you are ready. An existing Python 3.11 or newer also works.
4. If the command opens the Store again, finish the installation, close the command window and repeat step 3 in a new one. [Official Python installation guide](https://docs.python.org/3.13/using/windows.html#the-microsoft-store-package)

## Install the mod

1. Close DMC2. Right-click the downloaded mod ZIP, choose **Extract All** and click **Extract**. Keep approximately 1 GB free on the game drive.
2. In your Steam Library, right-click **Devil May Cry HD Collection** and choose **Manage → Browse local files**. In File Explorer, press **Alt + D**, then **Ctrl + C** to copy the game folder path.
3. Open the extracted mod folder and double-click **Install.cmd**. In the folder picker, paste the path with **Ctrl + V** into the **Folder** field and click **Select Folder**. The chosen folder should contain `dmc2.exe`.
4. Leave the installer window open until it says **Installed. Launch DMC2 normally.** You can now close it and start the game from Steam.
5. To uninstall, close DMC2, double-click **Restore.cmd**, choose the same game folder and wait for **Original archive restored.**

The installer checks the original Steam archive, builds the modified collision data locally and keeps the original as `data/dmc2/dmc2-0.nbz.before-edgewalls.bak`. Mods that replace this same archive need to be restored first. The camera mod is optional. No background program is required during play.

From a terminal, run `py -3 patch.py "D:\path\to\Devil May Cry HD Collection"`. For rollback, add `--restore`.

## По-русски

Мод останавливает персонажа у края платформы и позволяет спрыгнуть обычным прыжком. У извилистой трубы к синему фрагменту расширена поверхность для приземления. Этот маршрут проверен в игре. В бету также вошли длинный вариант трубы и две узкие площадки. Их геометрия проверена в файлах уровня.

### Как установить Python на Windows 10 или 11

1. Открой **Пуск**, введи **Microsoft Store** и открой найденное приложение.
2. В строке поиска магазина введи **Python 3.13**. Открой карточку **Python 3.13** и проверь имя издателя — **Python Software Foundation**.
3. Нажми **Получить** или **Установить**. Дождись окончания установки.
4. Проверь результат. Нажми **Win + R** (Win — клавиша с логотипом Windows), введи `cmd` и нажми **Enter**. В открывшемся окне введи `python --version` и снова нажми **Enter**. Ответ вида **Python 3.13.х** означает, что всё готово. Если Python уже установлен, подходит версия **3.11 или новее**.
5. Если вместо номера версии снова открылся магазин, проверь, что установка завершилась. Закрой командную строку, открой её заново и повтори проверку. [Инструкция от разработчиков Python](https://docs.python.org/3.13/using/windows.html#the-microsoft-store-package)

### Как поставить мод

1. Закрой DMC2. Нажми правой кнопкой на скачанный ZIP с модом, выбери **Извлечь всё… → Извлечь**. На диске с игрой понадобится около 1 ГБ свободного места.
2. Открой **Steam → Библиотека**. Нажми правой кнопкой на **Devil May Cry HD Collection** и выбери **Управление → Просмотреть локальные файлы**. Откроется папка игры. Нажми **Alt + D**, затем **Ctrl + C**, чтобы скопировать её адрес.
3. Вернись в распакованную папку мода и дважды нажми **Install.cmd**. Откроется окно выбора папки. В поле **Папка** внизу вставь адрес с помощью **Ctrl + V** и нажми **Выбор папки**. В выбранной папке должен лежать файл `dmc2.exe`.
4. Дождись сообщения **Installed. Launch DMC2 normally.** Теперь можно закрыть окно и запустить игру из Steam.
5. Чтобы убрать мод, закрой DMC2, дважды нажми **Restore.cmd** и выбери ту же папку игры. Сообщение **Original archive restored.** означает, что исходные уровни восстановлены.

Для отчёта о проблеме укажи персонажа, номер миссии и действие, при котором персонаж застрял или упал. Скриншот места поможет найти нужный участок.
