"""Invitation and reset links: a person chooses their own password."""

import asyncio
from collections.abc import Awaitable
from datetime import timedelta

import httpx
from helpers import PASSWORD, Agreement, ok
from jigkit.models import utcnow

from house_cost.auth import INVITATIONS
from house_cost.config import Settings
from house_cost.db import session_scope
from house_cost.models import Person


async def invited(client: httpx.AsyncClient, agreement: Agreement) -> tuple[dict, str]:
    """Marta, a new login with no password, and the token of her invitation."""
    marta = await ok(
        client.post(
            "/api/people",
            json={"name": "Marta", "login": "marta", "household_id": agreement.owners},
        ),
        201,
    )
    link = await ok(client.post(f"/api/people/{marta['id']}/invitation"), 201)
    return marta, link["token"]


def look(client: httpx.AsyncClient, token: str) -> Awaitable[httpx.Response]:
    """Ask whom a link is for."""
    return client.post("/api/invitations/lookup", json={"token": token})


def accept(client: httpx.AsyncClient, token: str, password: str) -> Awaitable[httpx.Response]:
    """Choose a password from a link."""
    return client.post("/api/invitations/accept", json={"token": token, "password": password})


async def people(client: httpx.AsyncClient) -> dict[str, dict]:
    """Everyone listed, by login."""
    return {p["login"]: p for p in await ok(client.get("/api/people"))}


