"""Synthetic, network-free public repositories for temporary test databases only."""
from datetime import datetime, UTC
from yescue.github.transport import HttpResponse


class Fixture:
    def __init__(self) -> None:
        self.created = datetime.now(UTC).isoformat()
        self.size = 500
        self.calls = 0
        self.private = False
        self.name = "sample/demo-800"
        self.rid = 800
        self.fail = None

    def request(self, method, url, *, headers):
        from urllib.parse import parse_qs, urlsplit
        parsed = urlsplit(url)
        if self.fail:
            return HttpResponse(self.fail, {}, {}, url)
        assert parsed.hostname == "api.github.com"

        def repo(i):
            return dict(
                id=i,
                full_name=f"sample/demo-{i}",
                html_url=f"https://github.com/sample/demo-{i}",
                topics=["python"],
                language="Python",
                private=self.private,
                stargazers_count=5,
                description="Local fixture · Tools for exploring Python projects.",
                created_at=self.created,
            )

        h = {}
        if parsed.path == "/user":
            data = {"login": "sample", "id": 42}
        elif parsed.path == "/user/starred":
            self.calls += 1
            p = int(parse_qs(parsed.query).get("page", ["1"])[0])
            data = [
                dict(starred_at="2026-12-01T00:00:00Z", repo=repo(i))
                for i in range(100 * p - 99, min(self.size, 100 * p) + 1)
            ]
            if self.size > p * 100:
                h["link"] = f'<https://api.github.com/user/starred?page={p + 1}>; rel="next"'
        elif parsed.path == "/search/repositories":
            data = {"items": [repo(800), repo(801)]}
        else:
            if parsed.path == "/repos/sample/demo-801":
                data = repo(801)
            else:
                assert parsed.path in ("/repos/" + self.name, "/repositories/800")
                data = {**repo(self.rid), "full_name": self.name, "html_url": "https://github.com/" + self.name}
        return HttpResponse(200, h, data, url)
