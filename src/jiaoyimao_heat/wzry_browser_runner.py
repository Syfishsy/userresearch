from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import Any, Optional

from .crawler import CrawlConfig, JiaoyimaoCrawler
from .pipeline import (
    build_sample_batch_id,
    count_new_within_minutes,
    oldest_listing_age_minutes,
    summarize_daily_price_distribution,
    summarize_sample_hour,
)
from .storage import init_sqlite, save_snapshots_jsonl, save_snapshots_sqlite
from .timeparse import parse_relative_publish_time
from .wzry_runner import DEFAULT_WZRY_FULL_LATEST_URL, dedupe_snapshots


@dataclass
class WzryBrowserSamplingConfig:
    listing_url: str = DEFAULT_WZRY_FULL_LATEST_URL
    game_name: str = "\u738b\u8005\u8363\u8000"
    max_pages: int = 10
    min_loaded_batches_before_stop: int = 10
    ensure_latest_publish_sort: bool = True
    target_recent_window_minutes: int = 15
    output_jsonl: str = str(Path("data") / "wzry_samples.jsonl")
    output_sqlite: str = str(Path("data") / "wzry_samples.sqlite")
    output_summary_dir: str = str(Path("data") / "summaries")
    browser_executable: str = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    cdp_url: str | None = None
    user_data_dir: str | None = None
    profile_directory: str | None = None
    headless: bool = False
    manual_confirm: bool = True
    manual_grace_seconds: int = 30
    max_manual_wait_seconds: int = 300
    scroll_pause_ms: int = 2500
    stagnant_scroll_limit: int = 6