async def test_an_invited_person_chooses_a_password_and_is_logged_in(
    client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    marta, token = await invited(client, agreement)
    assert (marta["has_password"], marta["invited_until"]) == (False, None)

    browser = new_client()
    refused = await browser.post("/api/auth/login", json={"login": "marta", "password": ""})
    assert refused.status_code == 401
    assert await ok(look(browser, token)) == {
        "name": "Marta",
        "login": "marta",
        "reset": False,
    }
    me = await ok(accept(browser, token, PASSWORD))
    assert (me["login"], me["household_name"]) == ("marta", "Tiago + Marta")
    assert (await ok(browser.get("/api/auth/me")))["login"] == "marta"
    assert (await look(browser, token)).status_code == 404

    await ok(new_client().post("/api/auth/login", json={"login": "marta", "password": PASSWORD}))
    listed = (await people(client))["marta"]
    assert (listed["has_password"], listed["invited_until"]) == (True, None)

    log = await ok(client.get("/api/audit"))
    entries = [(e["person_name"], e["action"], e["entity"]) for e in log["items"]][:3]
    assert entries == [
        ("Marta", "set_password", "person"),
        ("Lúcia", "invite", "person"),
        ("Lúcia", "create", "person"),
    ]
    assert all("token" not in str(e) for e in log["items"])


async def test_the_pending_link_is_listed_and_a_new_one_replaces_it(
    client: httpx.AsyncClient, agreement: Agreement
) -> None:
    marta, first = await invited(client, agreement)
    second = await ok(client.post(f"/api/people/{marta['id']}/invitation"), 201)

    assert (await people(client))["marta"]["invited_until"] == second["expires_at"]
    assert (await look(client, first)).status_code == 404
    await ok(look(client, second["token"]))

    assert (await client.delete(f"/api/people/{marta['id']}/invitation")).status_code == 204
    assert (await look(client, second["token"])).status_code == 404
    assert (await people(client))["marta"]["invited_until"] is None


async def test_only_an_admin_sees_who_has_a_password_or_a_link(
    client: httpx.AsyncClient, member: httpx.AsyncClient, agreement: Agreement
) -> None:
    await invited(client, agreement)

    seen = await people(member)
    assert {(p["has_password"], p["invited_until"]) for p in seen.values()} == {(None, None)}
    tiago = seen["tiago"]
    assert (await member.post(f"/api/people/{tiago['id']}/invitation")).status_code == 403
    assert (await member.delete(f"/api/people/{tiago['id']}/invitation")).status_code == 403


async def test_a_reset_link_replaces_the_password_and_logs_out_elsewhere(
    client: httpx.AsyncClient, member: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    tiago = (await people(client))["tiago"]
    token = (await ok(client.post(f"/api/people/{tiago['id']}/invitation"), 201))["token"]

    browser = new_client()
    assert (await ok(look(browser, token)))["reset"] is True
    await ok(accept(browser, token, "a brand new password"))

    assert (await member.get("/api/auth/me")).status_code == 401
    old = await new_client().post("/api/auth/login", json={"login": "tiago", "password": PASSWORD})
    assert old.status_code == 401
    await ok(
        new_client().post(
            "/api/auth/login", json={"login": "tiago", "password": "a brand new password"}
        )
    )


async def test_a_short_password_is_refused_and_the_link_still_works(
    client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    _, token = await invited(client, agreement)
    browser = new_client()

    short = await accept(browser, token, "short")
    assert short.status_code == 422
    await ok(look(browser, token))


async def test_a_link_stops_working_when_it_expires(
    app, client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    marta, token = await invited(client, agreement)
    async with session_scope(app.state.services.sessionmaker) as db:
        invitation = await INVITATIONS.pending(db, marta["id"])
        invitation.expires_at = utcnow() - timedelta(seconds=1)

    browser = new_client()
    assert (await look(browser, token)).status_code == 404
    refused = await accept(browser, token, PASSWORD)
    assert (refused.status_code, refused.json()["detail"]) == (404, "invitation_not_found")
    assert (await people(client))["marta"]["invited_until"] is None


async def test_deactivating_someone_cancels_their_link(
    client: httpx.AsyncClient, agreement: Agreement
) -> None:
    marta, token = await invited(client, agreement)
    await ok(client.put(f"/api/people/{marta['id']}", json={**marta, "active": False}))

    assert (await look(client, token)).status_code == 404
    refused = await client.post(f"/api/people/{marta['id']}/invitation")
    assert (refused.status_code, refused.json()["detail"]) == (409, "person_inactive")
    # Reactivated, she needs a new link: the old one went with the deactivation.
    await ok(client.put(f"/api/people/{marta['id']}", json={**marta, "active": True}))
    assert (await look(client, token)).status_code == 404
    assert (await client.post("/api/people/999/invitation")).status_code == 404
    assert (await client.delete("/api/people/999/invitation")).status_code == 404


async def test_a_link_for_someone_deactivated_since_does_not_work(
    app, client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    marta, token = await invited(client, agreement)
    async with session_scope(app.state.services.sessionmaker) as db:
        # A link kept alive past a deactivation, as a row restored from a backup could be.
        (await db.get(Person, marta["id"])).active = False

    assert (await look(new_client(), token)).status_code == 404


async def test_guessing_links_is_throttled(admin: dict, new_client, settings: Settings) -> None:
    browser = new_client()
    for attempt in range(settings.login_attempts_per_minute):
        assert (await look(browser, f"guess-{attempt}")).status_code == 404
    response = await look(browser, "one-more")

    assert (response.status_code, response.json()["detail"]) == (429, "too_many_attempts")


async def test_a_link_is_spent_once_even_by_requests_racing_for_it(
    client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    _, token = await invited(client, agreement)

    first, second = await asyncio.gather(
        accept(new_client(), token, "the first password"),
        accept(new_client(), token, "the second password"),
    )

    assert sorted([first.status_code, second.status_code]) == [200, 404]
    winner = "the first password" if first.status_code == 200 else "the second password"
    await ok(new_client().post("/api/auth/login", json={"login": "marta", "password": winner}))


async def test_setting_a_password_another_way_cancels_the_link(
    client: httpx.AsyncClient, member: httpx.AsyncClient, agreement: Agreement
) -> None:
    tiago = (await people(client))["tiago"]
    by_admin = (await ok(client.post(f"/api/people/{tiago['id']}/invitation"), 201))["token"]
    await ok(client.put(f"/api/people/{tiago['id']}", json={**tiago, "password": "set by lucia"}))
    assert (await look(client, by_admin)).status_code == 404

    by_himself = (await ok(client.post(f"/api/people/{tiago['id']}/invitation"), 201))["token"]
    browser_of_tiago = member
    # The admin's reset ended his session, so he logs in again with the password she set.
    await ok(
        browser_of_tiago.post(
            "/api/auth/login", json={"login": "tiago", "password": "set by lucia"}
        )
    )
    await ok(
        browser_of_tiago.patch(
            "/api/auth/me",
            json={
                "name": "Tiago",
                "current_password": "set by lucia",
                "new_password": "chosen by tiago",
            },
        )
    )
    assert (await look(client, by_himself)).status_code == 404


async def test_following_a_link_logs_out_whoever_the_browser_was(
    client: httpx.AsyncClient, member: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    _, token = await invited(client, agreement)
    tiagos_cookie = dict(member.cookies)

    me = await ok(accept(member, token, PASSWORD))

    assert me["login"] == "marta"
    stale = new_client()
    stale.cookies.update(tiagos_cookie)
    assert (await stale.get("/api/auth/me")).status_code == 401


async def test_cancelling_when_there_is_no_link_records_nothing(
    client: httpx.AsyncClient, member: httpx.AsyncClient, agreement: Agreement
) -> None:
    tiago = (await people(client))["tiago"]
    before = (await ok(client.get("/api/audit")))["total"]

    assert (await client.delete(f"/api/people/{tiago['id']}/invitation")).status_code == 204

    assert (await ok(client.get("/api/audit")))["total"] == before


async def test_a_link_needs_the_write_header(
    client: httpx.AsyncClient, agreement: Agreement, new_client
) -> None:
    _, token = await invited(client, agreement)

    refused = await accept(new_client(write_header=False), token, PASSWORD)

    assert refused.status_code == 403
    await ok(look(client, token))
