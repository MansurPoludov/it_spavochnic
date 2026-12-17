"""Хранение загруженных файлов в Cloudinary (включается переменной CLOUDINARY_URL)."""
import os

import cloudinary.uploader
import cloudinary.utils
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.crypto import get_random_string
from django.utils.deconstruct import deconstructible

VIDEO_EXT = ('.mp4', '.webm')
PREFIX = 'it_spravochnik/'


def _split(name):
    public_id, ext = os.path.splitext(name)
    kind = 'video' if ext.lower() in VIDEO_EXT else 'image'
    return PREFIX + public_id, ext.lstrip('.').lower(), kind


@deconstructible
class CloudinaryStorage(Storage):
    def get_available_name(self, name, max_length=None):
        # Случайный хвост защищает от совпадения имён; длину ограничивает поле в базе
        root, ext = os.path.splitext(name.replace('\\', '/'))
        return f'{root[:(max_length or 100) - len(ext) - 9]}_{get_random_string(8)}{ext.lower()}'

    def _save(self, name, content):
        public_id, _, kind = _split(name)
        content.seek(0)
        cloudinary.uploader.upload(content, public_id=public_id, resource_type=kind)
        return name

    def url(self, name):
        # Старые файлы, лежащие в репозитории, по-прежнему отдаются из папки media
        local = FileSystemStorage()
        if local.exists(name):
            return local.url(name)
        public_id, ext, kind = _split(name)
        return cloudinary.utils.cloudinary_url(public_id, resource_type=kind, format=ext, secure=True)[0]

    def exists(self, name):
        return False

    def size(self, name):
        # Размер проверяется при загрузке; у уже сохранённых файлов не запрашиваем
        return 0

    def delete(self, name):
        public_id, _, kind = _split(name)
        cloudinary.uploader.destroy(public_id, resource_type=kind)