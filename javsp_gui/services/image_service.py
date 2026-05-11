"""
图像服务 - 封面图片处理

提供图片加载、缩放、下载等功能
"""

import os
import logging
from typing import Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class ImageService:
    """图像服务类"""

    # 支持的图片格式
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}

    @staticmethod
    def load_and_resize(
        image_path: str,
        max_width: int = 300,
        max_height: int = 450
    ):
        """
        加载并缩放图片

        Args:
            image_path: 图片文件路径
            max_width: 最大宽度（像素）
            max_height: 最大高度（像素）

        Returns:
            ImageTk.PhotoImage 对象

        Raises:
            FileNotFoundError: 图片文件不存在
            Exception: 图片加载失败
        """
        from PIL import Image, ImageTk

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        # 打开图片
        img = Image.open(image_path)

        # 转换为 RGB 模式（处理 PNG 透明通道等）
        if img.mode in ('RGBA', 'LA', 'P'):
            # 创建白色背景
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # 计算缩放比例（保持宽高比）
        ratio = min(max_width / img.width, max_height / img.height)
        ratio = min(ratio, 1.0)  # 不放大图片

        if ratio < 1.0:
            new_size = (int(img.width * ratio), int(img.height * ratio))
            # 使用 LANCZOS 高质量缩放
            img_resized = img.resize(new_size, Image.LANCZOS)
        else:
            img_resized = img

        # 转换为 PhotoImage
        photo = ImageTk.PhotoImage(img_resized)

        logger.debug(f"图片加载成功: {image_path} ({img_resized.width}x{img_resized.height})")

        return photo

    @staticmethod
    def download_cover(
        url: str,
        save_path: str,
        timeout: int = 30,
        headers: Optional[dict] = None
    ) -> bool:
        """
        下载封面图片

        Args:
            url: 图片 URL
            save_path: 保存路径
            timeout: 超时时间（秒）
            headers: 请求头（可选）

        Returns:
            是否成功
        """
        import requests

        try:
            # 确保保存目录存在
            save_dir = os.path.dirname(save_path)
            if save_dir:
                os.makedirs(save_dir, exist_ok=True)

            # 设置默认请求头
            if headers is None:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                                  'AppleWebKit/537.36 (KHTML, like Gecko) '
                                  'Chrome/120.0.0.0 Safari/537.36'
                }

            logger.info(f"下载封面: {url}")

            response = requests.get(url, timeout=timeout, headers=headers)
            response.raise_for_status()

            # 检查内容类型是否为图片
            content_type = response.headers.get('Content-Type', '')
            if not content_type.startswith('image/'):
                logger.warning(f"URL 返回的不是图片: {content_type}")
                return False

            # 保存图片
            with open(save_path, 'wb') as f:
                f.write(response.content)

            logger.info(f"封面下载成功: {save_path}")
            return True

        except requests.exceptions.Timeout:
            logger.error(f"下载超时: {url}")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"下载失败: {url} - {e}")
            return False
        except Exception as e:
            logger.error(f"保存图片失败: {save_path} - {e}", exc_info=True)
            return False

    @staticmethod
    def get_cover_save_path(dvdid: str, cover_dir: str = "covers") -> str:
        """
        生成封面保存路径

        Args:
            dvdid: 影片番号
            cover_dir: 封面保存目录

        Returns:
            完整的文件路径
        """
        # 清理番号中的非法字符
        safe_dvdid = "".join(c for c in dvdid if c.isalnum() or c in '-_')
        filename = f"{safe_dvdid}.jpg"
        return os.path.join(cover_dir, filename)

    @staticmethod
    def ensure_cover_dir(cover_dir: str = "covers") -> str:
        """
        确保封面目录存在

        Args:
            cover_dir: 封面目录路径

        Returns:
            目录路径
        """
        os.makedirs(cover_dir, exist_ok=True)
        return cover_dir

    @staticmethod
    def delete_cover(cover_path: str) -> bool:
        """
        删除封面文件

        Args:
            cover_path: 封面文件路径

        Returns:
            是否成功删除
        """
        try:
            if os.path.exists(cover_path):
                os.remove(cover_path)
                logger.info(f"封面已删除: {cover_path}")
                return True
            return False
        except Exception as e:
            logger.error(f"删除封面失败: {cover_path} - {e}")
            return False

    @staticmethod
    def get_image_dimensions(image_path: str) -> Optional[Tuple[int, int]]:
        """
        获取图片尺寸

        Args:
            image_path: 图片文件路径

        Returns:
            (宽度, 高度) 或 None（如果失败）
        """
        try:
            from PIL import Image
            with Image.open(image_path) as img:
                return img.size
        except Exception as e:
            logger.error(f"获取图片尺寸失败: {image_path} - {e}")
            return None

    @staticmethod
    def is_valid_image(image_path: str) -> bool:
        """
        验证图片文件是否有效

        Args:
            image_path: 图片文件路径

        Returns:
            是否是有效图片
        """
        try:
            from PIL import Image
            with Image.open(image_path) as img:
                img.verify()
            return True
        except Exception:
            return False

    @staticmethod
    def convert_to_jpg(image_path: str, output_path: Optional[str] = None) -> Optional[str]:
        """
        将图片转换为 JPG 格式

        Args:
            image_path: 输入图片路径
            output_path: 输出路径（默认为同名 .jpg 文件）

        Returns:
            输出文件路径，或 None（失败）
        """
        try:
            from PIL import Image

            if output_path is None:
                base = os.path.splitext(image_path)[0]
                output_path = f"{base}.jpg"

            with Image.open(image_path) as img:
                # 转换为 RGB
                if img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')

                # 保存为 JPG
                img.save(output_path, 'JPEG', quality=90)

            logger.info(f"图片转换成功: {image_path} -> {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"图片转换失败: {image_path} - {e}", exc_info=True)
            return None
