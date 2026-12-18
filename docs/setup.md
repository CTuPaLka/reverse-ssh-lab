# От двух компьютеров до первой команды через туннель

Цель — запустить на Mac `ssh lab-linux hostname` и получить имя Linux-системы. Сначала проверьте всё при физическом доступе к обеим машинам. Используйте отдельную разрешённую сеть Tailscale. Для рабочей техники согласуйте подключение с администратором.

## 1. Подготовьте оба конца

На Mac включите **Настройки системы → Основные → Общий доступ → Удалённый вход** только для нужного пользователя. Проверьте `whoami`. Нужен штатный сервер OpenSSH. Не включайте полный доступ к диску. Не создавайте правила проброса на роутере.

В Ubuntu под WSL2 проверьте `ps -p 1 -o comm=`. Службе требуется systemd. Если он выключен, следуйте [инструкции Microsoft](https://learn.microsoft.com/windows/wsl/systemd) при локальном доступе. Не останавливайте единственную удалённую сессию. Оставьте WSL в NAT. На чистой Ubuntu установите сервер и инструменты

```bash
sudo apt update
sudo apt install openssh-server openssh-client python3 git
sudo systemctl enable --now ssh
sudo sshd -T | grep -E '^(port|listenaddress|pubkeyauthentication) '
whoami
```

Убедитесь, что сервер доступен на loopback. Для выделенного стенда ограничьте слушатели Linux локальным интерфейсом. Учитывайте socket activation в Ubuntu и автоматическую публикацию localhost в Windows. Не создавайте входящее правило Windows Firewall. На Mac проверьте фактический слушатель Remote Login через `sudo lsof -nP -iTCP -sTCP:LISTEN` и настройки общего доступа.

Выполните на Mac и в Ubuntu

```sh
git clone https://github.com/CTuPaLka/reverse-ssh-lab.git
cd reverse-ssh-lab
mkdir -p ~/.ssh
chmod 700 ~/.ssh
```

Дальше все относительные пути идут от корня проекта. Для PowerShell откройте отдельную копию проекта в Windows. Требуется Python 3.9+ на машинах, где запускается генератор.

## 2. Поднимите приватную сеть

Установите [Tailscale](https://tailscale.com/download) на Windows и Mac (standalone). Подтвердите расширение на Mac. Войдите в одну сеть на обоих устройствах. Не подключайте exit node и не объявляйте маршруты. Второй клиент внутри WSL для этой схемы не нужен.

Перед изменениями запишите исходные настройки DNS и маршрутов клиентов. Если вы зависите от маршрутов других устройств в этой сети, сначала оцените последствия их отключения. На новом стенде выполните на Mac

```sh
./infra/macos/setup-vpn.sh --apply
```

В Windows PowerShell

```powershell
.\infra\windows\Setup-Vpn.ps1 -Apply
```

Без параметров оба скрипта показывают состояние. С параметром применения клиенты перестают принимать DNS и маршруты подсетей из Tailscale. Сохраните локально два выведенных IPv4. Для работы до входа в Windows можно отдельно выбрать `-Apply -Unattended` с разрешения владельца устройства. [Run Unattended](https://tailscale.com/docs/how-to/run-unattended) не запускает Ubuntu.

Из WSL проверьте, что Windows interop доступен

```bash
"/mnt/c/Program Files/Tailscale/tailscale.exe" ip -4
```

Ожидается тот же IPv4, что в PowerShell. Если диск смонтирован иначе, скорректируйте путь в шаблоне и в lab-tunnel до генерации.

## 3. Подставьте локальные значения

На Mac и в WSL создайте идентичный локальный файл. Не отправляйте его в Git. В новом клоне

```sh
umask 077
mkdir -p local
cp -n settings.example.json local/settings.json
${EDITOR:-nano} local/settings.json
```

| Поле | Что вписать |
|---|---|
| mac_vpn, windows_vpn | IPv4 из соответствующего клиента, строки в кавычках |
| mac_lan | Оставьте пустую строку. Для резерва задайте частный IPv4 Mac в доверенной LAN |
| mac_user, linux_user | Результаты whoami на Mac и в Ubuntu |
| mac_ssh | Действующий порт Remote Login на Mac |
| linux_ssh | Порт SSH-сервера внутри Ubuntu |
| local_entry | Свободный непривилегированный порт на Mac для редактора |

Три порта задайте целыми числами без кавычек вместо null. Убедитесь через lsof, что local_entry свободен. Выполните в обоих клонах

```sh
python3 render.py
git status --short
```

В generated появятся три файла. Они и local исключены из Git. Генератор не изменяет системные настройки. Не запускайте его с sudo.

## 4. Ограничьте доступ в Tailscale

Сохраните исходную политику в закрытом месте вне репозитория. В [панели Access Controls](https://login.tailscale.com/admin/acls) откройте JSON editor. Посмотрите generated/tailscale/grant.json. В выделенной сети для двух устройств замените общее разрешение в массиве grants сгенерированным объектом из этого массива. Сохраните остальные нужные разделы. Проверьте старые acls и grants — разрешения суммируются. Добавление узкого правила рядом с разрешением всем ничего не ограничит. В общей сети согласуйте изменения с администратором.

В Preview rules проверьте направление Windows → Mac на TCP mac_ssh и отсутствие обратного разрешения. Здесь используется обычный OpenSSH. Раздел Tailscale SSH для этой схемы не нужен. Редактор и приложения используют существующий поток. Правила tailnet не ограничивают подключения по обычному Wi-Fi. [Справка по grants](https://tailscale.com/docs/features/access-control/grants).

## 5. Подготовьте две пары ключей

Пропустите генерацию, если соответствующий файл уже есть. На Mac

```sh
ssh-keygen -t ed25519 -f ~/.ssh/lab_to_linux
ssh-add ~/.ssh/lab_to_linux
```

В WSL

```sh
ssh-keygen -t ed25519 -f ~/.ssh/lab_to_mac
ssh-add ~/.ssh/lab_to_mac
```

Используйте разрешённый агент ключей. Если агент не запущен, для интерактивного теста выполните `eval "$(ssh-agent -s)"` перед ssh-add. Агент терминала может быть недоступен службе.

Перенесите **только содержимое файлов .pub** доверенным способом. Добавьте публичный ключ Mac отдельной строкой в ~/.ssh/authorized_keys Linux. Публичный ключ из WSL добавьте на Mac в такой форме, заменив ENTRY на число и KEY на всю публичную строку

```text
restrict,port-forwarding,command="/usr/bin/false",permitlisten="127.0.0.1:ENTRY" KEY
```

Эта строка ограничивает адрес обратного слушателя и запрещает интерактивную команду. Для ограничения прямых пробросов используйте выделенную учётную запись с серверным ограничением AllowTcpForwarding remote. Не меняйте глобальную политику общего SSH-сервера.

На обеих машинах выполните `chmod 600 ~/.ssh/authorized_keys`. Приватные ключи остаются на своих устройствах.

### Закрепите идентичность серверов

На каждой машине получите отпечаток локально через `sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. Если используется другой ключ, выберите реально включённый тип. Передайте только открытые серверные ключи по доверенному каналу и сравните отпечатки через `ssh-keygen -lf ПОЛУЧЕННЫЙ_ФАЙЛ`. При совпадении добавьте в ~/.ssh/known_hosts по одной строке следующего вида

- В Ubuntu — `lab-mac ТИП_КЛЮЧА ПУБЛИЧНАЯ_ЧАСТЬ_MAC`.
- На Mac — `lab-linux ТИП_КЛЮЧА ПУБЛИЧНАЯ_ЧАСТЬ_LINUX`.

Это отдельные серверные ключи. Для них не подходят пользовательские ключи из предыдущего шага. При несовпадении остановитесь.

## 6. Проверьте вручную

В WSL, оставив терминал открытым

```sh
ssh -F generated/wsl/ssh.conf -NT lab-overlay
```

Отсутствие приглашения ожидаемо. На Mac в другом терминале

```sh
ssh -F generated/macos/ssh.conf lab-linux hostname
```

Сравните ответ с hostname в Ubuntu. Проверьте через lsof, что слушатель local_entry привязан только к 127.0.0.1. При доступности с других интерфейсов остановите тест и проверьте GatewayPorts на Mac. Завершите тестовый процесс Ctrl+C в WSL. Для VS Code укажите путь к generated/macos/ssh.conf в Remote.SSH: Config File либо подключите файл через Include в начале своего SSH-конфига с учётом уже существующих правил. Выберите lab-linux.

## 7. Запустите службу в WSL

Проверьте, что отдельные файлы lab.conf, lab-tunnel и reverse-ssh@.service ещё не заняты. Для нового стенда

```bash
install -Dm600 generated/wsl/ssh.conf ~/.ssh/lab.conf
install -Dm755 infra/wsl/lab-tunnel ~/.local/bin/lab-tunnel
install -Dm644 infra/wsl/reverse-ssh@.service ~/.config/systemd/user/reverse-ssh@.service
systemctl --user daemon-reload
systemctl --user start reverse-ssh@overlay
journalctl --user -u reverse-ssh@overlay -n 20
```

Повторите команду hostname с Mac. Если агент доступен только в текущем терминале, для теста импортируйте его сокет через `systemctl --user import-environment SSH_AUTH_SOCK` и запустите службу заново. Для автономной работы нужен доступный после запуска одобренный агент. Не сохраняйте пароль в юните. При ошибках аутентификации остановите службу, чтобы прекратить повторы.

Только после успешной проверки выполните `systemctl --user enable reverse-ssh@overlay`. При необходимости администратор может включить linger для пользователя. Linger работает внутри уже запущенной WSL. Для старта после входа в Windows создайте в Планировщике задачу от своего пользователя при входе с программой wsl.exe и аргументами `-d Ubuntu --exec /usr/bin/sleep infinity`. Уточните имя через `wsl -l -q`. Запретите параллельные экземпляры. Если уже есть механизм запуска, не дублируйте его.

Далее — [проверки, резервный маршрут и откат](operations.md).
