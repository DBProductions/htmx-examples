import os
import math
import uuid
import json
import random
import asyncio
import requests
from typing import Optional
from uuid import UUID, uuid4
from datetime import datetime
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi_sessions.backends.implementations import InMemoryBackend
from fastapi_sessions.frontends.implementations import CookieParameters, SessionCookie
from fastapi_sessions.session_verifier import SessionVerifier
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

app = FastAPI(debug=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Constants
DEFAULT_PER_PAGE = 8
ALLOWED_SORT_COLUMNS = {"name", "email", "status"}
RANDOMUSER_URL = "https://randomuser.me/api/?gender=male&nat=gb&inc=email,name,picture&results="
IMG = '<img alt="" src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQACWAJYAAD/2wBDAAUDBAQEAwUEBAQFBQUGBwwIBwcHBw8LCwkMEQ8SEhEPERETFhwXExQaFRERGCEYGh0dHx8fExciJCIeJBweHx7/wAALCAAUABQBAREA/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/9oACAEBAAA/APd/2qvG+u+APgvqviDw4oXURJDbx3DIGFsJH2mTB4JHQZ4ywznpXyd+yx8bvibP8adF0PVfEOp+INO1m6+z3NteymbYGBPmITym3GSBxgHI6EfoKORXx7+3J8bNc0DxNb/D3w+tulstulxqxubZZVug+dsBVwQY9oy3qSBkYOfm7w38WtW8K6vBq3gzw/4d8N3ySBpZ7S3kleZc8xkzySFI27qm3PrX6V/CnxfD45+HOh+LYbdrcanarK8J/wCWb5KuoJ6gMGAPcYNZ/wAV/hT4I+JtjFbeLNIW4mgBFveQsY7iDPUK47f7JyPavLvBf7Jfwl0zVWv7qHWdZEEuUt7+7VoTjpuWNELfQkg9xX0LbQQW1tHbW0McMMSBI441CqigYAAHAAHGK//Z" />'

class SessionData(BaseModel):
    sort_by: str = "name"
    sort_dir: str = "asc"
    page: int = 1
    per_page: int = DEFAULT_PER_PAGE
    search: str = ""

if os.getenv("MOCK_RANDOMUSER"):
    with open('user_data.json', 'r') as file:
        json_data = json.load(file)
        user_data = json_data["results"]
else:
    response = requests.get(RANDOMUSER_URL + '100')
    json_data = response.json()
    user_data = json_data["results"]

user_list = []
for result in user_data:
    user_list.append(
        {
            "id": str(uuid.uuid4()),
            "name": result["name"]["first"] + " " + result["name"]["last"],
            "email": result["email"],
            "status": random.choice(["deactive", "active"]),
        }
    )

cookie_params = CookieParameters()

cookie = SessionCookie(
    cookie_name="cookie",
    identifier="general_verifier",
    auto_error=False,
    secret_key="DONOTUSE",
    cookie_params=cookie_params,
)

backend = InMemoryBackend[UUID, SessionData]()

class BasicVerifier(SessionVerifier[UUID, SessionData]):
    def __init__(
        self,
        *,
        identifier: str,
        auto_error: bool,
        backend: InMemoryBackend[UUID, SessionData],
        auth_http_exception: HTTPException,
    ):
        self._identifier = identifier
        self._auto_error = auto_error
        self._backend = backend
        self._auth_http_exception = auth_http_exception

    @property
    def identifier(self):
        return self._identifier

    @property
    def backend(self):
        return self._backend

    @property
    def auto_error(self):
        return self._auto_error

    @property
    def auth_http_exception(self):
        return self._auth_http_exception

    def verify_session(self, model: SessionData) -> bool:
        return True

verifier = BasicVerifier(
    identifier="general_verifier",
    auto_error=True,
    backend=backend,
    auth_http_exception=HTTPException(status_code=403, detail="invalid session"),
)

def get_user_list(
    user_list,
    search: str = "",
    sort_by: str = "",
    sort_direction: str = "asc",  # default to 'asc'
    page: int = 1,
    per_page: int = 5
):
    """
    Filter, sort, and paginate a list of user dicts.

    Args:
        user_list: List of dicts with user data.
        search: Case-insensitive term to match in searchable fields.
        sort_by: Field name to sort by.
        sort_direction: "asc" or "desc".
        page: 1-based page number.
        per_page: Number of items per page.
    """
    searchable_fields = ["name", "email"]
    filtered = user_list
    # --- Search ---
    if search:
        term = search.lower()
        filtered = [
            item for item in user_list
            if any(
                term in str(item.get(field, "")).lower()
                for field in searchable_fields
            )
        ]
    # --- Sorting ---
    valid_sort = sort_by in ALLOWED_SORT_COLUMNS
    if valid_sort:
        reverse = sort_direction.lower() == "desc"  # "desc" → reverse=True
        try:
            filtered.sort(key=lambda x: str(x.get(sort_by, "")), reverse=reverse)
        except Exception:
            # Fallback: don't sort if error (e.g., mixed types)
            pass
    # --- Pagination (1-based) ---
    if page < 1:
        page = 1
    start = (page - 1) * per_page
    end = start + per_page
    # Avoid slicing beyond necessity (minor optimization)
    if start >= len(filtered):
        return []
    return filtered[start:end]


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, session_id: Optional[UUID] = Depends(cookie)):
    session_data = await backend.read(session_id) if session_id else None
    if not session_data:
        session_id = uuid4()
        session_data = SessionData(
            sort_by="name",
            sort_dir="asc",
            page=1,
            per_page=DEFAULT_PER_PAGE,
            search="",
        )
        await backend.create(session_id, session_data)
    response = templates.TemplateResponse(request, "index.html")
    cookie.attach_to_response(response, session_id)
    return response


