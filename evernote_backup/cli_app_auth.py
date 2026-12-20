import logging
from pathlib import Path

from evernote_backup.cli_app_auth_oauth import (
    evernote_login_oauth_desktop,
    evernote_login_oauth_import,
    evernote_login_oauth_mcp,
)
from evernote_backup.cli_app_auth_password import evernote_login_password
from evernote_backup.cli_app_util import is_output_to_terminal
from evernote_backup.errors import EvernoteAuthError, ProgramTerminatedError
from evernote_backup.evernote_client import EvernoteClient
from evernote_backup.evernote_client_sync import EvernoteClientSync
from evernote_backup.evernote_client_util_ssl import get_cafile_path

logger = logging.getLogger(__name__)


def get_sync_client(
    auth_token: str,
    backend: str,
    network_error_retry_count: int,
    use_system_ssl_ca: bool,
    max_chunk_results: int,
    jwt_token: str | None = None,
) -> EvernoteClientSync:
    logger.info(f"Authorizing monolith token, {backend} backend...")

    cafile = get_cafile_path(use_system_ssl_ca)

    client = EvernoteClientSync(
        token=auth_token,
        backend=backend,
        network_error_retry_count=network_error_retry_count,
        cafile=cafile,
        max_chunk_results=max_chunk_results,
        jwt_token=jwt_token,
    )

    try:
        client.verify_token()
    except EvernoteAuthError as e:
        raise ProgramTerminatedError(e)

    logger.info(f"Successfully authenticated as {client.user}!")

    # With OAuth2 the monolith token is short-lived and refreshed automatically,
    # login expiration is reported from the refresh token instead.
    if jwt_token is None:
        logger.info(f"Current login expires at {client.token.expiration_human}.")  # type: ignore
    else:
        logger.debug(f"Monolith token expires at {client.token.expiration_human}.")  # type: ignore

    return client


def get_auth_token(
    auth_user: str | None,
    auth_password: str | None,
    auth_oauth_port: int,
    auth_oauth_host: str,
    backend: str,
    network_retry_count: int,
    use_system_ssl_ca: bool,
    custom_api_data: str | None,
    oauth_method: str = "desktop",
    oauth_en_user: str | None = None,
    oauth_en_config_dir: Path | None = None,
) -> str:
    logger.info("Logging in to Evernote...")

    cafile = get_cafile_path(use_system_ssl_ca)

    if backend.startswith("china"):
        logger.info("Using password authentication...")

        return evernote_login_password(
            auth_user=auth_user,
            auth_password=auth_password,
            backend=backend,
            network_retry_count=network_retry_count,
            cafile=cafile,
            custom_api_data=custom_api_data,
        )

    if oauth_method == "import":
        logger.info(
            "Importing OAuth refresh token from Evernote Desktop Client session..."
        )
        return evernote_login_oauth_import(
            user_id=oauth_en_user,
            config_dir=oauth_en_config_dir,
        )

    if not is_output_to_terminal():
        raise ProgramTerminatedError("OAuth requires user input!")

    if oauth_method == "mcp":
        logger.info("Using MCP OAuth authentication...")
        return evernote_login_oauth_mcp(backend, auth_oauth_port, auth_oauth_host)

    logger.info("Using Desktop OAuth authentication (paste redirect URL)...")
    return evernote_login_oauth_desktop(backend)


def get_ping_client(
    backend: str,
    network_error_retry_count: int,
    use_system_ssl_ca: bool,
) -> EvernoteClient:
    cafile = get_cafile_path(use_system_ssl_ca)

    return EvernoteClient(
        backend=backend,
        network_error_retry_count=network_error_retry_count,
        cafile=cafile,
    )
