"""The public API. Every route is read-only and lives under /v1."""

import hashlib
import os
import random
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path as FilePath
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from limits import RateLimiter
from normalise import fold
from search import Dictionary, Entry

dictionary = Dictionary(FilePath(__file__).parent / "sher.db")
limiter = RateLimiter(limit=int(os.environ.get("RATE_LIMIT_PER_MINUTE", "120")))
INDIA = timezone(timedelta(hours=5, minutes=30))

# Browsers keep an answer for five minutes. Vercel's cache keeps it for a day, and is
# emptied by every deploy, which is the only time the data can change.
CACHED = "public, max-age=300, s-maxage=86400, stale-while-revalidate=604800"


class Example(BaseModel):
    lines: list[str] = Field(description="The couplet in Urdu script")
    poet: str
    url: str = Field(description="The exact page revision the couplet was taken from")


class Source(BaseModel):
    name: str
    url: str
    licence: str
    covers: str = Field(description="Which parts of the entry this source supports")


class Word(BaseModel):
    slug: str = Field(examples=["qanaat"])
    roman: str = Field(examples=["qana'at"])
    urdu: str = Field(examples=["قناعت"])
    devanagari: str = Field(examples=["क़नाअत"])
    part_of_speech: str
    english: str = Field(examples=["contentment"])
    hindi: str = Field(examples=["संतोष"])
    theme: str
    origin: str | None = Field(description="Null when no source gives one")
    related: list[str] = Field(description="Slugs of words on the same theme")
    example: Example | None
    sources: list[Source]
    verified: bool = Field(description="True once a fluent reader has checked the entry")


class Result(BaseModel):
    word: Word
    score: float = Field(ge=0, le=1)
    match: Literal["exact", "spelling", "prefix", "similar", "meaning"]


class SearchPage(BaseModel):
    query: str
    total: int
    limit: int
    offset: int
    results: list[Result]


class WordPage(BaseModel):
    total: int
    limit: int
    offset: int
    words: list[Word]


class WordOfTheDay(BaseModel):
    date: date
    word: Word


class Line(BaseModel):
    text: str = Field(min_length=1, max_length=5000, examples=["dil mein dard, lab pe faryaad"])


class Token(BaseModel):
    text: str
    slugs: list[str] = Field(description="Entries this could be; empty if it is not in Sher")


class Explanation(BaseModel):
    tokens: list[Token] = Field(description="Joined together, these give back the original text")
    words: dict[str, Word] = Field(description="Every entry named in tokens, by slug")


class ErrorBody(BaseModel):
    code: str
    message: str


class Error(BaseModel):
    error: ErrorBody


app = FastAPI(
    title="Sher",
    version="1.0.0",
    description=(
        "Hindi and Urdu poetry words in three scripts, with search that copes with different "
        "Roman spellings. Free, no key needed. Data is CC BY-SA 4.0: credit Sher and the "
        "sources listed on each word."
    ),
    docs_url="/v1/docs",
    redoc_url=None,
    openapi_url="/v1/openapi.json",
    responses={422: {"model": Error}, 429: {"model": Error}},
)
v1 = APIRouter(prefix="/v1", tags=["words"])

Limit = Annotated[int, Query(ge=1, le=100, description="Results per page")]
Offset = Annotated[int, Query(ge=0, le=10_000, description="Results to skip")]


def failure(status: int, code: str, message: str) -> JSONResponse:
    body = {"error": {"code": code, "message": message}}
    return JSONResponse(body, status, headers={"Cache-Control": "no-store"})


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, error: StarletteHTTPException) -> JSONResponse:
    code = {404: "not_found", 405: "method_not_allowed"}.get(error.status_code, "error")
    return failure(error.status_code, code, str(error.detail))


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    first = error.errors()[0]
    return failure(422, "invalid_request", f"{first['loc'][-1]}: {first['msg']}")


