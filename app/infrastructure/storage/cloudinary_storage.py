import cloudinary
import cloudinary.uploader

from app.core.config import settings  # ajusta a tu ruta real

cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True,
)

AVATAR_FOLDER = "gym/avatars"


def upload_avatar(file_obj, user_id: int) -> str:
    """Sube/reemplaza la foto del usuario y devuelve la URL https."""
    result = cloudinary.uploader.upload(
        file_obj,
        folder=AVATAR_FOLDER,
        public_id=f"user_{user_id}",
        overwrite=True,
        invalidate=True,
        resource_type="image",
        allowed_formats=["jpg", "jpeg", "png", "webp"],
        transformation=[
            {"width": 400, "height": 400, "crop": "fill", "gravity": "face"},
            {"quality": "auto", "fetch_format": "auto"},
        ],
    )
    return result["secure_url"]


def delete_avatar(user_id: int) -> None:
    cloudinary.uploader.destroy(
        f"{AVATAR_FOLDER}/user_{user_id}", invalidate=True
    )