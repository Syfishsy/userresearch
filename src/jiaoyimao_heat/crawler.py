from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import re
from typing import Any, Iterable, Optional
from urllib.request import Request, urlopen

from .models import ListingSnapshot
from .timeparse import parse_relative_publish_time


@dataclass
class CrawlConfig:
    game_name: str
    listing_url: str


@dataclass
class SelectorConfig:
    item_selector: str
    title_selector: str
    price_selector: str
    link_selector: Optional[str] = None
    seller_selector: Optional[str] = None
    publish_label_selector: Optional[str] = None
    listing_id_attr: Optional[str] = None
    listing_id_from_link: bool = False
    raw_text_selector: Optional[str] = None


class JiaoyimaoCrawler:
    def __init__(self, config: CrawlConfig) -> None:
        self.config = config

    def fetch(self) -> Iterable[ListingSnapshot]:
        raise NotImplementedError(
            "Use fetch_html + parse_embedded_state for the Wangzhe Rongyao fixed listing page."
        )

    def fetch_html(self, *, timeout: int = 30) -> str:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/123.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        }
        request = Request(self.config.listing_url, headers=headers)
        with urlopen(request, timeout=timeout) as response:
            payload = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
        return payload.decode(charset, errors="replace")

    def parse_html(
        self,
        html: str,
        selectors: SelectorConfig,
        *,
        collected_at: datetime,
        sample_batch_id: str | None = None,
        page_no: int = 1,
    ) -> list[ListingSnapshot]:
        raise NotImplementedError("DOM selector parsing is not used in the current verification path.")

    def parse_embedded_state(
        self,
        html: str,
        *,
        collected_at: datetime,
        sample_batch_id: str | None = None,
        page_no: int = 1,
    ) -> list[ListingSnapshot]:
        state = self._load_initial_data(html)
        goods_nodes = list(self._find_goods_nodes(state))
        return self.parse_goods_nodes(
            goods_nodes,
            collected_at=collected_at,
            sample_batch_id=sample_batch_id,
            page_no=page_no,
        )

    def parse_goods_nodes(
        self,
        goods_nodes: Iterable[dict[str, Any]],
        *,
        collected_at: datetime,
        sample_batch_id: str | None = None,
        page_no: int = 1,
        start_position: int = 1,
    ) -> list[ListingSnapshot]:
        snapshots: list[ListingSnapshot] = []

        for index, raw_node in enumerate(goods_nodes, start=start_position):
            node = self._unwrap_goods_node(raw_node)
            if not isinstance(node, dict):
                continue
            listing_id = node.get("goodsId")
            title = node.get("title")
            price = node.get("price")
            if listing_id is None or title is None or price is None:
                continue

            publish_label = self._extract_publish_label(node)
            favorite_count = self._extract_feature_count(node, "favoriteCount")
            view_count = self._extract_feature_count(node, "viewCount")
            raw_text = self._build_raw_text(node)
            published_at = parse_relative_publish_time(publish_label or "", now=collected_at)
            snapshots.append(
                self.make_snapshot(
                    listing_id=str(listing_id),
                    game_name=self.config.game_name,
                    title=str(title),
                    price=float(price),
                    collected_at=collected_at,
                    seller_id=self._as_optional_str(node.get("sellerId")),
                    seller_name=None,
                    view_count=view_count,
                    favorite_count=favorite_count,
                    published_at=published_at,
                    url=self._extract_detail_url(node),
                    sample_batch_id=sample_batch_id,
                    publish_label=publish_label,
                    publish_time_raw=publish_label,
                    system_type=self._as_optional_str(node.get("newPlatformName")),
                    login_type=self._as_optional_str(node.get("publishName")),
                    raw_text=raw_text,
                    page_no=page_no,
                    position_in_page=index,
                )
            )
        return snapshots

    @staticmethod
    def _load_initial_data(html: str) -> dict[str, Any]:
        match = re.search(
            r"window\.__INITIAL_DATA__=(.*?);window\.__Hyrule_context=",
            html,
            flags=re.DOTALL,
        )
        if not match:
            raise ValueError("Could not locate window.__INITIAL_DATA__ in HTML.")

        payload = match.group(1)
        payload = re.sub(r":undefined\b", ":null", payload)
        payload = re.sub(r"\bundefined\b", "null", payload)
        return json.loads(payload)

    def _find_goods_nodes(self, obj: Any) -> Iterable[dict[str, Any]]:
        if isinstance(obj, dict):
            if self._looks_like_goods_node(obj):
                yield obj
            for value in obj.values():
                yield from self._find_goods_nodes(value)
        elif isinstance(obj, list):
            for item in obj:
                yield from self._find_goods_nodes(item)

    @staticmethod
    def _looks_like_goods_node(node: dict[str, Any]) -> bool:
        if "goodsId" not in node or "title" not in node or "price" not in node:
            return False
        return "detailUrl" in node or "goodsDetailUrl" in node

    @staticmethod
    def _unwrap_goods_node(node: Any) -> Optional[dict[str, Any]]:
        if not isinstance(node, dict):
            return None
        data = node.get("data")
        if isinstance(data, dict) and JiaoyimaoCrawler._looks_like_goods_node(data):
            return data
        if JiaoyimaoCrawler._looks_like_goods_node(node):
            return node
        return None

    @staticmethod
    def _extract_publish_label(node: dict[str, Any]) -> Optional[str]:
        tag_map = node.get("tagMap")
        if not isinstance(tag_map, dict):
            return None
        for tag_group in tag_map.values():
            if not isinstance(tag_group, list):
                continue
            for tag in tag_group:
                if not isinstance(tag, dict):
                    continue
                tag_name = tag.get("tagName")
                if isinstance(tag_name, str) and "发布" in tag_name:
                    return tag_name
        return None

    @staticmethod
    def _extract_feature_count(node: dict[str, Any], feature_type: str) -> Optional[int]:
        features = node.get("features")
        if not isinstance(features, list):
            return None
        for feature in features:
            if not isinstance(feature, dict):
                continue
            if feature.get("featureType") != feature_type:
                continue
            value = feature.get("featureValue")
            if value in (None, ""):
                return None
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
        return None

    @staticmethod
    def _extract_detail_url(node: dict[str, Any]) -> Optional[str]:
        detail_url = node.get("detailUrl") or node.get("goodsDetailUrl")
        if detail_url is None:
            return None
        return str(detail_url)

    @staticmethod
    def _build_raw_text(node: dict[str, Any]) -> str:
        parts: list[str] = []
        for key in ("title", "description"):
            value = node.get(key)
            if isinstance(value, str) and value:
                parts.append(value)

        tag_map = node.get("tagMap")
        if isinstance(tag_map, dict):
            for tag_group in tag_map.values():
                if not isinstance(tag_group, list):
                    continue
                for tag in tag_group:
                    if not isinstance(tag, dict):
                        continue
                    tag_name = tag.get("tagName")
                    if isinstance(tag_name, str) and tag_name:
                        parts.append(tag_name)

        sell_points = node.get("sellPoints")
        if isinstance(sell_points, list):
            for point in sell_points:
                if not isinstance(point, dict):
                    continue
                desc = point.get("desc") or point.get("tagName")
                if isinstance(desc, str) and desc:
                    parts.append(desc)

        return " | ".join(parts)

    @staticmethod
    def _as_optional_str(value: Any) -> Optional[str]:
        if value in (None, ""):
            return None
        return str(value)

    @staticmethod
    def make_snapshot(
        *,
        listing_id: str,
        game_name: str,
        title: str,
        price: float,
        collected_at: datetime,
        seller_id: str | None = None,
        seller_name: str | None = None,
        view_count: int | None = None,
        favorite_count: int | None = None,
        published_at: datetime | None = None,
        url: str | None = None,
        status: str = "active",
        sample_batch_id: str | None = None,
        publish_label: str | None = None,
        publish_time_raw: str | None = None,
        system_type: str | None = None,
        login_type: str | None = None,
        hero_count: int | None = None,
        raw_text: str | None = None,
        page_no: int | None = None,
        position_in_page: int | None = None,
    ) -> ListingSnapshot:
        return ListingSnapshot(
            listing_id=listing_id,
            game_name=game_name,
            title=title,
            seller_id=seller_id,
            seller_name=seller_name,
            price=price,
            view_count=view_count,
            favorite_count=favorite_count,
            published_at=published_at,
            collected_at=collected_at,
            url=url,
            status=status,
            sample_batch_id=sample_batch_id,
            publish_label=publish_label,
            publish_time_raw=publish_time_raw,
            system_type=system_type,
            login_type=login_type,
            hero_count=hero_count,
            raw_text=raw_text,
            page_no=page_no,
            position_in_page=position_in_page,
        )
