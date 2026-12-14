"""Authorization governance with OpenFGA (relationship-based access control).
FGA_API_URL + FGA_STORE_ID set -> real OpenFGA checks; otherwise a tiny local evaluator of the same
model and tuples (authz/model.fga, authz/tuples.json) so tests run offline."""
from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

TUPLES = json.loads((Path(__file__).parent.parent / "authz" / "tuples.json").read_text())


class Authz:
    def __init__(self, tuples: list[dict] | None = None):
        self.url, self.store = os.getenv("FGA_API_URL"), os.getenv("FGA_STORE_ID")
        self.tuples = tuples or TUPLES

    def check(self, user: str, relation: str, obj: str) -> bool:
        if self.url and self.store:
            r = httpx.post(f"{self.url}/stores/{self.store}/check", timeout=3, json={
                "tuple_key": {"user": f"user:{user}", "relation": relation, "object": obj},
                "authorization_model_id": os.getenv("FGA_MODEL_ID")})
            r.raise_for_status()
            return bool(r.json().get("allowed"))
        return self._local(f"user:{user}", relation, obj)

    def _local(self, user: str, relation: str, obj: str, depth: int = 0) -> bool:
        if depth > 5:
            return False
        implied = {"viewer": ["head"], "reader": ["owner"]}.get(relation, [])
        for t in self.tuples:
            if t["object"] != obj or t["relation"] not in [relation, *implied]:
                continue
            if t["user"] == user:
                return True
            if "#" in t["user"]:                                       # userset, e.g. group:x#member
                grp, rel = t["user"].split("#")
                if self._local(user, rel, grp, depth + 1):
                    return True
        return False

    def allowed_regions(self, user: str, regions=("south", "north", "west")) -> list[str]:
        return [r for r in regions if self.check(user, "viewer", f"region:{r}")]
