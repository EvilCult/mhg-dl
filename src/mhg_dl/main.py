import itertools
import os
import random
import sys
import time

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from mhg_dl.config import CHAPTER_URL
from mhg_dl.logger import log
from mhg_dl.manga_downloader import download_chapter, download_image
from mhg_dl.manga_fetcher import filter_chapter, get_chapter_image_urls, manga_fetch
from mhg_dl.manga_pack import pack_rar, pack_zip
from mhg_dl.manga_seacher import search_manga, show_manga_details
from mhg_dl.models import MangaInfo


def download_command(args) -> None:
    if log.verbose:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)

    manga: MangaInfo = manga_fetch(str(args.cid))
    if manga.title == "":
        log.error("Comic not found")
        return

    manga.chapters = filter_chapter(manga.chapters, args.type, args.skip, args.pick)

    title = manga.title
    author = manga.author
    manga_dir_name = f"{title} - {author}" if author else title

    root_dir = args.output if args.output != "./" else os.getcwd()
    download_dir = os.path.join(root_dir, manga_dir_name)
    os.makedirs(download_dir, exist_ok=True)

    if manga.cover:
        cover_path = os.path.join(download_dir, "cover.jpg")
        log.info(f"(ง •̀_•́)ง Downloading Cover: {manga.cover}")
        download_image(manga.cover, cover_path)

    for typ, chapters in manga.chapters.items():
        type_dir = os.path.join(download_dir, typ)
        os.makedirs(type_dir, exist_ok=True)

        for chapter_name, chapter_id in chapters.items():
            chapter_url = CHAPTER_URL.format(comic_id=manga.cid, chapter_id=chapter_id)

            # Random sleep
            seconds = random.uniform(0, 2)
            time.sleep(seconds)

            image_urls = get_chapter_image_urls(manga.cid, chapter_url)
            download_chapter(chapter_name, image_urls, type_dir)

    filetype = getattr(args, "filetype", "dir")
    if filetype in ("zip", "cbz"):
        log.info(f"\nPacking downloaded chapters as .{filetype} archives...")
        pack_zip(download_dir, filetype)
    elif filetype in ("rar", "cbr"):
        log.info(f"\nPacking downloaded chapters as .{filetype} archives...")
        pack_rar(download_dir, filetype)

    log.info(f"\n(*´Д｀)=3 Done! -->  {manga.title}")


def search_command(args) -> None:
    results = search_manga(args.query)
    if not results:
        log.info("No results found.")
        return

    table: Table = Table(title="Search Results", show_lines=True)
    table.add_column("ID", justify="center", style="blue")
    table.add_column("Title", justify="left", style="blue")
    table.add_column("Author", justify="center", style="blue")
    table.add_column("Year", justify="center", style="blue")
    table.add_column("Stat", justify="right", style="blue")

    for manga in results:
        table.add_row(manga.cid, manga.title, manga.author, manga.year, manga.stat)

    console: Console = Console()
    console.print(table)

    # log.info(
    #     f"[{manga.cid}] | {manga.title} ({manga.year}) - {manga.stat} - {manga.author}"
    # )
    #


def info_command(args) -> None:
    manga: MangaInfo = show_manga_details(args.cid)

    if manga.title is None:
        log.error("Comic not found.")
        return

    BLOCK_WHITH = 75
    items: list = []

    info_table: Table = Table(width=BLOCK_WHITH, show_header=False, show_lines=True)
    info_table.add_column("key", style="cyan", no_wrap=True)
    info_table.add_column("val", style="white")

    info_table.add_row("ID", str(manga.cid))
    info_table.add_row("Title", manga.title)
    info_table.add_row("Author", manga.author)
    info_table.add_row("Year", str(manga.year))
    info_table.add_row("Status", manga.stat)
    info_table.add_row("Cover", manga.cover)

    items.append(info_table)

    items.append(
        Panel(
            Text("Latest Release", justify="center", style="red"),
            width=BLOCK_WHITH,
            box=box.MINIMAL,
        )
    )

    for chap_type, chapters in manga.chapters.items():
        items.append(
            Panel(
                Text(f"{chap_type} - [Total:{len(chapters)}]", justify="center"),
                width=BLOCK_WHITH,
                box=box.SQUARE,
            )
        )
        table: Table = Table(
            box=box.SQUARE, width=BLOCK_WHITH, show_header=False, show_lines=True
        )
        for _ in range(5):
            table.add_column(justify="center")
        tmp_list = list(reversed(chapters.keys()))[:25]
        for batch in itertools.batched(tmp_list, 5):
            table.add_row(*batch)

        items.append(table)

    if "单行本" in manga.chapters:
        chap_type = "单行本"
    elif "单话":
        chap_type = "单话"
    else:
        chap_type = manga.chapters.keys()[0]

    shell_cmd = f"nohup mhg-dl get {manga.cid} -t {chap_type} -v -f cbz >mhg.log 2>&1 &"

    items.append(
        Panel(
            Text(
                f"Run the following command to download this comic in the background:\n{shell_cmd}",
                style="italic dim grey50",
            ),
            box=box.MINIMAL,
            width=BLOCK_WHITH,
        )
    )

    console: Console = Console()
    console.print(Group(*items))
    # log.info(f"ID     : {manga.cid}")
    # log.info(f"Title  : {manga.title}")
    # log.info(f"Author : {manga.author}")
    # log.info(f"Year   : {manga.year}")
    # log.info(f"Status : {manga.stat}")
    # log.info(f"Cover  : {manga.cover}")
    # log.info("Chapters: (latest 15 chapters)")
    # for chap_type, chapters in manga.chapters.items():
    #     log.info(f"- {chap_type} : [{len(chapters)}]")
    #     for chap_title in list(reversed(chapters.keys()))[:15]:
    #         log.info(f"  -- {chap_title}")
