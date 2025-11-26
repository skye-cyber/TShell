import click
from ..server.server import SecureCommServer
from ..client.client import main as client


@click.group()
@click.version_option()
def cli():
    """SecureComms- A secure terminal communication utility"""
    pass


@cli.command()
@click.argument('startclient', is_flag=True, help="Start a client")
def startclient():
    client()


@cli.command()
@click.argument('runserver', is_flag=True, help="Start server")
def runserver():
    server = SecureCommServer()
    server.start()


if __name__ == "__main__":
    cli()
