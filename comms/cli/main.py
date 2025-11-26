import sys
import click
from ..server.server import SecureCommServer
from ..server.user_manager import UserManager
from ..client.client import main as client_manager


@click.group()
@click.version_option()
def cli():
    """SecureComms- A secure terminal communication utility"""
    pass


@cli.command()
@click.option('--register', is_flag=True, help="Register new user.")
@click.option('--login', is_flag=True, help="Start a client")
def client(register, login):
    if register:
        client_manager(True)
    else:
        client_manager()


@cli.command()
# @click.option('--runserver', is_flag=True, help="Start server")
def runserver(*args):
    server = SecureCommServer()
    server.start()


if __name__ == "__main__":
    cli()