@app.middleware("http")
async def rate_limit(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    # Vercel sets x-real-ip itself and overwrites anything the visitor sends.
    visitor = request.headers.get("x-real-ip") or (request.client.host if request.client else "?")
    verdict = limiter.check(visitor)
    if verdict.allowed:
        response = await call_next(request)
    else:
        wait = verdict.reset_seconds
        response = failure(429, "rate_limited", f"Too many requests. Try again in {wait} seconds.")
        response.headers["Retry-After"] = str(wait)
    # Only on uncacheable answers: a cached copy would show one visitor's count to everyone.
    if "s-maxage" not in response.headers.get("cache-control", ""):
        response.headers["X-RateLimit-Limit"] = str(limiter.limit)
        response.headers["X-RateLimit-Remaining"] = str(verdict.remaining)
    return response


# Added last so it wraps the rate limiter, and 429 answers are readable from browsers too.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"])


@v1.get("/search")
def search(
    response: Response,
    q: Annotated[
        str,
        Query(min_length=1, max_length=80, description="Any spelling or script, or a meaning"),
    ],
    limit: Limit = 10,
    offset: Offset = 0,
) -> SearchPage:
    """Find words by any Roman spelling, by Urdu or Devanagari, or by meaning."""
    response.headers["Cache-Control"] = CACHED
    matches = dictionary.search(q)
    page = matches[offset : offset + limit]
    results = [
        Result(word=Word(**m.entry), score=round(m.score, 3), match=m.kind)  # type: ignore[arg-type]
        for m in page
    ]
    return SearchPage(query=q, total=len(matches), limit=limit, offset=offset, results=results)


@v1.get("/words")
def list_words(
    response: Response,
    theme: Annotated[str | None, Query(max_length=20, examples=["love"])] = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> WordPage:
    """List every word, optionally for one theme."""
    response.headers["Cache-Control"] = CACHED
    found = [e for e in dictionary.entries if theme is None or e["theme"] == theme]
    words = [Word(**e) for e in found[offset : offset + limit]]
    return WordPage(total=len(found), limit=limit, offset=offset, words=words)


@v1.get("/words/{word}", responses={404: {"model": Error}})
def get_word(response: Response, word: Annotated[str, Path(min_length=1, max_length=40)]) -> Word:
    """One word by its Roman spelling, as given in `slug` or `roman`."""
    entry = dictionary.by_slug.get(fold(word))
    if entry is None:
        raise HTTPException(404, f"No word '{word}'. Try /v1/search?q= for other spellings.")
    response.headers["Cache-Control"] = CACHED
    return Word(**entry)


@v1.get("/random")
def random_word(response: Response) -> Word:
    """A different word each time."""
    response.headers["Cache-Control"] = "no-store"
    return Word(**random.choice(dictionary.entries))


def pick_for(day: date) -> Entry:
    """Order the words by a hash that changes each full cycle, then walk through them.

    Everyone sees the same word, and none repeats until all have been shown.
    """
    cycle, position = divmod(day.toordinal(), len(dictionary.entries))
    ordered = sorted(
        dictionary.entries,
        key=lambda e: hashlib.sha256(f"{cycle}:{e['slug']}".encode()).digest(),
    )
    return ordered[position]


@v1.get("/word-of-the-day")
def word_of_the_day(response: Response) -> WordOfTheDay:
    """The same word for everyone, changing at midnight in India."""
    now = datetime.now(UTC).astimezone(INDIA)
    midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), INDIA)
    left = max(1, int((midnight - now).total_seconds()))
    response.headers["Cache-Control"] = f"public, max-age={min(300, left)}, s-maxage={left}"
    return WordOfTheDay(date=now.date(), word=Word(**pick_for(now.date())))


@v1.post("/explain")
def explain(line: Line, response: Response) -> Explanation:
    """Paste a line or a poem and get the meaning of each word Sher knows."""
    response.headers["Cache-Control"] = "no-store"
    tokens = [Token(**t) for t in dictionary.explain(line.text)]
    slugs = {slug for token in tokens for slug in token.slugs}
    words = {slug: Word(**dictionary.by_slug[slug]) for slug in sorted(slugs)}
    return Explanation(tokens=tokens, words=words)


app.include_router(v1)
