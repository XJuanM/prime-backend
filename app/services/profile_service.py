import logging

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.domain.enums.user_role import Roles
from app.infrastructure.storage.cloudinary_storage import (
    delete_avatar,
    upload_avatar,
)
from app.models.usuarios import User
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.services.user_service import (
    UserNotFoundError,
    UserPermissionError,
    UserService,
    UserServiceError,
)

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


class ProfilePhotoError(UserServiceError):
    """Error al subir o eliminar la foto de perfil (se responde como 400)."""


class ProfileService:

    @staticmethod
    def get_profile(db: Session, current_user: User) -> ProfileResponse:
        user = UserService.get_user(db, current_user.id)

        return ProfileResponse.model_validate(user)

    @staticmethod
    def update_profile(
        db: Session,
        current_user: User,
        data: ProfileUpdate,
    ) -> ProfileResponse:

        # Siempre se edita al usuario autenticado: no se recibe ningún id.
        user = UserService.get_user(db, current_user.id)

        # exclude_unset: solo cambia lo que el usuario envió explícitamente.
        changes = data.model_dump(exclude_unset=True)
        client_changes = changes.pop("client_profile", None)

        # Validar permisos ANTES de modificar nada.
        if client_changes:
            if user.role != Roles.CLIENTE:
                raise UserPermissionError(
                    "Solo los clientes tienen perfil de cliente."
                )

            if user.client_profile is None:
                raise UserNotFoundError(
                    "No se encontró tu perfil de cliente."
                )

            for field, value in client_changes.items():
                setattr(user.client_profile, field, value)

                # La dirección vive también en usuarios.direccion, que es
                # la que se lee primero en el GET.
                if field == "address":
                    user.direccion = value

        for field, value in changes.items():
            setattr(user, field, value)

        try:
            db.commit()
            db.refresh(user)

        except Exception:
            db.rollback()
            raise

        return ProfileResponse.model_validate(user)

    @staticmethod
    def update_photo(
        db: Session,
        current_user: User,
        file: UploadFile,
    ) -> ProfileResponse:

        if file.content_type not in ALLOWED_IMAGE_TYPES:
            raise ProfilePhotoError(
                "Solo se permiten imágenes JPG, PNG o WEBP."
            )

        # Medir el tamaño sin cargar el archivo completo en memoria.
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)

        if size > MAX_IMAGE_BYTES:
            raise ProfilePhotoError("La imagen no puede superar 2 MB.")

        user = UserService.get_user(db, current_user.id)

        try:
            user.foto_url = upload_avatar(file.file, user.id)
        except Exception:
            logger.exception("Error subiendo la foto a Cloudinary")
            raise ProfilePhotoError(
                "No se pudo subir la imagen. Intenta de nuevo."
            )

        try:
            db.commit()
            db.refresh(user)

        except Exception:
            db.rollback()
            raise

        return ProfileResponse.model_validate(user)

    @staticmethod
    def delete_photo(db: Session, current_user: User) -> ProfileResponse:
        user = UserService.get_user(db, current_user.id)

        if user.foto_url:
            try:
                delete_avatar(user.id)
            except Exception:
                # Si Cloudinary falla, igual se limpia la referencia en la BD.
                pass

            user.foto_url = None

            try:
                db.commit()
                db.refresh(user)

            except Exception:
                db.rollback()
                raise

        return ProfileResponse.model_validate(user)