def run_wzry_browser_sampling(config: WzryBrowserSamplingConfig) -> dict[str, object]:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    collected_at = datetime.now()
    sample_batch_id = build_sample_batch_id(config.game_name, collected_at.strftime("%Y%m%dT%H%M%S"), 0)
    crawler = JiaoyimaoCrawler(CrawlConfig(game_name=config.game_name, listing_url=config.listing_url))
    loaded_batches: list[list[dict[str, Any]]] = []
    captured_snapshots_by_page: list[list[Any]] = []
    dom_snapshots_by_id: dict[str, Any] = {}

    def extract_goods_batch(payload: Any) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        data = payload.get("data")
        if not isinstance(data, dict):
            return []
        result = data.get("result")
        if not isinstance(result, dict):
            return []
        deliver_comps = result.get("deliverComps")
        if not isinstance(deliver_comps, list):
            return []
        goods_nodes: list[dict[str, Any]] = []
        for item in deliver_comps:
            if not isinstance(item, dict):
                continue
            data_node = item.get("data")
            if isinstance(data_node, dict) and crawler._looks_like_goods_node(data_node):
                goods_nodes.append(item)
        return goods_nodes

    with sync_playwright() as playwright:
        launch_args = ["--disable-blink-features=AutomationControlled"]
        if config.profile_directory:
            launch_args.append(f"--profile-directory={config.profile_directory}")

        context = None
        temp_user_data_dir = None
        should_close_context = True
        if config.cdp_url:
            browser = playwright.chromium.connect_over_cdp(config.cdp_url)
            context = browser.contexts[0] if browser.contexts else browser.new_context(viewport={"width": 1440, "height": 2200})
            page = context.pages[0] if context.pages else context.new_page()
            should_close_context = False
        elif config.user_data_dir:
            user_data_dir = os.path.expandvars(config.user_data_dir)
            temp_user_data_dir = _prepare_user_data_dir_copy(
                user_data_dir=user_data_dir,
                profile_directory=config.profile_directory,
            )
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=temp_user_data_dir,
                headless=config.headless,
                executable_path=config.browser_executable,
                args=launch_args,
                viewport={"width": 1440, "height": 2200},
            )
            page = context.pages[0] if context.pages else context.new_page()
        else:
            browser = playwright.chromium.launch(
                headless=config.headless,
                executable_path=config.browser_executable,
                args=launch_args,
            )
            context = browser.new_context(viewport={"width": 1440, "height": 2200})
            page = context.new_page()

        def on_response(response) -> None:
            if "getUnifiedGoodsList" not in response.url:
                return
            try:
                payload = response.json()
            except Exception:
                return
            goods_batch = extract_goods_batch(payload)
            if goods_batch:
                loaded_batches.append(goods_batch)

        page.on("response", on_response)
        if not config.cdp_url or page.url == "about:blank":
            page.goto(config.listing_url, wait_until="domcontentloaded", timeout=120000)
        page.wait_for_timeout(5000)
        if config.ensure_latest_publish_sort:
            _ensure_latest_publish_sort(page)

        if config.manual_confirm:
            print(
                "Browser opened. If a captcha or risk-intercept page is shown, solve it manually, "
                "then make sure the Wangzhe listing is visible."
            )
            print(
                f"Auto-scrolling will start in {config.manual_grace_seconds} seconds. "
                f"Current title: {page.title()}"
            )
            page.wait_for_timeout(config.manual_grace_seconds * 1000)
            _wait_until_listing_page_ready(page, config.max_manual_wait_seconds)
        else:
            try:
                _wait_until_listing_page_ready(page, config.max_manual_wait_seconds)
            except PlaywrightTimeoutError as exc:
                if should_close_context:
                    context.close()
                raise RuntimeError("Timed out waiting for the listing page to become usable.") from exc

        initial_html = page.content()
        initial_snapshots = crawler.parse_embedded_state(
            initial_html,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            page_no=1,
        )
        captured_snapshots_by_page.append(initial_snapshots)
        for snapshot in _collect_dom_card_snapshots(
            page,
            crawler=crawler,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
        ):
            dom_snapshots_by_id[snapshot.listing_id] = snapshot

        target_loaded_pages = max(config.max_pages - 1, 0)
        stagnant_scrolls = 0
        previous_batch_count = len(loaded_batches)

        while len(loaded_batches) < target_loaded_pages and stagnant_scrolls < config.stagnant_scroll_limit:
            page.mouse.wheel(0, 5000)
            page.wait_for_timeout(config.scroll_pause_ms)

            while len(captured_snapshots_by_page) - 1 < len(loaded_batches):
                page_index = len(captured_snapshots_by_page) + 1
                goods_batch = loaded_batches[len(captured_snapshots_by_page) - 1]
                page_snapshots = crawler.parse_goods_nodes(
                    goods_batch,
                    collected_at=collected_at,
                    sample_batch_id=sample_batch_id,
                    page_no=page_index,
                )
                captured_snapshots_by_page.append(page_snapshots)

            flat_snapshots = [item for batch in captured_snapshots_by_page for item in batch]
            for snapshot in _collect_dom_card_snapshots(
                page,
                crawler=crawler,
                collected_at=collected_at,
                sample_batch_id=sample_batch_id,
            ):
                dom_snapshots_by_id[snapshot.listing_id] = snapshot
            recent_15m_count = count_new_within_minutes(flat_snapshots, config.target_recent_window_minutes)
            last_batch = captured_snapshots_by_page[-1] if captured_snapshots_by_page else []
            last_batch_oldest_age = oldest_listing_age_minutes(last_batch)
            current_batch_count = len(loaded_batches)
            if current_batch_count == previous_batch_count:
                stagnant_scrolls += 1
            else:
                stagnant_scrolls = 0
                previous_batch_count = current_batch_count
            if (
                len(captured_snapshots_by_page) >= config.min_loaded_batches_before_stop
                and last_batch_oldest_age is not None
                and last_batch_oldest_age >= config.target_recent_window_minutes
                and recent_15m_count > 0
            ):
                break

        if should_close_context:
            context.close()
        if temp_user_data_dir:
            shutil.rmtree(temp_user_data_dir, ignore_errors=True)

    while len(captured_snapshots_by_page) - 1 < len(loaded_batches[:target_loaded_pages]):
        page_index = len(captured_snapshots_by_page) + 1
        goods_batch = loaded_batches[len(captured_snapshots_by_page) - 1]
        page_snapshots = crawler.parse_goods_nodes(
            goods_batch,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            page_no=page_index,
        )
        captured_snapshots_by_page.append(page_snapshots)

    all_snapshots = [item for batch in captured_snapshots_by_page for item in batch]
    api_snapshots = dedupe_snapshots(all_snapshots)
    dom_snapshots = dedupe_snapshots(list(dom_snapshots_by_id.values()))
    snapshots = dom_snapshots if len(dom_snapshots) >= len(api_snapshots) else api_snapshots
    sample_hour = summarize_sample_hour(snapshots)

    save_snapshots_jsonl(config.output_jsonl, snapshots)
    init_sqlite(config.output_sqlite)
    save_snapshots_sqlite(config.output_sqlite, snapshots)

    return {
        "sample_batch_id": sample_batch_id,
        "listing_url": config.listing_url,
        "captured_at": collected_at.isoformat(),
        "html_source": "browser_scroll",
        "snapshot_count": len(snapshots),
        "api_snapshot_count": len(api_snapshots),
        "dom_snapshot_count": len(dom_snapshots),
        "max_pages": config.max_pages,
        "loaded_page_batches": len(captured_snapshots_by_page),
        "target_recent_window_minutes": config.target_recent_window_minutes,
        "sort_verified": config.ensure_latest_publish_sort,
        "sample_hour": sample_hour,
        "price_distribution": summarize_daily_price_distribution(snapshots),
    }


def save_sampling_summary(summary: dict[str, object], output_dir: str) -> Path:
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{summary['sample_batch_id']}.json"
    target.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def _wait_until_listing_page_ready(page: Any, max_wait_seconds: int) -> None:
    page.wait_for_function(
        """
        () => {
          const title = document.title || '';
          const html = document.documentElement ? document.documentElement.innerHTML : '';
          if (title.includes('验证码拦截')) return false;
          return html.includes('window.__INITIAL_DATA__');
        }
        """,
        timeout=max_wait_seconds * 1000,
    )


