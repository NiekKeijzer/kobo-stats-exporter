from kobo.config import Config, config_factory


def cli() -> None:
    config = config_factory(Config)
    print(config)


if __name__ == "__main__":
    cli()
