from backend.paths import data_root, resource_root


def app_root():
    return resource_root()


def log_root():
    path = data_root() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path
