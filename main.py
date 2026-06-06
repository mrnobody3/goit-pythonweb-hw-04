import argparse
import asyncio
import logging

from aiopath import AsyncPath
import aiofiles
import aiofiles.os

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """Створює та обробляє аргументи командного рядка."""
    parser = argparse.ArgumentParser(
        description="Асинхронно сортує файли за розширенням."
    )
    parser.add_argument(
        "source",
        type=str,
        help="Шлях до вихідної папки (source folder).",
    )
    parser.add_argument(
        "output",
        type=str,
        help="Шлях до цільової папки (output folder).",
    )
    return parser.parse_args()


async def read_folder(source: AsyncPath, output: AsyncPath) -> None:
    """Рекурсивно читає всі файли у вихідній папці та запускає їх копіювання."""
    tasks = []
    async for path in source.iterdir():
        if await path.is_dir():
            tasks.append(read_folder(path, output))
        elif await path.is_file():
            tasks.append(copy_file(path, output))

    if tasks:
        await asyncio.gather(*tasks)


async def copy_file(file: AsyncPath, output: AsyncPath) -> None:
    """Копіює файл у підпапку цільової папки на основі його розширення."""
    try:
        extension = file.suffix.lstrip(".").lower() or "no_extension"
        target_dir = output / extension
        await target_dir.mkdir(parents=True, exist_ok=True)

        target_file = target_dir / file.name

        async with aiofiles.open(file, "rb") as src:
            async with aiofiles.open(target_file, "wb") as dst:
                while chunk := await src.read(1024 * 1024):
                    await dst.write(chunk)

        logger.info("Скопійовано: %s -> %s", file, target_file)
    except OSError as exc:
        logger.error("Помилка копіювання файлу %s: %s", file, exc)


async def main() -> None:
    """Головна асинхронна точка входу."""
    args = parse_args()
    source = AsyncPath(args.source)
    output = AsyncPath(args.output)

    if not await source.is_dir():
        logger.error("Вихідна папка не існує або не є директорією: %s", source)
        return

    await output.mkdir(parents=True, exist_ok=True)
    await read_folder(source, output)
    logger.info("Сортування завершено.")


if __name__ == "__main__":
    asyncio.run(main())
