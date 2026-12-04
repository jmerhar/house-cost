"""Following an invitation or reset link: open to anyone holding one, so no session is needed.

The token travels in the request body, never the path, so access logs and proxies do not record
it. A link's token is 32 random bytes, so it cannot be guessed; the login throttle still counts
the lookups that find nothing, so a client cannot try many.
"""

from fastapi import APIRouter, HTTPException, Request, Response, status
from jigkit.auth.sessions import token_digest
from jigkit.models import utcnow
from sqlalchemy import delete

from ...audit import record
from ...auth import INVITATIONS, end_sessions, find_session, hash_password, open_session
from ...models import Invitation, Person
from .. import session_cookie
from ..deps import SESSION_COOKIE, DbDep, ServicesDep
from ..schemas import InvitationAccept, InvitationLookup, InvitationOut, Me, PersonOut
from .account import client_address

router = APIRouter(prefix="/invitations", tags=["invitations"])

NOT_FOUND = "invitation_not_found"


async def _owner(token: str, request: Request, db: DbDep, services: ServicesDep) -> Person:
    """The active person a live link is for, or a 404; a miss counts against the address."""
    address = client_address(request)
    if services.throttle.blocked(address):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too_many_attempts")
    invitation = await INVITATIONS.find(db, token)
    person = None if invitation is None else await db.get(Person, invitation.person_id)
    if person is None or not person.active:
        services.throttle.failed(address)
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    return person


async def _spend(db: DbDep, token: str) -> None:
    """Delete the link in one statement, or 404 when another request already has.

    The single DELETE takes SQLite's write lock, so of two requests racing for one link the
    second waits for the first to commit and then deletes nothing.
    """
    result = await db.execute(
        delete(Invitation).where(
            Invitation.token_hash == token_digest(token), Invitation.expires_at > utcnow()
        )
    )
    if result.rowcount != 1:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)


@router.post("/lookup")
async def read_invitation(
    body: InvitationLookup, request: Request, db: DbDep, services: ServicesDep
) -> InvitationOut:
    """Whom a link is for, so its page can greet them; a link that is not live is a 404."""
    person = await _owner(body.token, request, db, services)
    return InvitationOut(name=person.name, login=person.login, reset=person.has_password)


@router.post("/accept")
async def accept_invitation(
    body: InvitationAccept,
    request: Request,
    response: Response,
    db: DbDep,
    services: ServicesDep,
) -> Me:
    """Set the password from a link and log the person in. The link is spent, any other browser
    they were logged in on is logged out, and so is whoever this browser was logged in as."""
    person = await _owner(body.token, request, db, services)
    await _spend(db, body.token)
    previous = request.cookies.get(SESSION_COOKIE)
    session = await find_session(db, previous) if previous else None
    if session is not None:
        await db.delete(session)
    person.password_hash = hash_password(body.password)
    await end_sessions(db, person.id)
    token = await open_session(db, person, request.headers.get("user-agent", ""))
    record(db, person, "set_password", "person", person.id, after=PersonOut.model_validate(person))
    session_cookie.issue(response, request, services.settings, token)
    return await session_cookie.describe(
        db,
        person,
        services.claude is not None,
        services.notifier.channels,
        services.settings.phone_country_code,
    )
