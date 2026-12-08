# GL.iNet GL-MT3000 Beryl AX / ImmortalWrt PadavanOnly

Комплект сборки v1.3 для GL-MT3000 (SPI NAND / UBI), не для Huasifei WH3000 Pro eMMC. Это исходники автоматизации, не готовая прошивка. Полная компиляция и тесты на роутере не проводились; доступ из среды подготовки к GitHub отсутствует. Закрытый драйвер MediaTek на данном профиле требует проверки реальной сборкой и на устройстве. Не прошивайте непроверенный образ, если нет способа восстановления.

## Обновление существующего проекта до v1.3

Распакуйте этот полный архив поверх C:\gl-mt3000-build, заменив файлы. Удалите прежний неиспользуемый prepare-fan.py, если он остался. В UCRT64:

```bash
cd /c/gl-mt3000-build
rm -f prepare-fan.py
git add .
git commit -m "Use native PadavanOnly fancontrol v1.3"
git push origin main
```

Сначала запустите configure_only=true. При успехе повторите с configure_only=false. Исправление AWG и обработка известных циклов Kconfig из v1.2 сохранены. Настройки Wi-Fi, тема LuCI и список обязательных пакетов не менялись. Локальные тесты скриптов выполнены; запуск Actions и аппаратные тесты не выполнялись.

## 1. Загрузка в существующий репозиторий

Репозиторий: https://github.com/aapost/gl-mt3000-build

