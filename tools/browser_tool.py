"""
Browser Tool — fetches and parses web pages.
"""

import logging

import httpx

logger = logging.getLogger("tool.browser")

_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; AIRobot/1.0; +https://github.com/ai-robot)"
    )
}


class BrowserTool:
    name = "browser"
    description = "Fetch a web page and return its text content. Provide a URL."

    async def execute(self, url: str = "") -> str:
        """
        Fetch `url` and return text content (HTML → plain text).

        Args:
            url: The URL to fetch.

        Returns:
            Page content as plain text (truncated to 8000 chars).
        """
        if not url:
            return "Error: no URL provided."

        logger.info("Browser: fetching %s", url)

        try:
            async with httpx.AsyncClient(
                headers=_DEFAULT_HEADERS,
                follow_redirects=True,
                timeout=30,
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")

                if "json" in content_type:
                    return resp.text[:8000]

                # Convert HTML to readable text
                text = self._html_to_text(resp.text)
                return text[:8000]

        except httpx.HTTPStatusError as e:
            return f"HTTP Error {e.response.status_code}: {e.response.reason_phrase}"
        except Exception as e:
            logger.error("Browser error: %s", e)
            return f"Error fetching URL: {e}"

    def _html_to_text(self, html: str) -> str:
        """Strip HTML tags and clean up whitespace."""
        import re
        # Remove script and style elements
        html = re.sub(r"<(script|style)[^>]*>.*?</(script|style)>", "", html, flags=re.DOTALL | re.IGNORECASE)
        # Remove tags
        text = re.sub(r"<[^>]+>", " ", html)
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text