@app.get("/table-view", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_stream_view(request: Request):
    return templates.TemplateResponse(request, "table-view.html")


@app.get("/table-data", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_table_data(
    request: Request,
    session_id: UUID = Depends(cookie),
    session_data: SessionData = Depends(verifier),
    sort_by: str = Query(""),
    sort_dir: str = Query(""),
    page: int = Query(0),
    per_page: int = Query(DEFAULT_PER_PAGE),
    search: str = Query(""),
):
    # --- Handle sorting ---
    if sort_by:
        if sort_by not in ALLOWED_SORT_COLUMNS:
            sort_by = ""  # ignore invalid columns
        elif sort_by == session_data.sort_by:
            # Toggle direction if same column
            session_data.sort_dir = "desc" if session_data.sort_dir == "asc" else "asc"
        else:
            # New column: default to ascending
            session_data.sort_dir = "asc"
        session_data.sort_by = sort_by

    if page == 0:
        if not session_data.page:
            session_data.page = 1
    else:
        session_data.page = page

    session_data.per_page = per_page
    session_data.search = search

    await backend.update(session_id, session_data)

    print("Session Page:", session_data.page, "Page:", page)

    filtered = get_user_list(user_list, search, sort_by, sort_dir, session_data.page, per_page)
    all_pages = math.ceil(len(user_list) / per_page)

    left_bound = max(0, session_data.page - 3)
    right_bound = left_bound + per_page - 1
    if right_bound > all_pages:
        right_bound = all_pages

    """left_limit = session_data.page - 3
    right_limit = session_data.page + 3
    if page - 3 < 0:
        left_limit = 0
    if page + 3 >= all_pages:
        right_limit = all_pages"""

    pages = []
    if left_bound > 1:
        pages.append(None)
    # Add pages around current
    highest_page = session_data.page
    for p in range(left_bound, right_bound + 1):
        if p >= 1 and p <= all_pages:
            pages.append(p)
            highest_page = p
    # Add right ellipsis if needed
    if right_bound < all_pages:
        pages.append(None)

    return templates.TemplateResponse(
        request,
        "table.html",
        {
            "user_list": filtered,
            "all_user": len(user_list),
            "all_pages": all_pages,
            "sort_by": session_data.sort_by,
            "sort_dir": session_data.sort_dir,
            "on_page": per_page,
            "page": session_data.page,
            "pages": pages,
        },
    )


@app.get("/table-data-add", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_table_data_add(request: Request):
    return templates.TemplateResponse(request, "add-row.html")


@app.put("/activate", response_class=HTMLResponse)
async def activate_user(request: Request, response: Response):
    json_data = await request.json()
    print(json_data)
    if "ids" in json_data:
        for user in user_list:
            if user["id"] in json_data["ids"]:
                user["status"] = "active"
    response.headers["HX-Trigger-After-Swap"] = "userActivated"
    return ""


@app.put("/deactivate", response_class=HTMLResponse)
async def deactivate_user(request: Request, response: Response):
    json_data = await request.json()
    print(json_data)
    if "ids" in json_data:
        for user in user_list:
            if user["id"] in json_data["ids"]:
                user["status"] = "deactive"
    response.headers["HX-Trigger-After-Swap"] = "userActivated"
    return ""


@app.post("/table-data", response_class=HTMLResponse)
async def add_data(request: Request, response: Response):
    json_data = await request.json()
    user_list.append(
        {
            "id": str(uuid.uuid4()),
            "name": json_data["name"],
            "email": json_data["email"],
            "status": "deactive",
        }
    )
    response.headers["HX-Trigger-After-Swap"] = "userAdded"
    return ""


@app.delete("/table-data/{id}", response_class=HTMLResponse)
async def delete_user(request: Request, response: Response, id: str):
    for user in user_list:
        if user["id"] == id:
            user_list.remove(user)
    response.headers["HX-Trigger"] = "userDeleted"
    return ""


@app.get("/table-data/{id}/edit", response_class=HTMLResponse)
async def get_user(request: Request, id: str):
    for user in user_list:
        if user["id"] == id:
            return templates.TemplateResponse(request, "edit-row.html", {"user": user})


@app.put("/table-data/{id}", response_class=HTMLResponse)
async def put_user(request: Request, response: Response, id: str):
    json_data = await request.json()
    print(json_data)
    for user in user_list:
        if user["id"] == id:
            user["name"] = json_data["name"]
            user["email"] = json_data["email"]
            response.headers["HX-Trigger"] = "userUpdated"
            return ""


@app.get("/form-view", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_form_view(request: Request):
    return templates.TemplateResponse(request, "form-view.html")


@app.post("/api/register", response_class=HTMLResponse)
async def register(request: Request, response: Response):
    json_data = await request.json()
    user = {
        "user": {
            "name": json_data["firstName"] + " " + json_data["lastName"],
            "email": json_data["email"],
            "phone": json_data["phone"],
        }
    }
    return templates.TemplateResponse(request, "register-success.html", user)


@app.get("/scrolling-view", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_scrolling_view(request: Request):
    return templates.TemplateResponse(request, "scrolling.html")


@app.get("/scrolling", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_scrolling():
    if os.getenv("MOCK_RANDOMUSER"):
        with open('user_data.json', 'r') as file:
            json_data = json.load(file)
            user_data = random.sample(json_data["results"], 10)
    else:
        response = requests.get(RANDOMUSER_URL + '10')
        json_data = response.json()
        user_data = json_data["results"]
    res = ""
    for i in user_data:
        user = {
            "id": str(uuid.uuid4()),
            "name": i["name"]["first"] + " " + i["name"]["last"],
            "email": i["email"],
            "image": i["picture"]["large"],
        }
        res += templates.get_template("scrolling-card.html").render({"user": user})
    user = {
        "id": str(uuid.uuid4()),
        "name": json_data["results"][8]["name"]["first"]
        + " "
        + json_data["results"][8]["name"]["last"],
        "email": json_data["results"][8]["email"],
        "image": json_data["results"][8]["picture"]["large"],
    }
    res += templates.get_template("scrolling-card.html").render(
        {"user": user, "last": True}
    )
    return res


@app.get("/stream-view", dependencies=[Depends(cookie)], response_class=HTMLResponse)
async def get_stream_view(request: Request):
    return templates.TemplateResponse(request, "stream.html")


@app.get("/stream")
async def runStream(request: Request):
    max_size = 20
    messages = []
    actions = ["click", "type", "scroll", "move"]
    if len(user_list) > 0:
        for i in range(max_size):
            messages.append(
                "<div>{} {} - {} {} event</div>".format(
                    IMG,
                    datetime.now().strftime("%H:%M:%S"),
                    random.choice(user_list)["name"],
                    random.choice(actions),
                )
            )
    async def event_generator():
        while True:
            # If client closes connection, stop sending events
            if await request.is_disconnected():
                break
            if len(messages) > max_size:
                messages.pop(0)
            messages.append(
                "<div>{} {} - {} {} event</div>".format(
                    IMG,
                    datetime.now().strftime("%H:%M:%S"),
                    random.choice(user_list)["name"],
                    random.choice(actions),
                )
            )
            yield {"event": "userevent", "data": "".join(messages)}
            await asyncio.sleep(0.8)
    return EventSourceResponse(event_generator())
