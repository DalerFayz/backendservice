from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import NetworkServer, NetworkClientConfig, User
from app.models.enums import ServerStatus, SubscriptionStatus
from app.services.network_api import NetworkAPI, NetworkAPIError


class ProvisioningError(RuntimeError):
    pass


def _select_server(db: Session) -> NetworkServer | None:
    servers = (
        db.query(NetworkServer)
        .filter(NetworkServer.status == ServerStatus.active)
        .all()
    )
    if not servers:
        return None

    best = None
    best_count = None
    for server in servers:
        active_count = (
            db.query(User)
            .filter(
                User.server_id == server.id,
                User.subscription_status.in_([
                    SubscriptionStatus.active,
                    SubscriptionStatus.trial,
                ]),
            )
            .count()
        )
        if server.user_limit and active_count >= server.user_limit:
            continue
        if best is None or active_count < best_count:
            best = server
            best_count = active_count

    return best


def provision_user(db: Session, user: User) -> NetworkClientConfig:
    if user.server_id is None:
        server = _select_server(db)
        if not server:
            raise ProvisioningError("No active server available")
        user.server_id = server.id
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        server = db.query(NetworkServer).filter(NetworkServer.id == user.server_id).first()
        if not server:
            raise ProvisioningError("Server not found")

    base_url = f"http://{server.address}:{server.api_port}"
    api = NetworkAPI(base_url, server.username, server.password)

    last_exc: Exception | None = None
    for _ in range(settings.network_provision_retries):
        try:
            config_data = api.create_client(user.telegram_id)
            existing = db.query(NetworkClientConfig).filter_by(user_id=user.id).first()
            if existing:
                existing.config_data = config_data
                existing.issued_at = datetime.utcnow()
                db.add(existing)
                db.commit()
                db.refresh(existing)
                return existing

            config = NetworkClientConfig(
                user_id=user.id,
                server_id=server.id,
                config_data=config_data,
            )
            db.add(config)
            db.commit()
            db.refresh(config)
            return config
        except NetworkAPIError as exc:
            last_exc = exc

    raise ProvisioningError(str(last_exc) if last_exc else "Provisioning failed")


def revoke_user(db: Session, user: User) -> None:
    if not user.server_id:
        return
    server = db.query(NetworkServer).filter(NetworkServer.id == user.server_id).first()
    if not server:
        return

    api = NetworkAPI(f"http://{server.address}:{server.api_port}", server.username, server.password)
    try:
        api.delete_client(user.telegram_id)
    except NetworkAPIError:
        pass

    config = db.query(NetworkClientConfig).filter_by(user_id=user.id).first()
    if config:
        db.delete(config)
        db.commit()