Распакуйте архив в отдельную папку, например C:\gl-mt3000-build. Установите Git for Windows (https://git-scm.com/download/win). В распакованной папке откройте Git Bash. Если репозиторий пустой:

```bash
git init -b main
git add .
git commit -m "GL-MT3000 PadavanOnly build v1.3"
git remote add origin https://github.com/aapost/gl-mt3000-build.git
git push -u origin main
```

При запросе авторизации войдите через браузер. Если Git требует имя и email автора, задайте их через git config user.name и git config user.email. Не отправляйте пароль, токен или ключи VPN в чат и не сохраняйте их в репозитории.

Если в репозитории уже есть коммиты, клонируйте его в другую папку, скопируйте туда содержимое ZIP, включая .github, .gitignore и .gitattributes, затем выполните git add ., git commit -m "Add MT3000 build", git push. Не используйте push --force. Убедитесь, что workflow находится в корне ветки по умолчанию по пути .github/workflows/build.yml.

Также можно загрузить файлы через GitHub Add file → Upload files. Проверьте вложенные пути и скрытую папку .github, при необходимости создайте workflow вручную. Не загружайте ZIP как единственный файл.

## 2. Предварительная проверка

1. Откройте https://github.com/aapost/gl-mt3000-build/actions . При необходимости включите Actions в Settings → Actions → General.
2. Выберите GL-MT3000 Beryl AX - PadavanOnly v1.3 → Run workflow.
3. Оставьте configure_only включённым, base_ref = openwrt-24.10-6.6, awg_ref = master. Выберите ветку по умолчанию.
4. Откройте запуск, job build, этап Build and verify. Скрипт проверяет профиль NAND/UBI, исходные версии пакетов, применяет изменения профиля, разрешает конфигурацию и проверяет обязательные пакеты.
5. При успехе в журнале ожидаются config: all required checks passed и Fancontrol: native PadavanOnly recipe verified before compilation. Убедитесь, что весь job завершился успешно. При известных прямых циклах Kconfig скрипт может убрать только невыбранные необязательные рецепты, затем повторяет defconfig. При оставшихся ошибках останавливается. В Summary → Artifacts скачайте GL-MT3000-build-diagnostics. На этом этапе BIN не создаётся.

## 3. Полная компиляция

Повторите Run workflow, снимите configure_only. Для фиксации исходников можно указать полные SHA src и awg из source-lock.txt вместо названий веток. Feeds остаются движущимися и их ревизии записываются при каждом запуске. SSClash привязан к тегу; Fancontrol берётся из штатного рецепта PadavanOnly выбранной ревизии; AWG проверяется по версиям, при расхождении сборка остановится. Стандартный runner Ubuntu 22.04, два потока, лимит 350 минут. Могут возникнуть ограничения диска, RAM и времени. Публичный репозиторий обычно позволяет использовать стандартные runners бесплатно; у приватного проверьте квоту и расходы. При ошибке параллельной компиляции предусмотрен повтор с одним потоком.

При успехе откройте Summary → Artifacts → GL-MT3000-firmware. Там ожидаются:

- *glinet_gl-mt3000-squashfs-sysupgrade.bin — только для совместимого GL-MT3000;
- .manifest — полный состав пакетов;
- SHA256SUMS — контрольные суммы;
- resolved.config, source-lock.txt, requested-packages.txt;
- image-metadata.json, device-profile.log, дополнительные buildinfo и initramfs при наличии.

Артефакты хранятся 14 дней. Скрипт проверяет пакеты, версии, метаданные и структуру sysupgrade; это не подтверждает работоспособность Wi-Fi, Ethernet или охлаждения. Если образ скомпилирован, но проверка не пройдена, сохраняется отдельный артефакт GL-MT3000-UNVERIFIED-do-not-flash; не прошивайте его. При ошибке скачайте GL-MT3000-build-diagnostics, в частности build.log, defconfig.log, resolved.config и source-lock.txt. Не убирайте проверки ради зелёного статуса.

## 4. Состав и отличия от WH3000 Pro

Список обязательных пакетов — packages.txt. Базовые пакеты и зависимости из defconfig могут дополнительно попасть в образ. Используется профиль glinet_gl-mt3000, mediatek/filogic, Linux 6.6. Скрипт исключает штатные открытые радиопакеты mt7915e/firmware и запрашивает закрытые mt_wifi, WARP, HNAT, TurboACC. Это экспериментальная адаптация, а не официально проверенный профиль PadavanOnly с закрытым Wi-Fi. Device Tree и NAND-разметка не заменяются разметкой Huasifei. Если закрытый драйвер несовместим с аппаратными данными MT3000, потребуется дополнительная адаптация.

SSClash 4.7.1-r1 (zerolabnet, не SSClash-Go), Firewall4/nftables TPROXY. Mihomo не встроен, загрузите движок ARM64 через интерфейс SSClash после настройки. AWG: модуль 3.1.20261113-02, утилиты 3.1.20260812, LuCI 3.1.1. WireGuard отдельным модулем. Русский LuCI; не все сторонние приложения переведены. Watchcat, WRTBWMon, LuCI Statistics. USB 3.0, UAS, ext4/FAT/exFAT. Внешние USB-модемы QMI/MBIM/ECM/RNDIS. Специфичный GPIO питания встроенного модема Huasifei не используется.

Fancontrol: используется только штатный package/luci-app-fancontrol/Makefile из PadavanOnly. Версия 1.0-r1 наблюдалась в предыдущем запуске. Сборка проверяет происхождение и совпадение версии в manifest с метаданными выбранного рецепта. Не изменяем штатный запуск службы и температурную политику. После первого запуска выполните mt3000-hw (только чтение датчиков и охлаждения), проверьте реальное вращение вентилятора при нагреве. Не меняйте критические температурные пороги; при перегреве прекратите нагрузку и проверьте охлаждение. Работоспособность на GL-MT3000 ещё не подтверждена.

Flow offload firewall по умолчанию отключается; настройки HNAT/TurboACC проверяйте отдельно. Перед SSClash и VPN отключите аппаратное ускорение, проверьте маршрутизацию, затем тестируйте по одному компоненту. HNAT может влиять на учёт трафика. SSClash/Watchcat предполагается настраивать вручную после первого запуска.

## 5. Перед установкой через sysupgrade

Текущая прошивка неизвестна. Не используйте образ от Huasifei, не изменяйте разметку и загрузчик. Сохраните резервную копию настроек, заводской образ и индивидуальные данные калибровок/MAC, заранее выясните процедуру восстановления GL-MT3000. Подключитесь по Ethernet. Для диагностики без записи:

```sh
ubus call system board
cat /etc/openwrt_release
cat /proc/mtd
cat /proc/partitions
cat /proc/cmdline
ubinfo -a
```

Если ubinfo отсутствует, достаточно остальных команд для первичного анализа. Сравните идентификатор board_name, NAND/UBI и загрузчик с профилем. Метаданные допускают glinet,gl-mt3000 либо glinet,mt3000-snand; это не означает автоматически совместимость любой заводской прошивки. Для перехода с заводской GL.iNet прошивки отдельно проверьте процедуру перехода. Не используйте sysupgrade -F.

Проверьте SHA256 в PowerShell:

```powershell
Get-FileHash .\*sysupgrade.bin -Algorithm SHA256
```

После копирования BIN в /tmp/firmware.bin на совместимой OpenWrt-подобной прошивке:

```sh
sysupgrade -T /tmp/firmware.bin
```

Только если проверка успешна, совместимость NAND/UBI и загрузчика подтверждена, есть резервные копии и способ восстановления:

```sh
sysupgrade -n /tmp/firmware.bin
```

В LuCI: System → Backup / Flash Firmware → Flash new firmware image, снимите Keep settings, не включайте Force upgrade. Не прерывайте питание. После перезагрузки уточните адрес шлюза через DHCP/ipconfig (PadavanOnly обычно использует 192.168.6.1, но это зависит от версии). Сразу установите пароль root. Проверьте Ethernet, оба диапазона Wi-Fi, охлаждение, USB, WG/AWG, SSClash и мониторинг. Не оставляйте устройство без наблюдения до проверки температуры.

## 6. Локальная сборка (опционально)

Ubuntu x86_64, обычный пользователь, 8–16 GB RAM, 60–100 GB диска, сеть. В каталоге проекта:

```bash
bash install-deps.sh
CONFIG_ONLY=1 bash build.sh
WORK_DIR="$PWD/work-full" OUT_DIR="$PWD/output-full" JOBS=4 bash build.sh
```

Используйте новый рабочий каталог для повторного запуска. Локальные smoke-тесты проверяют только логику скриптов, не компилируют исходники.

## Исходники

- https://github.com/padavanonly/immortalwrt-mt798x-6.6
- https://github.com/zerolabnet/SSClash/tree/v4.7.1
- https://github.com/2Grey/awg-openwrt
- https://github.com/bigmalloy/luci-app-fancontrol/tree/v3.1.3
- https://openwrt.org/toh/gl.inet/gl-mt3000
- https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow
