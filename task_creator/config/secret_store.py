import keyring
import keyring.errors

SERVICE = "task-creator"


def set_secret(key: str, value: str) -> None:
    keyring.set_password(SERVICE, key, value)


def get_secret(key: str) -> str | None:
    return keyring.get_password(SERVICE, key)


def delete_secret(key: str) -> None:
    try:
        keyring.delete_password(SERVICE, key)
    except keyring.errors.PasswordDeleteError:
        pass
