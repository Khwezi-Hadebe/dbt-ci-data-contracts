from sadc_wdi.config import DatabaseSettings, load_database_settings


def test_defaults_when_environment_is_empty() -> None:
    settings = load_database_settings(env={})

    assert settings == DatabaseSettings(
        host="localhost", port=5432, user="postgres", password="", dbname="dbt_ci_data_contracts"
    )


def test_conninfo_leaves_out_an_empty_password() -> None:
    settings = load_database_settings(env={"PGUSER": "ziyanda", "PGPORT": "5433"})

    assert settings.conninfo() == (
        "host=localhost port=5433 user=ziyanda dbname=dbt_ci_data_contracts"
    )


def test_conninfo_includes_a_password_when_set() -> None:
    settings = load_database_settings(env={"PGPASSWORD": "secret"})

    assert settings.conninfo().endswith("password=secret")
