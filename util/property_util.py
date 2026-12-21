from configparser import ConfigParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PropertyUtil:
    @staticmethod
    def read():
        settings = ConfigParser(interpolation=None)
        settings.read([ROOT / "config/config.ini", ROOT / "config/local.ini"])
        return settings

    @staticmethod
    def connection_string(database=None):
        sql = PropertyUtil.read()["sql"]
        server = sql["server"]
        if sql["port"]:
            server += "," + sql["port"]
        return (
            f"DRIVER={{{sql['driver']}}};SERVER={server};DATABASE={database or sql['database']};"
            f"Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate={sql['trust_server_certificate']};"
        )
