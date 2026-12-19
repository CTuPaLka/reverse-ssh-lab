"""Interactive setup. The only output is a private settings file."""
import json
from render import ROOT, render


def ask(prompt):
    return input(prompt + " > ").strip()


def main():
    path = ROOT / "local/settings.json"
    if path.exists():
        raise SystemExit("Файл local/settings.json уже есть. Отредактируйте его вручную.")
    data = {}
    for key, label in [
        ("mac_vpn", "Tailscale IPv4 на Mac"),
        ("windows_vpn", "Tailscale IPv4 на Windows"),
        ("mac_lan", "Частный IPv4 Mac в домашней сети (Enter — только VPN)"),
        ("mac_user", "Имя пользователя macOS"),
        ("linux_user", "Имя пользователя Ubuntu"),
        ("mac_ssh", "Порт SSH на Mac"),
        ("linux_ssh", "Порт SSH в Ubuntu"),
        ("local_entry", "Свободный порт для редактора на Mac"),
    ]:
        answer = ask(label)
        data[key] = int(answer) if key in ("mac_ssh", "linux_ssh", "local_entry") else answer
    render(data)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with path.open("x") as out:
        path.chmod(0o600)
        json.dump(data, out, indent=2)
    print("Сохранено в local/settings.json. Далее выполните python3 render.py")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, EOFError) as error:
        raise SystemExit(f"Проверьте значения и повторите ввод: {error}")