def _ensure_latest_publish_sort(page: Any) -> None:
    selector = "span.select-item[data-item_name='最新发布']"
    latest = page.locator(selector).first
    if latest.count() == 0:
        raise RuntimeError("Could not find the latest-publish sort option on the current page.")
    classes = latest.get_attribute("class") or ""
    if "selected" not in classes:
        latest.click(timeout=5000)
        page.wait_for_timeout(2500)
        classes = latest.get_attribute("class") or ""
    if "selected" not in classes:
        raise RuntimeError("Latest-publish sort was not selected successfully.")


def _collect_dom_card_snapshots(
    page: Any,
    *,
    crawler: JiaoyimaoCrawler,
    collected_at: datetime,
    sample_batch_id: str,
) -> list[Any]:
    card_rows = page.evaluate(
        r"""
        () => {
          const cards = Array.from(document.querySelectorAll('div.pcGoodsListItem[data-goodsid]'));
          return cards.map((card, index) => ({
            listing_id: card.getAttribute('data-goodsid') || card.getAttribute('data-goods-id') || '',
            title: card.getAttribute('data-goods-name') || '',
            price: card.getAttribute('data-price') || '',
            raw_text: (card.innerText || '').trim(),
            position: index + 1,
          }));
        }
        """
    )
    merged_rows: dict[str, dict[str, Any]] = {}
    for row in card_rows or []:
        listing_id = str(row.get("listing_id") or "").strip()
        if not listing_id:
            continue
        existing = merged_rows.setdefault(
            listing_id,
            {"listing_id": listing_id, "title": "", "price": "", "raw_text": "", "position": row.get("position") or 0},
        )
        title = str(row.get("title") or "").strip()
        price_raw = str(row.get("price") or "").strip()
        raw_text = str(row.get("raw_text") or "").strip()
        if title and not existing["title"]:
            existing["title"] = title
        if price_raw and not existing["price"]:
            existing["price"] = price_raw
        if raw_text and len(raw_text) > len(str(existing["raw_text"])):
            existing["raw_text"] = raw_text
        if int(row.get("position") or 0) and not existing["position"]:
            existing["position"] = row.get("position") or 0

    snapshots: list[Any] = []
    for row in merged_rows.values():
        title = str(row.get("title") or "").strip()
        price_raw = str(row.get("price") or "").strip()
        raw_text = str(row.get("raw_text") or "").strip()
        listing_id = str(row.get("listing_id") or "").strip()
        if not listing_id or not title or not price_raw:
            continue
        try:
            price = float(price_raw.replace(",", ""))
        except ValueError:
            continue
        publish_label = _extract_publish_label_from_text(raw_text)
        published_at = crawler.make_snapshot(
            listing_id=listing_id,
            game_name=crawler.config.game_name,
            title=title,
            price=price,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            publish_label=publish_label,
            publish_time_raw=publish_label,
            raw_text=raw_text,
            position_in_page=int(row.get("position") or 0),
            published_at=None,
        )
        if publish_label:
            published_at.published_at = parse_relative_publish_time(publish_label, now=collected_at)
        snapshots.append(published_at)
    return snapshots


def _extract_publish_label_from_text(raw_text: str) -> str | None:
    match = re.search(r"(刚刚发布|\d+分钟前发布|\d+小时前发布|\d+天前发布)", raw_text)
    return match.group(1) if match else None


def _prepare_user_data_dir_copy(*, user_data_dir: str, profile_directory: str | None) -> str:
    source_root = Path(user_data_dir)
    temp_root = Path(tempfile.mkdtemp(prefix="wzry_chrome_profile_"))
    local_state = source_root / "Local State"
    if local_state.exists():
        try:
            shutil.copy2(local_state, temp_root / "Local State")
        except OSError:
            pass

    profile_name = profile_directory or "Default"
    source_profile = source_root / profile_name
    target_profile = temp_root / profile_name
    _copytree_best_effort(source_profile, target_profile)
    return str(temp_root)


def _copytree_best_effort(source: Path, target: Path) -> None:
    skip_dir_names = {
        "Cache",
        "Code Cache",
        "GPUCache",
        "GrShaderCache",
        "ShaderCache",
        "Crashpad",
        "Service Worker",
        "DawnGraphiteCache",
        "DawnWebGPUCache",
    }
    skip_file_prefixes = ("LOCK", "Singleton", "lockfile")

    for root, dirs, files in os.walk(source):
        root_path = Path(root)
        relative_root = root_path.relative_to(source)
        dirs[:] = [name for name in dirs if name not in skip_dir_names]
        target_root = target / relative_root
        target_root.mkdir(parents=True, exist_ok=True)

        for file_name in files:
            if file_name.startswith(skip_file_prefixes):
                continue
            source_file = root_path / file_name
            target_file = target_root / file_name
            try:
                shutil.copy2(source_file, target_file)
            except OSError:
                continue
